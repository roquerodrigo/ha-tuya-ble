"""Client of the Tuya account a sensor is bound to."""

from typing import TYPE_CHECKING

from homeassistant.helpers.aiohttp_client import async_create_clientsession
from homeassistant.helpers.device_registry import format_mac
from tuya_ble_sdk import TuyaBleCloudClient

from .error_translation import translated_errors

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from tuya_ble_sdk import CloudDevice

    from ..models import TuyaBleAccountCredentials


class TuyaBleAccount:
    """
    Read one Tuya account, to spare the user copying credentials by hand.

    Only the account that owns a sensor knows its device id and its local key, and
    the product of one that is already bound.
    """

    def __init__(
        self, hass: HomeAssistant, credentials: TuyaBleAccountCredentials
    ) -> None:
        """Initialize the client without signing in."""
        self._hass = hass
        self._credentials = credentials

    async def async_find_device(self, uuid: str, address: str) -> CloudDevice | None:
        """
        Return what the account holds about the sensor at an address.

        The uuid decides, since both the advertisement and the account have it. The
        address is for an account whose record predates the uuid of today.
        """
        session = async_create_clientsession(self._hass, auto_cleanup=False)
        client = TuyaBleCloudClient(**self._credentials, session=session)
        try:
            with translated_errors():
                devices = await client.async_list_devices()
        finally:
            session.detach()
        formatted = format_mac(address)
        for device in devices:
            if device.uuid == uuid or (
                device.mac and format_mac(device.mac) == formatted
            ):
                return device
        return None
