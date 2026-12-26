"""Coarse level of the battery."""

from enum import StrEnum


class TuyaBleBatteryState(StrEnum):
    """Coarse level of the battery, in the order the sensor numbers them."""

    LOW = "low"
    MIDDLE = "middle"
    HIGH = "high"
