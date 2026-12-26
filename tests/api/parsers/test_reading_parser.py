import pytest
from tuya_ble_sdk import DataPoint, DataPointType

from custom_components.tuya_ble.api.parsers import parse_reading
from custom_components.tuya_ble.models import TuyaBleBatteryState, TuyaBleReading

NOTHING = TuyaBleReading()
READING = TuyaBleReading(
    soil_moisture=42,
    temperature=26.0,
    battery=77,
    battery_state=TuyaBleBatteryState.MIDDLE,
)


def reported(**values):
    """Return the datapoints of a report, given as ``dp3=42``."""
    kinds = {
        bytes: DataPointType.RAW,
        bool: DataPointType.BOOLEAN,
        int: DataPointType.VALUE,
        str: DataPointType.STRING,
    }
    return {
        int(name[2:]): DataPoint(int(name[2:]), kinds[type(value)], value, 1.0)
        for name, value in values.items()
    }


def test_a_full_report():
    assert parse_reading(reported(dp3=42, dp5=260, dp14=1, dp15=77), NOTHING) == READING


def test_what_was_never_reported_is_unknown():
    assert parse_reading({}, NOTHING) == TuyaBleReading(None, None, None, None)


def test_a_zero_is_a_value():
    assert parse_reading(
        reported(dp3=0, dp5=0, dp14=0, dp15=0), READING
    ) == TuyaBleReading(0, 0.0, 0, TuyaBleBatteryState.LOW)


def test_a_temperature_below_zero():
    assert parse_reading(reported(dp5=-35), NOTHING).temperature == -3.5


def test_what_is_left_out_keeps_the_last_value():
    assert parse_reading(reported(dp3=51), READING) == TuyaBleReading(
        soil_moisture=51,
        temperature=26.0,
        battery=77,
        battery_state=TuyaBleBatteryState.MIDDLE,
    )


@pytest.mark.parametrize("value", [b"\x01", "42", True])
def test_a_value_in_another_form_is_unknown(value):
    assert (
        parse_reading(reported(dp3=value, dp5=value, dp14=value, dp15=value), READING)
        == NOTHING
    )


@pytest.mark.parametrize("position", [-1, 3])
def test_a_battery_state_out_of_the_list_is_unknown(position):
    assert parse_reading(reported(dp14=position), READING).battery_state is None


def test_every_datapoint_is_kept_as_it_came():
    first = parse_reading(reported(dp3=42, dp9=0), NOTHING)
    second = parse_reading(reported(dp3=b"\x01", dp200="new"), first)
    assert second.data_points == reported(dp3=b"\x01", dp9=0, dp200="new")
    assert "new" not in repr(second)
