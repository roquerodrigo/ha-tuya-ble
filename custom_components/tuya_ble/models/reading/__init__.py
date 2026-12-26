"""Models of what a sensor measures."""

from .battery_state import TuyaBleBatteryState
from .reading import TuyaBleReading

__all__ = ["TuyaBleBatteryState", "TuyaBleReading"]
