"""What a sensor has reported so far."""

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .battery_state import TuyaBleBatteryState


@dataclass(frozen=True, slots=True)
class TuyaBleReading:
    """What a sensor has reported so far, with ``None`` for what it never did."""

    soil_moisture: int | None = None
    temperature: float | None = None
    battery: int | None = None
    battery_state: TuyaBleBatteryState | None = None
