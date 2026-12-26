from dataclasses import replace

import pytest
from homeassistant.config_entries import (
    SOURCE_BLUETOOTH,
    SOURCE_USER,
    ConfigEntryState,
)
from homeassistant.data_entry_flow import FlowResultType
from tuya_ble_sdk import (
    TuyaBleAuthenticationError,
    TuyaBleCloudError,
    TuyaBleConnectionError,
    TuyaBleProtocolError,
)

from custom_components.tuya_ble.const import DOMAIN

from .conftest import ADDRESS, CLOUD_DEVICE, CONFIG_DATA, DEVICE_ID, LOCAL_KEY

CREDENTIALS = {"device_id": DEVICE_ID, "local_key": LOCAL_KEY}
NEW_CREDENTIALS = {"device_id": "eeeeeeeeeeeeeeee", "local_key": "newlocalkey"}
ACCOUNT = {
    "email": "jane.doe@example.com",
    "password": "test-password",
    "country_code": "55",
    "region": "eu",
}
UPDATES = pytest.mark.parametrize(
    "update",
    [
        ("start_reauth_flow", "reauth_confirm", "reauth_successful"),
        ("start_reconfigure_flow", "reconfigure", "reconfigure_successful"),
    ],
)

pytestmark = pytest.mark.usefixtures("soil_sensor")


@pytest.fixture
def discover(hass, advertise):
    """Let a sensor announce itself and return the flow that Home Assistant opens."""

    async def discover(**changes):
        await advertise(**changes)
        [flow] = hass.config_entries.flow.async_progress_by_handler(DOMAIN)
        assert flow["context"]["source"] == SOURCE_BLUETOOTH
        return flow

    return discover


async def _submit(hass, flow, user_input):
    result = await hass.config_entries.flow.async_configure(flow["flow_id"], user_input)
    await hass.async_block_till_done(wait_background_tasks=True)
    return result


async def _choose(hass, flow, method):
    return await _submit(hass, flow, {"next_step_id": method})


async def _start_user_flow(hass):
    return await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )


async def test_a_discovered_sensor_offers_both_ways_to_pair(hass, discover):
    flow = await discover()
    assert flow["step_id"] == "bluetooth_confirm"
    assert flow["context"]["title_placeholders"] == {"name": "SGS01 DDEEFF"}
    result = await hass.config_entries.flow.async_configure(flow["flow_id"])
    assert result["type"] is FlowResultType.MENU
    assert result["menu_options"] == ["account", "manual"]
    assert result["description_placeholders"] == {"name": "SGS01 DDEEFF"}


async def test_typed_credentials_create_the_entry(hass, discover):
    result = await _choose(hass, await discover(), "manual")
    assert result["type"] is FlowResultType.FORM
    assert "product_id" not in result["data_schema"].schema
    padded = {name: f" {value} " for name, value in CREDENTIALS.items()}
    result = await _submit(hass, result, padded)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "SGS01 DDEEFF"
    assert result["data"] == CONFIG_DATA
    assert result["result"].unique_id == ADDRESS.lower()
    assert result["result"].state is ConfigEntryState.LOADED


async def test_the_account_creates_the_entry_and_is_not_stored(
    hass, discover, list_devices
):
    result = await _choose(hass, await discover(), "account")
    result = await _submit(hass, result, ACCOUNT)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == CONFIG_DATA


async def test_a_bound_sensor_is_named_by_its_address(hass, discover):
    flow = await discover(is_bound=True)
    assert flow["context"]["title_placeholders"] == {"name": ADDRESS}


async def test_the_account_names_the_product_of_a_bound_sensor(
    hass, discover, list_devices
):
    result = await _choose(hass, await discover(is_bound=True), "account")
    result = await _submit(hass, result, ACCOUNT)
    assert result["title"] == "SGS01 DDEEFF"
    assert result["data"] == CONFIG_DATA


async def test_the_product_of_a_bound_sensor_is_asked_for(hass, discover):
    result = await _choose(hass, await discover(is_bound=True), "manual")
    assert "product_id" in result["data_schema"].schema
    result = await _submit(hass, result, {**CREDENTIALS, "product_id": "gvygg3m8"})
    assert result["data"] == CONFIG_DATA


@pytest.mark.parametrize(
    ("outcome", "error"),
    [
        ([], "device_not_in_account"),
        ([replace(CLOUD_DEVICE, product_id="unknown0")], "unsupported_product"),
        (TuyaBleAuthenticationError("rejected"), "invalid_auth"),
        (TuyaBleConnectionError("offline"), "cannot_connect"),
        (TuyaBleCloudError("login", "TOO_FREQUENT", "later"), "account_busy"),
        (TuyaBleProtocolError("nonsense"), "unknown"),
    ],
)
async def test_the_account_form_recovers_from_an_error(
    hass, discover, list_devices, outcome, error
):
    result = await _choose(hass, await discover(is_bound=True), "account")
    list_devices.side_effect = [outcome, [CLOUD_DEVICE]]
    result = await _submit(hass, result, ACCOUNT)
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": error}
    suggested = result["data_schema"]({"password": "test-password"})
    assert suggested == ACCOUNT
    result = await _submit(hass, result, ACCOUNT)
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_impossible_credentials_are_refused(hass, discover):
    result = await _choose(hass, await discover(), "manual")
    result = await _submit(hass, result, {"device_id": "  ", "local_key": "12345"})
    assert result["errors"] == {
        "device_id": "invalid_device_id",
        "local_key": "invalid_local_key",
    }
    result = await _submit(hass, result, {**CREDENTIALS, "local_key": "123456"})
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_an_advertisement_that_cannot_be_read_is_not_offered(hass, advertise):
    await advertise(with_uuid=False)
    assert not hass.config_entries.flow.async_progress_by_handler(DOMAIN)
    result = await _start_user_flow(hass)
    assert result["reason"] == "no_devices_found"


async def test_a_sensor_no_proxy_can_connect_to_is_not_listed(hass, advertise):
    await advertise(connectable=False)
    result = await _start_user_flow(hass)
    assert result["reason"] == "no_devices_found"


async def test_a_configured_sensor_is_not_offered_again(hass, config_entry, advertise):
    await advertise()
    assert not hass.config_entries.flow.async_progress_by_handler(DOMAIN)
    result = await _start_user_flow(hass)
    assert result["reason"] == "no_devices_found"


@pytest.mark.parametrize("is_bound", [False, True])
async def test_the_user_picks_a_sensor_seen_nearby(hass, advertise, is_bound):
    await advertise(is_bound=is_bound)
    result = await _start_user_flow(hass)
    assert result["type"] is FlowResultType.FORM
    [options] = [field.container for field in result["data_schema"].schema.values()]
    assert options == {ADDRESS: f"TY ({ADDRESS})"}
    result = await _submit(hass, result, {"address": ADDRESS})
    assert result["step_id"] == "bluetooth_confirm"


async def test_two_sensors_of_one_product_have_their_own_titles(hass, advertise):
    titles = []
    for address in ("02:00:00:00:00:0A", "02:00:00:00:00:0B"):
        await advertise(address=address)
        result = await _start_user_flow(hass)
        result = await _submit(hass, result, {"address": address})
        result = await _choose(hass, result, "manual")
        result = await _submit(hass, result, CREDENTIALS)
        titles.append(result["title"])
    assert titles == ["SGS01 00000A", "SGS01 00000B"]


@UPDATES
async def test_typed_credentials_reload_a_loaded_entry_once(
    hass, loaded_entry, setups, update
):
    start, step, reason = update
    result = await getattr(loaded_entry, start)(hass)
    assert result["type"] is FlowResultType.MENU
    assert result["step_id"] == step
    assert result["description_placeholders"]["name"] == loaded_entry.title
    result = await _choose(hass, result, "manual")
    assert result["data_schema"]({"local_key": "x"})["device_id"] == DEVICE_ID
    assert "product_id" not in result["data_schema"].schema
    result = await _submit(hass, result, NEW_CREDENTIALS)
    assert result["reason"] == reason
    assert loaded_entry.data == {**CONFIG_DATA, **NEW_CREDENTIALS}
    assert loaded_entry.state is ConfigEntryState.LOADED
    assert setups.await_count == 1


@UPDATES
async def test_the_account_reloads_a_loaded_entry_once(
    hass, loaded_entry, setups, list_devices, update
):
    start, _step, reason = update
    list_devices.return_value = [replace(CLOUD_DEVICE, **NEW_CREDENTIALS)]
    result = await _choose(hass, await getattr(loaded_entry, start)(hass), "account")
    result = await _submit(hass, result, ACCOUNT)
    assert result["reason"] == reason
    assert loaded_entry.data == {**CONFIG_DATA, **NEW_CREDENTIALS}
    assert setups.await_count == 1


async def test_the_account_of_another_sensor_is_refused(
    hass, loaded_entry, list_devices
):
    list_devices.return_value = [
        replace(CLOUD_DEVICE, uuid="another uuid", mac="020000000099")
    ]
    result = await _choose(hass, await loaded_entry.start_reauth_flow(hass), "account")
    result = await _submit(hass, result, ACCOUNT)
    assert result["errors"] == {"base": "device_not_in_account"}
    assert loaded_entry.data == CONFIG_DATA


async def test_reconfigure_recovers_an_entry_that_failed_to_load(hass, config_entry):
    hass.config_entries.async_update_entry(
        config_entry, data={**CONFIG_DATA, "product_id": "unknown0"}
    )
    await hass.config_entries.async_setup(config_entry.entry_id)
    assert config_entry.state is ConfigEntryState.SETUP_ERROR
    result = await config_entry.start_reconfigure_flow(hass)
    result = await _choose(hass, result, "manual")
    await _submit(hass, result, {**CREDENTIALS, "product_id": "gvygg3m8"})
    assert config_entry.data == CONFIG_DATA
    assert config_entry.state is ConfigEntryState.LOADED


async def test_a_sensor_that_leaves_while_the_form_is_open_can_still_be_picked(
    hass, advertise, clock, proxy
):
    await advertise()
    form = await _start_user_flow(hass)
    proxy.lose(ADDRESS)
    await advertise(address="02:00:00:00:00:0A")
    await clock.tick(300)
    result = await _submit(hass, form, {"address": ADDRESS})
    result = await _choose(hass, result, "manual")
    result = await _submit(hass, result, CREDENTIALS)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == CONFIG_DATA
