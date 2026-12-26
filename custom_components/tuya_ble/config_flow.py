"""Config flow for tuya_ble."""

from typing import TYPE_CHECKING, cast

import probatio
from homeassistant.components.bluetooth import async_discovered_service_info
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_ADDRESS, CONF_DEVICE_ID
from homeassistant.core import callback
from homeassistant.helpers.device_registry import format_mac

from .api import (
    TuyaBleAccount,
    TuyaBleApiClientAuthenticationError,
    TuyaBleApiClientCommunicationError,
    TuyaBleApiClientError,
    TuyaBleApiClientResponseError,
    parse_discovery,
)
from .const import CONF_LOCAL_KEY, CONF_PRODUCT_ID, DOMAIN, LOGGER
from .flows import (
    TuyaBleOptionsFlow,
    build_account_schema,
    build_credentials_schema,
)
from .models import TuyaBleConfigData, TuyaBleDiscovery
from .products import SUPPORTED_PRODUCTS, get_product

if TYPE_CHECKING:
    from collections.abc import Mapping

    from homeassistant.components.bluetooth import BluetoothServiceInfoBleak
    from tuya_ble_sdk import CloudDevice

    from .models import (
        TuyaBleAccountCredentials,
        TuyaBleConfigEntry,
        TuyaBleCredentialsInput,
        TuyaBleProduct,
    )

PAIRING_METHODS = ["account", "manual"]
# The protocol builds its keys from the first six characters of the local key.
MIN_LOCAL_KEY_LENGTH = 6


class TuyaBleFlowHandler(ConfigFlow, domain=DOMAIN):
    """
    Config flow for Tuya BLE.

    The credentials are not tried while the flow is open: the sensor sleeps between
    advertisements, so an attempt would time out more often than find a typo. A wrong
    local key ends in reauthentication after the first reads.
    """

    VERSION = 1

    _discovery: TuyaBleDiscovery
    _entry: TuyaBleConfigEntry | None = None
    _name: str
    _nearby: dict[str, TuyaBleDiscovery]
    _product: TuyaBleProduct | None

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: TuyaBleConfigEntry,  # noqa: ARG004 -- part of the signature Home Assistant calls
    ) -> TuyaBleOptionsFlow:
        """Return the options flow handler."""
        return TuyaBleOptionsFlow()

    async def async_step_bluetooth(
        self,
        discovery_info: BluetoothServiceInfoBleak,
    ) -> ConfigFlowResult:
        """Handle a sensor discovered by the Bluetooth integration."""
        await self.async_set_unique_id(format_mac(discovery_info.address))
        self._abort_if_unique_id_configured()
        discovery = parse_discovery(discovery_info)
        if discovery is None:
            return self.async_abort(reason="not_supported")
        self._adopt_discovery(discovery)
        self.context["title_placeholders"] = {"name": self._name}
        return await self.async_step_bluetooth_confirm()

    async def async_step_bluetooth_confirm(
        self,
        user_input: Mapping[str, str] | None = None,  # noqa: ARG002 -- part of the signature Home Assistant calls
    ) -> ConfigFlowResult:
        """Ask where the credentials of the sensor come from."""
        return self._show_pairing_menu("bluetooth_confirm")

    async def async_step_user(
        self,
        user_input: Mapping[str, str] | None = None,
    ) -> ConfigFlowResult:
        """
        Let the user pick one of the sensors seen nearby.

        The choice is among those the form showed: one of them may be out of reach by
        the time it is submitted.
        """
        if user_input is not None:
            discovery = self._nearby[user_input[CONF_ADDRESS]]
            await self.async_set_unique_id(
                format_mac(discovery.address), raise_on_progress=False
            )
            self._abort_if_unique_id_configured()
            self._adopt_discovery(discovery)
            return await self.async_step_bluetooth_confirm()
        self._nearby = self._discover_nearby()
        if not self._nearby:
            return self.async_abort(reason="no_devices_found")
        return self.async_show_form(
            step_id="user",
            data_schema=probatio.Schema(
                {
                    probatio.Required(CONF_ADDRESS): probatio.In(
                        {
                            address: f"{discovery.name} ({address})"
                            for address, discovery in self._nearby.items()
                        }
                    )
                }
            ),
        )

    async def async_step_account(
        self,
        user_input: TuyaBleAccountCredentials | None = None,
    ) -> ConfigFlowResult:
        """Read the credentials of the sensor from the Tuya account."""
        errors: dict[str, str] = {}
        if user_input is not None:
            device, errors = await self._async_find_device(user_input)
            if device is not None:
                product = self._product or get_product(device.product_id)
                if product is not None:
                    return self._async_store(
                        product, device.device_id, device.local_key
                    )
                errors = {"base": "unsupported_product"}
        return self.async_show_form(
            step_id="account",
            data_schema=build_account_schema(user_input),
            description_placeholders={"name": self._name},
            errors=errors,
        )

    async def async_step_manual(
        self,
        user_input: TuyaBleCredentialsInput | None = None,
    ) -> ConfigFlowResult:
        """Take the credentials of the sensor as the user copied them."""
        errors: dict[str, str] = {}
        default_device_id: str | None = None
        if user_input is not None:
            errors = _validate(user_input)
            if not errors:
                return self._async_store(
                    self._product or SUPPORTED_PRODUCTS[user_input["product_id"]],
                    user_input["device_id"].strip(),
                    user_input["local_key"].strip(),
                )
            default_device_id = user_input["device_id"]
        elif self._entry is not None:
            default_device_id = cast("TuyaBleConfigData", self._entry.data)["device_id"]
        return self.async_show_form(
            step_id="manual",
            data_schema=build_credentials_schema(
                default_device_id, ask_for_product=self._product is None
            ),
            description_placeholders={"name": self._name},
            errors=errors,
        )

    async def async_step_reauth(
        self,
        entry_data: Mapping[str, str],  # noqa: ARG002 -- part of the signature Home Assistant calls
    ) -> ConfigFlowResult:
        """Start reauthentication after the sensor refused the local key."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self,
        user_input: Mapping[str, str] | None = None,  # noqa: ARG002 -- part of the signature Home Assistant calls
    ) -> ConfigFlowResult:
        """Ask where the new credentials come from."""
        self._adopt_entry(self._get_reauth_entry())
        return self._show_pairing_menu("reauth_confirm")

    async def async_step_reconfigure(
        self,
        user_input: Mapping[str, str] | None = None,  # noqa: ARG002 -- part of the signature Home Assistant calls
    ) -> ConfigFlowResult:
        """Ask where the credentials of an existing entry come from."""
        self._adopt_entry(self._get_reconfigure_entry())
        return self._show_pairing_menu("reconfigure")

    def _show_pairing_menu(self, step_id: str) -> ConfigFlowResult:
        """Offer the two ways to provide the credentials."""
        return self.async_show_menu(
            step_id=step_id,
            menu_options=PAIRING_METHODS,
            description_placeholders={"name": self._name},
        )

    def _adopt_discovery(self, discovery: TuyaBleDiscovery) -> None:
        """Set up the flow for a sensor seen over Bluetooth."""
        self._discovery = discovery
        self._product = get_product(discovery.product_id)
        self._name = (
            _entry_title(discovery, self._product)
            if self._product
            else discovery.address
        )

    def _adopt_entry(self, entry: TuyaBleConfigEntry) -> None:
        """Set up the flow for the sensor of an existing entry."""
        config = cast("TuyaBleConfigData", entry.data)
        self._entry = entry
        self._discovery = TuyaBleDiscovery(
            address=config["address"],
            name=entry.title,
            uuid=config["uuid"],
            product_id=config["product_id"],
        )
        self._product = get_product(config["product_id"])
        self._name = entry.title

    def _discover_nearby(self) -> dict[str, TuyaBleDiscovery]:
        """Return the sensors seen nearby that have no entry, by address."""
        configured = self._async_current_ids()
        return {
            service_info.address: discovery
            for service_info in async_discovered_service_info(
                self.hass, connectable=True
            )
            if format_mac(service_info.address) not in configured
            and (discovery := parse_discovery(service_info)) is not None
        }

    async def _async_find_device(
        self, credentials: TuyaBleAccountCredentials
    ) -> tuple[CloudDevice | None, dict[str, str]]:
        """Look the sensor up in the account, and return the form errors too."""
        account = TuyaBleAccount(self.hass, credentials)
        try:
            device = await account.async_find_device(
                self._discovery.uuid, self._discovery.address
            )
        except TuyaBleApiClientAuthenticationError as exception:
            LOGGER.debug("Credentials rejected: %s", exception)
            return None, {"base": "invalid_auth"}
        except TuyaBleApiClientCommunicationError as exception:
            LOGGER.debug("Account unreachable: %s", exception)
            return None, {"base": "cannot_connect"}
        except TuyaBleApiClientResponseError as exception:
            LOGGER.debug("Account refused the request: %s", exception)
            return None, {"base": "account_busy"}
        except TuyaBleApiClientError:
            LOGGER.exception("Failed to read the account")
            return None, {"base": "unknown"}
        if device is None:
            return None, {"base": "device_not_in_account"}
        return device, {}

    def _async_store(
        self, product: TuyaBleProduct, device_id: str, local_key: str
    ) -> ConfigFlowResult:
        """
        Create the entry, or update the one the flow was started for.

        The product is updated too, since the user has just chosen it when the entry
        holds one that is not supported.
        """
        if self._entry is not None:
            return self.async_update_reload_and_abort(
                self._entry,
                data_updates={
                    CONF_PRODUCT_ID: product.product_id,
                    CONF_DEVICE_ID: device_id,
                    CONF_LOCAL_KEY: local_key,
                },
            )
        return self.async_create_entry(
            title=_entry_title(self._discovery, product),
            data=TuyaBleConfigData(
                address=self._discovery.address,
                product_id=product.product_id,
                uuid=self._discovery.uuid,
                device_id=device_id,
                local_key=local_key,
            ),
        )


def _entry_title(discovery: TuyaBleDiscovery, product: TuyaBleProduct) -> str:
    """Return the model and the end of the address, which tells two sensors apart."""
    return f"{product.model} {discovery.address.replace(':', '')[-6:]}"


def _validate(user_input: TuyaBleCredentialsInput) -> dict[str, str]:
    """Return the form errors of credentials that cannot work, empty otherwise."""
    errors: dict[str, str] = {}
    if not user_input["device_id"].strip():
        errors[CONF_DEVICE_ID] = "invalid_device_id"
    if len(user_input["local_key"].strip()) < MIN_LOCAL_KEY_LENGTH:
        errors[CONF_LOCAL_KEY] = "invalid_local_key"
    return errors
