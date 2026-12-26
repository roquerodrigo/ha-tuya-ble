from homeassistant.config_entries import ConfigEntryState

from .conftest import CONFIG_DATA


async def test_setup_and_unload(hass, loaded_entry, advertise, clock, soil_sensor):
    assert loaded_entry.state is ConfigEntryState.LOADED
    assert await hass.config_entries.async_unload(loaded_entry.entry_id)
    assert loaded_entry.state is ConfigEntryState.NOT_LOADED
    await advertise()
    await clock.fire(30)
    assert soil_sensor.connections == 0


async def test_an_unsupported_product_refuses_to_set_up(hass, config_entry):
    hass.config_entries.async_update_entry(
        config_entry, data={**CONFIG_DATA, "product_id": "unknown0"}
    )
    await hass.config_entries.async_setup(config_entry.entry_id)
    assert config_entry.state is ConfigEntryState.SETUP_ERROR
    assert config_entry.error_reason_translation_key == "unsupported_product"


async def test_hearing_a_configured_sensor_does_not_reload_it(
    loaded_entry, advertise, soil_sensor
):
    """Home Assistant writes the discovery to the entry, which is not a change of it."""
    coordinator = loaded_entry.runtime_data.coordinator
    await advertise()
    assert loaded_entry.discovery_keys
    assert loaded_entry.runtime_data.coordinator is coordinator
    assert soil_sensor.connections == 1
