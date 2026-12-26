"""Client that reads one sensor over Bluetooth."""

import asyncio
from typing import TYPE_CHECKING

from tuya_ble_sdk import TuyaBleClient

from ..const import LOGGER
from .error_translation import translated_errors
from .parsers import parse_reading

if TYPE_CHECKING:
    from collections.abc import Mapping

    from bleak.backends.device import BLEDevice
    from homeassistant.core import HomeAssistant
    from tuya_ble_sdk import DataPoint, TuyaBleCredentials

    from ..models import TuyaBleReading

# With the five seconds the SDK gives to a disconnection, it stays under the ten that
# Home Assistant waits for an entry to unload.
CANCELLATION_GRACE_SECONDS = 2


class TuyaBleApiClient:
    """
    Read one sensor, on a connection that lasts only for the read.

    The sensor runs on a battery and accepts one connection at a time, so none is
    kept between the reads.
    """

    def __init__(self, hass: HomeAssistant, credentials: TuyaBleCredentials) -> None:
        """Initialize the client without connecting."""
        self._hass = hass
        self._credentials = credentials

    async def async_get_reading(
        self, device: BLEDevice, last_known: TuyaBleReading
    ) -> TuyaBleReading:
        """Return the last known reading with what the sensor reports now."""
        with translated_errors():
            data_points = await self._async_read_data_points(device)
            reading = parse_reading(data_points, last_known)
        LOGGER.debug("Read the datapoints %s", sorted(data_points))
        return reading

    async def _async_read_data_points(
        self, device: BLEDevice
    ) -> Mapping[int, DataPoint]:
        """
        Run a session of the SDK, which a cancellation ends in order.

        Cancelling the SDK while it disconnects leaves the link open, so it first gets
        time to finish. Cancelled before that, it disconnects by itself.
        """
        session = self._hass.async_create_background_task(
            TuyaBleClient(device, self._credentials).async_read_data_points(),
            "tuya_ble session",
        )
        try:
            return await asyncio.shield(session)
        except asyncio.CancelledError:
            try:
                await asyncio.wait({session}, timeout=CANCELLATION_GRACE_SECONDS)
            finally:
                session.cancel()
            await asyncio.wait({session})
            raise
