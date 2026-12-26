import pytest
from homeassistant.const import STATE_UNKNOWN

from ..soil_sensor import RAW, number, position

ICONS = {
    "sensor.soil_sensor_soil_moisture": "mdi:water-percent",
    "sensor.soil_sensor_temperature": "mdi:thermometer",
    "sensor.soil_sensor_battery": None,
    "sensor.soil_sensor_battery_state": "mdi:battery-heart-variant",
}


@pytest.fixture
def states(hass, loaded_entry, advertise, soil_sensor):
    async def states(report):
        soil_sensor.report = report
        await advertise()
        return [hass.states.get(entity_id).state for entity_id in ICONS]

    return states


async def test_a_full_report(states, soil_sensor):
    assert await states(soil_sensor.report) == ["42", "26.0", "77", "middle"]


async def test_a_report_of_zeros_is_not_a_missing_one(states):
    zeros = {3: number(0), 5: number(0), 14: position(0), 15: number(0)}
    assert await states(zeros) == ["0", "0.0", "0", "low"]


async def test_what_the_sensor_did_not_report_is_unknown(states):
    assert await states({3: number(42)}) == [
        "42",
        STATE_UNKNOWN,
        STATE_UNKNOWN,
        STATE_UNKNOWN,
    ]


async def test_an_empty_report_is_unknown(states):
    assert await states({}) == [STATE_UNKNOWN] * 4


async def test_a_value_in_another_form_is_unknown(states):
    raw = (RAW, b"\x01")
    assert await states({3: raw, 5: raw, 14: raw, 15: raw}) == [STATE_UNKNOWN] * 4


async def test_icons(hass, loaded_entry, advertise):
    await advertise()
    assert {
        entity_id: hass.states.get(entity_id).attributes.get("icon")
        for entity_id in ICONS
    } == ICONS
