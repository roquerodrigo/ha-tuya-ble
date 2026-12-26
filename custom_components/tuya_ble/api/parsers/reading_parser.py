"""Parser of the datapoints of the soil sensor."""

from typing import TYPE_CHECKING

from ...models import TuyaBleBatteryState, TuyaBleReading

if TYPE_CHECKING:
    from collections.abc import Mapping

    from tuya_ble_sdk import DataPoint

SOIL_MOISTURE = 3
TEMPERATURE = 5
BATTERY_STATE = 14
BATTERY = 15

TEMPERATURE_SCALE = 10
# The sensor sends the position of the state in this list.
BATTERY_STATES = tuple(TuyaBleBatteryState)


def parse_reading(
    data_points: Mapping[int, DataPoint], last_known: TuyaBleReading
) -> TuyaBleReading:
    """
    Return the last known reading with what the sensor has just reported.

    The sensor only reports what it has to say, so a value it leaves out is the last
    one. A value it reports in a form that cannot be read is ``None``.
    """
    return TuyaBleReading(
        soil_moisture=(
            _integer(data_points[SOIL_MOISTURE])
            if SOIL_MOISTURE in data_points
            else last_known.soil_moisture
        ),
        temperature=(
            _temperature(data_points[TEMPERATURE])
            if TEMPERATURE in data_points
            else last_known.temperature
        ),
        battery=(
            _integer(data_points[BATTERY])
            if BATTERY in data_points
            else last_known.battery
        ),
        battery_state=(
            _battery_state(data_points[BATTERY_STATE])
            if BATTERY_STATE in data_points
            else last_known.battery_state
        ),
        data_points={**last_known.data_points, **data_points},
    )


def _integer(data_point: DataPoint) -> int | None:
    """Return a number, which ``True`` is not, although Python takes it for 1."""
    value = data_point.value
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def _temperature(data_point: DataPoint) -> float | None:
    """Return a temperature, which the sensor reports in tenths of a degree."""
    value = _integer(data_point)
    return None if value is None else value / TEMPERATURE_SCALE


def _battery_state(data_point: DataPoint) -> TuyaBleBatteryState | None:
    """Return the state at the position the sensor reported."""
    position = _integer(data_point)
    if position is None or not 0 <= position < len(BATTERY_STATES):
        return None
    return BATTERY_STATES[position]
