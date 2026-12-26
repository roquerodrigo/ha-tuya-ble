import json

from homeassistant.config_entries import ConfigEntryState

from custom_components.tuya_ble.diagnostics import async_get_config_entry_diagnostics

from .bluetooth_proxy import PROXY_ADDRESS
from .conftest import ADDRESS, CONFIG_DATA, DEVICE_ID, LOCAL_KEY, UUID, service_info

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
