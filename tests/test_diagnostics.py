import json

import pytest
from homeassistant.config_entries import ConfigEntryState

from custom_components.tuya_ble.diagnostics import async_get_config_entry_diagnostics

from .bluetooth_proxy import PROXY_ADDRESS
from .conftest import ADDRESS, CONFIG_DATA, DEVICE_ID, LOCAL_KEY, UUID, service_info
from .soil_sensor import BOOLEAN, RAW, STRING, number, position

ADDRESS_BYTES = bytes.fromhex(ADDRESS.replace(":", ""))
IDENTIFIERS = (ADDRESS, UUID, DEVICE_ID, LOCAL_KEY)
HEARD = {"rssi": -67, "connectable": True}


async def test_the_reading_and_how_the_sensor_was_heard(hass, loaded_entry, advertise):
    await advertise()
    diagnostics = await async_get_config_entry_diagnostics(hass, loaded_entry)
    assert diagnostics["entry"]["data"]["product_id"] == "gvygg3m8"
    assert diagnostics["reading"] == {
        "soil_moisture": 42,
        "temperature": 26.0,
        "battery": 77,
        "battery_state": "middle",
    }
    assert diagnostics["advertisement"] == HEARD


async def test_nothing_identifies_the_sensor_nor_the_proxy(
    hass, loaded_entry, advertise
):
    await advertise()
    dump = json.dumps(await async_get_config_entry_diagnostics(hass, loaded_entry))
    assert service_info().name not in dump
    assert not [
        value
        for value in (ADDRESS, "DDEEFF", UUID, DEVICE_ID, LOCAL_KEY, PROXY_ADDRESS)
        if value.lower() in dump.lower()
    ]


async def test_every_datapoint_is_there_as_it_came(
    hass, loaded_entry, advertise, soil_sensor
):
    soil_sensor.report = {
        3: (RAW, b"\xde\xad"),
        5: number(260),
        101: (STRING, b"v2"),
        102: (BOOLEAN, b"\x01"),
        103: position(7),
    }
    await advertise()
    diagnostics = await async_get_config_entry_diagnostics(hass, loaded_entry)
    assert diagnostics["reading"]["soil_moisture"] is None
    assert diagnostics["data_points"] == {
        "3": {"type": "raw", "value": "dead"},
        "5": {"type": "value", "value": 260},
        "101": {"type": "string", "value": "v2"},
        "102": {"type": "boolean", "value": True},
        "103": {"type": "enum", "value": 7},
    }
    json.dumps(diagnostics)


@pytest.mark.parametrize(
    "secret",
    [
        (RAW, b"\x00" + ADDRESS_BYTES),
        (RAW, ADDRESS_BYTES[::-1]),
        (STRING, ADDRESS_BYTES.hex().upper().encode()),
        *((STRING, f"<{text}>".encode()) for text in IDENTIFIERS),
        *((RAW, text.encode()) for text in IDENTIFIERS),
    ],
)
async def test_a_datapoint_that_identifies_the_sensor_is_redacted(
    hass, loaded_entry, advertise, soil_sensor, secret
):
    soil_sensor.report = {101: secret}
    await advertise()
    diagnostics = await async_get_config_entry_diagnostics(hass, loaded_entry)
    assert diagnostics["data_points"]["101"]["value"] == "**REDACTED**"


async def test_the_address_of_another_device_in_a_datapoint_is_masked(
    hass, loaded_entry, advertise, soil_sensor
):
    soil_sensor.report = {101: (STRING, PROXY_ADDRESS.encode())}
    await advertise()
    diagnostics = await async_get_config_entry_diagnostics(hass, loaded_entry)
    assert diagnostics["data_points"]["101"]["value"] == "<address>"


async def test_a_sensor_that_was_not_heard(hass, loaded_entry):
    diagnostics = await async_get_config_entry_diagnostics(hass, loaded_entry)
    assert diagnostics["advertisement"] is None
    assert set(diagnostics["reading"].values()) == {None}


async def test_an_entry_that_failed_to_load(hass, config_entry, advertise):
    hass.config_entries.async_update_entry(
        config_entry, data={**CONFIG_DATA, "product_id": "unknown0"}
    )
    await hass.config_entries.async_setup(config_entry.entry_id)
    assert config_entry.state is ConfigEntryState.SETUP_ERROR
    await advertise()
    diagnostics = await async_get_config_entry_diagnostics(hass, config_entry)
    assert diagnostics["entry"]["data"]["product_id"] == "unknown0"
    assert diagnostics["advertisement"] == HEARD
    assert diagnostics["reading"] is None
    assert diagnostics["data_points"] is None
