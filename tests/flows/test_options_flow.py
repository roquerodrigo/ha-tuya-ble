import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.data_entry_flow import FlowResultType, InvalidData


async def test_the_form_starts_with_the_default(hass, loaded_entry):
    result = await hass.config_entries.options.async_init(loaded_entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    assert result["data_schema"]({}) == {"scan_interval": 900}


async def test_the_form_starts_with_the_stored_value(hass, loaded_entry):
    hass.config_entries.async_update_entry(
        loaded_entry, options={"scan_interval": 300.0}
    )
    result = await hass.config_entries.options.async_init(loaded_entry.entry_id)
    assert result["data_schema"]({}) == {"scan_interval": 300}


async def test_a_new_interval_reloads_the_entry_once(hass, loaded_entry, setups):
    flow = await hass.config_entries.options.async_init(loaded_entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        flow["flow_id"], {"scan_interval": 60.0}
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert loaded_entry.options == {"scan_interval": 60}
    assert isinstance(loaded_entry.options["scan_interval"], int)
    assert loaded_entry.state is ConfigEntryState.LOADED
    assert loaded_entry.runtime_data.coordinator.poll_interval_seconds == 60
    assert setups.await_count == 1


async def test_the_shortest_interval_is_one_minute(hass, loaded_entry):
    flow = await hass.config_entries.options.async_init(loaded_entry.entry_id)
    with pytest.raises(InvalidData):
        await hass.config_entries.options.async_configure(
            flow["flow_id"], {"scan_interval": 59}
        )
    await hass.config_entries.options.async_configure(
        flow["flow_id"], {"scan_interval": 60}
    )
    assert loaded_entry.options == {"scan_interval": 60}
