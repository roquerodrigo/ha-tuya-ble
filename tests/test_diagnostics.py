from custom_components.tuya_ble.diagnostics import async_get_config_entry_diagnostics


async def test_the_reading_and_how_the_sensor_was_heard(hass, loaded_entry, advertise):
    await advertise()
    diagnostics = await async_get_config_entry_diagnostics(hass, loaded_entry)
    assert diagnostics["reading"] == {
        "soil_moisture": 42,
        "temperature": 26.0,
        "battery": 77,
        "battery_state": "middle",
    }
    assert diagnostics["advertisement"]["rssi"] == -67
    assert diagnostics["advertisement"]["connectable"] is True


async def test_a_sensor_that_was_not_heard(hass, loaded_entry):
    diagnostics = await async_get_config_entry_diagnostics(hass, loaded_entry)
    assert diagnostics["advertisement"] is None
    assert set(diagnostics["reading"].values()) == {None}
