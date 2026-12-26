"""Coordinator that reads one sensor when it is awake."""

from datetime import timedelta
from logging import DEBUG, ERROR, INFO
from typing import TYPE_CHECKING

from bluetooth_data_tools import monotonic_time_coarse
from homeassistant.components.bluetooth import (
    BluetoothChange,
    BluetoothScanningMode,
    async_ble_device_from_address,
    async_last_service_info,
)
from homeassistant.components.bluetooth.active_update_coordinator import (
    ActiveBluetoothDataUpdateCoordinator,
)
from homeassistant.config_entries import SOURCE_REAUTH, SOURCE_RECONFIGURE
from homeassistant.core import CoreState, callback
from homeassistant.helpers.event import async_track_time_interval

from ..api import (
    TuyaBleApiClientAuthenticationError,
    TuyaBleApiClientCommunicationError,
    TuyaBleApiClientError,
    TuyaBleApiClientHandshakeTimeoutError,
    TuyaBleApiClientUnexpectedError,
)
from ..const import (
    LOGGER,
    MAX_POLL_BACKOFF_DOUBLINGS,
    MAX_POLL_INTERVAL_SECONDS,
    POLL_CHECK_INTERVAL_SECONDS,
    SILENT_HANDSHAKES_BEFORE_REAUTH,
)
from ..models import TuyaBleReading

if TYPE_CHECKING:
    from datetime import datetime

    from homeassistant.components.bluetooth import BluetoothServiceInfoBleak
    from homeassistant.core import HomeAssistant

    from ..api import TuyaBleApiClient
    from ..models import TuyaBleConfigEntry


class TuyaBleReadingCoordinator(ActiveBluetoothDataUpdateCoordinator["TuyaBleReading"]):
    """
    Read one sensor after it advertises, sparing its battery and the proxies.

    Home Assistant drops an advertisement equal to the previous one, and these sensors
    always broadcast the same. So a timer offers the last advertisement again, and
    ``_needs_poll`` decides in both cases.
    """

    def __init__(
        self,
        hass: HomeAssistant,
        config_entry: TuyaBleConfigEntry,
        client: TuyaBleApiClient,
        address: str,
        scan_interval_seconds: float,
    ) -> None:
        """Initialize the coordinator with the shortest interval between two reads."""
        super().__init__(
            hass=hass,
            logger=LOGGER,
            address=address,
            mode=BluetoothScanningMode.PASSIVE,
            needs_poll_method=self._needs_poll,
            poll_method=self._async_poll_device,
            connectable=True,
        )
        self.config_entry = config_entry
        self._entry_id = config_entry.entry_id
        self.data = TuyaBleReading()
        self._client = client
        self._scan_interval_seconds = scan_interval_seconds
        self._silent_handshakes = 0
        self._failed_reads = 0
        self._has_logged_a_bug = False

    @property
    def poll_interval_seconds(self) -> float:
        """
        Return how long to wait between two reads right now.

        It doubles with every consecutive failure. A failed read takes up to a minute
        of the battery and of one of the few connections of a Bluetooth proxy.
        """
        return min(
            self._scan_interval_seconds * 2**self._failed_reads,
            MAX_POLL_INTERVAL_SECONDS,
        )

    @callback
    def _async_start(self) -> None:
        """Listen to the advertisements and start offering the last one again."""
        super()._async_start()
        self._on_stop.append(
            async_track_time_interval(
                self.hass,
                self._async_offer_last_advertisement,
                timedelta(seconds=POLL_CHECK_INTERVAL_SECONDS),
            )
        )

    @callback
    def _async_stop(self) -> None:
        """Stop listening, and let no read start again."""
        super()._async_stop()
        self._debounced_poll.async_shutdown()

    @callback
    def _async_offer_last_advertisement(self, _now: datetime) -> None:
        """Handle the last advertisement again, while the sensor is within reach."""
        service_info = async_last_service_info(
            self.hass, self.address, connectable=True
        )
        if service_info is not None:
            self._async_handle_bluetooth_event(
                service_info, BluetoothChange.ADVERTISEMENT
            )

    def _needs_poll(
        self,
        service_info: BluetoothServiceInfoBleak,
        seconds_since_last_poll: float | None,
    ) -> bool:
        """Return whether to connect to the sensor after an advertisement."""
        return (
            self.hass.state is CoreState.running
            and self._is_read_due(seconds_since_last_poll)
            and async_ble_device_from_address(
                self.hass, service_info.address, connectable=True
            )
            is not None
        )

    def _is_read_due(self, seconds_since_last_poll: float | None) -> bool:
        """Return whether enough time has passed since the last read ended."""
        return (
            seconds_since_last_poll is None
            or seconds_since_last_poll >= self.poll_interval_seconds
        )

    async def _async_poll_device(
        self, service_info: BluetoothServiceInfoBleak
    ) -> TuyaBleReading:
        """
        Read the sensor, unless it has just been read.

        A call that arrives during a read is queued, and Home Assistant runs it later
        without asking ``_needs_poll`` again.
        """
        if self._last_poll and not self._is_read_due(
            monotonic_time_coarse() - self._last_poll
        ):
            return self.data
        # The entry owns the read: unloading it cancels the read and waits for the
        # sensor, which accepts one connection at a time, to be released.
        return await self.config_entry.async_create_background_task(
            self.hass, self._async_read(service_info), "tuya_ble read"
        )

    async def _async_read(
        self, service_info: BluetoothServiceInfoBleak
    ) -> TuyaBleReading:
        """Connect to the sensor and return the last reading with what it reports."""
        device = (
            async_ble_device_from_address(
                self.hass, service_info.address, connectable=True
            )
            or service_info.device
        )
        try:
            reading = await self._client.async_get_reading(device, self.data)
        except TuyaBleApiClientError as exception:
            self._handle_failure(exception)
            return self.data
        if self._failed_reads:
            LOGGER.info("Entry %s: the sensor answers again", self._entry_id)
        self._failed_reads = 0
        self._silent_handshakes = 0
        self._has_logged_a_bug = False
        return reading

    def _handle_failure(self, exception: TuyaBleApiClientError) -> None:
        """
        Wait longer for the next read, and ask for credentials when they are wrong.

        The sensor does not say that a local key is wrong. It ignores the handshake,
        which a busy sensor also does, so only several in a row count as a refusal.
        """
        if self._failed_reads or isinstance(exception, TuyaBleApiClientUnexpectedError):
            level = DEBUG
        elif isinstance(exception, TuyaBleApiClientCommunicationError):
            level = INFO
        else:
            level = ERROR
        self._failed_reads = min(self._failed_reads + 1, MAX_POLL_BACKOFF_DOUBLINGS)
        LOGGER.log(
            level,
            "Entry %s: no reading, the next one is in %s seconds: %s",
            self._entry_id,
            self.poll_interval_seconds,
            exception,
        )
        if (
            isinstance(exception, TuyaBleApiClientUnexpectedError)
            and not self._has_logged_a_bug
        ):
            self._has_logged_a_bug = True
            LOGGER.error(
                "Entry %s: unexpected failure\n%s", self._entry_id, exception.details
            )
        self._silent_handshakes = (
            self._silent_handshakes + 1
            if isinstance(exception, TuyaBleApiClientHandshakeTimeoutError)
            else 0
        )
        if (
            isinstance(exception, TuyaBleApiClientAuthenticationError)
            or self._silent_handshakes >= SILENT_HANDSHAKES_BEFORE_REAUTH
        ):
            self._silent_handshakes = 0
            self._ask_for_credentials()

    def _ask_for_credentials(self) -> None:
        """Start reauthentication, unless a form for this entry is already open."""
        if any(
            self.config_entry.async_get_active_flows(
                self.hass, {SOURCE_REAUTH, SOURCE_RECONFIGURE}
            )
        ):
            return
        LOGGER.warning("Entry %s: the sensor refuses the local key", self._entry_id)
        self.config_entry.async_start_reauth(self.hass)
