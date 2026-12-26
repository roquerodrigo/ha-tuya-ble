"""Client that reads one sensor over Bluetooth."""

from typing import TYPE_CHECKING

from tuya_ble_sdk import TuyaBleClient

from ..const import LOGGER
from .error_translation import translated_errors
from .parsers import parse_reading

if TYPE_CHECKING:
    from bleak.backends.device import BLEDevice
    from tuya_ble_sdk import TuyaBleCredentials

    from ..models import TuyaBleReading


class TuyaBleApiClient:
    """
    Read one sensor, on a connection that lasts only for the read.

    The sensor runs on a battery and accepts one connection at a time, so none is
    kept between the reads.
    """

    def __init__(self, credentials: TuyaBleCredentials) -> None:
        """Initialize the client without connecting."""
        self._credentials = credentials

    async def async_get_reading(
        self, device: BLEDevice, last_known: TuyaBleReading
    ) -> TuyaBleReading:
        """Return the last known reading with what the sensor reports now."""
        with translated_errors(device.address):
            data_points = await TuyaBleClient(
                device, self._credentials
            ).async_read_data_points()
            reading = parse_reading(data_points, last_known)
        LOGGER.debug("Read the datapoints %s", sorted(data_points))
        return reading
