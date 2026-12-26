"""What a sensor has reported so far."""

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Mapping

    from tuya_ble_sdk import DataPoint

    from .battery_state import TuyaBleBatteryState


@dataclass(frozen=True, slots=True)
class TuyaBleReading:
    """
    What a sensor has reported so far, with ``None`` for what it never did.

    The datapoints are what the values were read from, along with those nobody reads.
    """

    soil_moisture: int | None = None
    temperature: float | None = None
    battery: int | None = None
    battery_state: TuyaBleBatteryState | None = None
    data_points: Mapping[int, DataPoint] = field(
        default_factory=dict, compare=False, repr=False
    )
