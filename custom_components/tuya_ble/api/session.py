"""Session with a sensor that always ends its connection."""

import asyncio
from typing import TYPE_CHECKING

from tuya_ble_sdk import TuyaBleClient

if TYPE_CHECKING:
    from bleak.backends.device import BLEDevice
    from homeassistant.core import HomeAssistant
    from tuya_ble_sdk import TuyaBleCredentials


class TuyaBleSession(TuyaBleClient):
    """Session of the SDK whose disconnection outlives a cancelled read."""

    def __init__(
        self, hass: HomeAssistant, device: BLEDevice, credentials: TuyaBleCredentials
    ) -> None:
        """Initialize the session without connecting."""
        super().__init__(device, credentials)
        self._hass = hass

    async def _async_disconnect(self) -> None:
        """
        Disconnect, and only then let a cancellation through.

        The SDK gives up after five seconds, less than what Home Assistant waits for
        an entry to unload.
        """
        disconnection = self._hass.async_create_task(
            super()._async_disconnect(), "tuya_ble disconnect"
        )
        cancellation: asyncio.CancelledError | None = None
        while not disconnection.done():
            try:
                await asyncio.wait({disconnection})
            except asyncio.CancelledError as exception:
                cancellation = exception
        if cancellation is not None:
            raise cancellation
