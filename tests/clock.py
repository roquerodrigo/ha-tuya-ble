"""Clock that every module of the Bluetooth stack reads in a test."""

from datetime import timedelta

from homeassistant.util import dt as dt_util
from pytest_homeassistant.common import async_fire_time_changed

READERS = tuple(
    f"{module}.monotonic_time_coarse"
    for module in (
        "custom_components.tuya_ble.coordinators.reading_coordinator",
        "habluetooth.base_scanner",
        "habluetooth.manager",
        "habluetooth.scanner",
        "homeassistant.components.bluetooth.active_update_coordinator",
    )
)


class Clock:
    """Monotonic time that only moves when a test says so."""

    def __init__(self, hass) -> None:
        self.now = 1_000_000.0
        self._hass = hass

    def read(self) -> float:
        return self.now

    async def tick(self, seconds: float, *, wait_background_tasks=True) -> None:
        """Move on, and run once each timer that was due in the meantime."""
        self.now += seconds
        await self.fire(seconds, wait_background_tasks=wait_background_tasks)

    async def fire(self, seconds: float, *, wait_background_tasks=True) -> None:
        """Run once each timer due within some seconds, without moving on."""
        async_fire_time_changed(
            self._hass, dt_util.utcnow() + timedelta(seconds=seconds)
        )
        await self._hass.async_block_till_done(
            wait_background_tasks=wait_background_tasks
        )
