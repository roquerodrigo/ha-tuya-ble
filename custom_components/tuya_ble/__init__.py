"""Tuya BLE integration for Home Assistant."""

from typing import TYPE_CHECKING, cast

from homeassistant.const import CONF_SCAN_INTERVAL, Platform
from homeassistant.exceptions import ConfigEntryError
from tuya_ble_sdk import TuyaBleCredentials

from .api import TuyaBleApiClient
from .const import DEFAULT_SCAN_INTERVAL_SECONDS, DOMAIN
from .coordinators import TuyaBleReadingCoordinator
from .models import TuyaBleData
from .products import get_product

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from .models import TuyaBleConfigData, TuyaBleConfigEntry, TuyaBleOptionsData

PLATFORMS: tuple[Platform, ...] = (Platform.SENSOR,)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: TuyaBleConfigEntry,
) -> bool:
    """
    Set up Tuya BLE from a config entry.

    It never waits for the sensor, which sleeps most of the time.
    """
    config = cast("TuyaBleConfigData", entry.data)
    options = cast("TuyaBleOptionsData", entry.options)
    product = get_product(config["product_id"])
    if product is None:
        raise ConfigEntryError(
            translation_domain=DOMAIN,
            translation_key="unsupported_product",
            translation_placeholders={"product_id": config["product_id"]},
        )
    coordinator = TuyaBleReadingCoordinator(
        hass=hass,
        config_entry=entry,
        client=TuyaBleApiClient(
            hass,
            TuyaBleCredentials(
                uuid=config["uuid"],
                device_id=config["device_id"],
                local_key=config["local_key"],
            ),
        ),
        address=config["address"],
        scan_interval_seconds=options.get(
            CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL_SECONDS
        ),
    )
    entry.runtime_data = TuyaBleData(coordinator=coordinator, product=product)

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(coordinator.async_start())
    return True


async def async_unload_entry(
    hass: HomeAssistant,
    entry: TuyaBleConfigEntry,
) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
