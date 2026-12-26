"""
Contract with the installations that already exist.

Nothing here can change without a migration: these are identifiers stored in the
registries of Home Assistant, and the states and attributes automations read.
"""

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant.common import MockConfigEntry

from .conftest import ADDRESS, DEVICE_ID, LOCAL_KEY, PRODUCT_ID, UUID

DATA = {
    "address": ADDRESS,
    "product_id": PRODUCT_ID,
    "uuid": UUID,
    "device_id": DEVICE_ID,
    "local_key": LOCAL_KEY,
}
ENTITIES = {
    ("sensor.soil_moisture_of_the_fern", "soil_moisture", None),
    ("sensor.soil_sensor_temperature", "temperature", None),
    ("sensor.soil_sensor_battery", "battery", "diagnostic"),
    ("sensor.soil_sensor_battery_state", "battery_state", "diagnostic"),
}


@pytest.fixture
async def existing_entry(hass, proxy, soil_sensor):
    """Return an entry of a previous version, with an entity the user renamed."""
    entry = MockConfigEntry(
        domain="tuya_ble",
        title="SGS01 DDEEFF",
        data=DATA,
        options={"scan_interval": 300.0},
        unique_id=ADDRESS.lower(),
        version=1,
    )
    entry.add_to_hass(hass)
    er.async_get(hass).async_get_or_create(
        "sensor",
        "tuya_ble",
        f"{ADDRESS}_soil_moisture",
        config_entry=entry,
        suggested_object_id="soil_moisture_of_the_fern",
    )
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


@pytest.fixture
async def read_entry(existing_entry, advertise):
    """Return that entry after the first reading of the sensor."""
    await advertise()
    return existing_entry


async def test_the_entry_still_loads(existing_entry):
    assert existing_entry.state is ConfigEntryState.LOADED
    assert (existing_entry.version, existing_entry.minor_version) == (1, 1)
    assert existing_entry.unique_id == ADDRESS.lower()
    assert existing_entry.title == "SGS01 DDEEFF"
    assert existing_entry.data == DATA
    assert existing_entry.options == {"scan_interval": 300.0}
    assert existing_entry.runtime_data.coordinator.poll_interval_seconds == 300


async def test_entities_keep_their_identity(hass, existing_entry):
    registry = er.async_get(hass)
    assert {
        (item.entity_id, item.unique_id, item.translation_key, item.entity_category)
        for item in er.async_entries_for_config_entry(registry, existing_entry.entry_id)
    } == {
        (entity_id, f"{ADDRESS}_{key}", key, category)
        for entity_id, key, category in ENTITIES
    }


async def test_the_temperature_is_shown_with_one_decimal(hass, existing_entry):
    temperature = er.async_get(hass).async_get("sensor.soil_sensor_temperature")
    assert temperature.options["sensor"]["suggested_display_precision"] == 1


async def test_the_device_keeps_its_identity(hass, existing_entry):
    [device] = dr.async_entries_for_config_entry(
        dr.async_get(hass), existing_entry.entry_id
    )
    assert device.connections == {("bluetooth", ADDRESS)}
    assert device.identifiers == set()
    assert (device.name, device.manufacturer, device.model) == (
        "Soil sensor",
        "Tuya",
        "SGS01",
    )


@pytest.mark.parametrize(
    ("entity_id", "value", "attributes"),
    [
        (
            "sensor.soil_moisture_of_the_fern",
            "42",
            {
                "device_class": "moisture",
                "friendly_name": "Soil sensor Soil moisture",
                "state_class": "measurement",
                "unit_of_measurement": "%",
            },
        ),
        (
            "sensor.soil_sensor_temperature",
            "26.0",
            {
                "device_class": "temperature",
                "friendly_name": "Soil sensor Temperature",
                "state_class": "measurement",
                "unit_of_measurement": "°C",
            },
        ),
        (
            "sensor.soil_sensor_battery",
            "77",
            {
                "device_class": "battery",
                "friendly_name": "Soil sensor Battery",
                "state_class": "measurement",
                "unit_of_measurement": "%",
            },
        ),
        (
            "sensor.soil_sensor_battery_state",
            "middle",
            {
                "device_class": "enum",
                "friendly_name": "Soil sensor Battery state",
                "options": ["low", "middle", "high"],
            },
        ),
    ],
)
async def test_state_and_attributes(hass, read_entry, entity_id, value, attributes):
    state = hass.states.get(entity_id)
    assert state.state == value
    assert {name: state.attributes.get(name) for name in attributes} == attributes


async def test_entities_are_unavailable_until_the_sensor_is_heard(hass, existing_entry):
    assert {
        hass.states.get(entity_id).state for entity_id, _key, _category in ENTITIES
    } == {"unavailable"}
