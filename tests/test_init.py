from __future__ import annotations

from homeassistant.config_entries import ConfigEntryState

from custom_components.tuya_ble.const import DOMAIN


async def test_the_entry_loads(setup_integration):
    assert setup_integration.state is ConfigEntryState.LOADED


async def test_the_runtime_data_carries_the_product(setup_integration):
    assert setup_integration.runtime_data.product.model == "SGS01"


async def test_the_entry_unloads(hass, setup_integration):
    assert await hass.config_entries.async_unload(setup_integration.entry_id)
    await hass.async_block_till_done()

    assert setup_integration.state is ConfigEntryState.NOT_LOADED


async def test_an_unknown_product_refuses_to_set_up(
    hass, mock_client, enable_custom_integrations
):
    from pytest_homeassistant.common import MockConfigEntry

    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            "address": "AA:BB:CC:DD:EE:FF",
            "product_id": "unknown1",
            "uuid": "x" * 16,
            "device_id": "d" * 16,
            "local_key": "k" * 16,
        },
        unique_id="aa:bb:cc:dd:ee:ff",
    )
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.SETUP_ERROR


async def test_an_advertisement_of_a_configured_sensor_reads_it_once(
    hass, setup_integration, mock_client
):
    """Home Assistant writes the discovery it made to the entry, without a reload."""
    from .conftest import inject_advertisement

    coordinator = setup_integration.runtime_data.coordinator
    inject_advertisement(hass)
    await hass.async_block_till_done()

    assert setup_integration.discovery_keys
    assert setup_integration.runtime_data.coordinator is coordinator
    assert mock_client.async_read_data_points.await_count == 1


async def test_the_device_is_registered_by_its_bluetooth_connection(
    hass, setup_integration
):
    from homeassistant.helpers import device_registry as dr

    from .conftest import ADDRESS

    registry = dr.async_get(hass)
    device = registry.async_get_device_by_connection(
        (dr.CONNECTION_BLUETOOTH, ADDRESS), setup_integration.entry_id
    )

    assert device is not None
    assert device.manufacturer == "Tuya"
    assert device.model == "SGS01"


async def test_the_clock_drives_a_reading(hass, setup_integration, mock_client):
    """
    The timer registration itself must be covered, not just the callback.

    Home Assistant drops a repeated advertisement and these sensors broadcast a
    constant one, so this registration is the only thing that keeps them
    updating; without a clock-driven test it can be deleted or misspelled with
    the suite still green.
    """
    from datetime import timedelta
    from unittest.mock import patch

    from homeassistant.util import dt as dt_util
    from pytest_homeassistant.common import async_fire_time_changed

    from custom_components.tuya_ble.const import POLL_CHECK_INTERVAL_SECONDS

    from .conftest import service_info

    mock_client.async_read_data_points.reset_mock()

    with (
        patch(
            "custom_components.tuya_ble.coordinator.async_last_service_info",
            return_value=service_info(),
        ),
        patch(
            "custom_components.tuya_ble.coordinator.async_ble_device_from_address",
            return_value=service_info().device,
        ),
    ):
        async_fire_time_changed(
            hass,
            dt_util.utcnow() + timedelta(seconds=POLL_CHECK_INTERVAL_SECONDS + 1),
        )
        await hass.async_block_till_done()

    assert mock_client.async_read_data_points.await_count == 1


async def test_the_clock_stops_driving_readings_after_unload(
    hass, setup_integration, mock_client
):
    from datetime import timedelta
    from unittest.mock import patch

    from homeassistant.util import dt as dt_util
    from pytest_homeassistant.common import async_fire_time_changed

    from custom_components.tuya_ble.const import POLL_CHECK_INTERVAL_SECONDS

    from .conftest import service_info

    await hass.config_entries.async_unload(setup_integration.entry_id)
    await hass.async_block_till_done()
    mock_client.async_read_data_points.reset_mock()

    with (
        patch(
            "custom_components.tuya_ble.coordinator.async_last_service_info",
            return_value=service_info(),
        ),
        patch(
            "custom_components.tuya_ble.coordinator.async_ble_device_from_address",
            return_value=service_info().device,
        ),
    ):
        async_fire_time_changed(
            hass,
            dt_util.utcnow() + timedelta(seconds=POLL_CHECK_INTERVAL_SECONDS + 1),
        )
        await hass.async_block_till_done()

    assert mock_client.async_read_data_points.await_count == 0
