import asyncio
from unittest.mock import patch

import pytest
from homeassistant.components.bluetooth import (
    BluetoothChange,
    BluetoothScanningMode,
    async_register_scanner,
)
from homeassistant.config_entries import SOURCE_REAUTH, ConfigEntryState
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import CoreState

from ..bluetooth_proxy import LISTENER_ADDRESS, BluetoothProxy
from ..conftest import ADDRESS, CONFIG_DATA, service_info
from ..soil_sensor import number

CHECK_SECONDS = 30
MOISTURE = "sensor.soil_sensor_soil_moisture"


@pytest.fixture
def moisture(hass):
    return lambda: hass.states.get(MOISTURE).state


@pytest.fixture
def pass_time(clock, advertise):
    """Let time pass with the sensor in reach, up to the next check for a read."""

    async def pass_time(seconds):
        clock.now += seconds
        await advertise()
        await clock.fire(CHECK_SECONDS)

    return pass_time


@pytest.fixture
def start(hass, config_entry):
    """Set the entry up with an interval between the reads."""

    async def start(scan_interval):
        hass.config_entries.async_update_entry(
            config_entry, options={"scan_interval": scan_interval}
        )
        await hass.config_entries.async_setup(config_entry.entry_id)

    return start


def reauth_flows(hass):
    return hass.config_entries.flow.async_progress_by_handler(
        "tuya_ble", match_context={"source": SOURCE_REAUTH}
    )


async def test_the_first_advertisement_reads_the_sensor_once(
    loaded_entry, advertise, soil_sensor, moisture
):
    await advertise()
    assert moisture() == "42"
    assert soil_sensor.connections == 1
    assert soil_sensor.open_links == 0


async def test_an_advertisement_during_the_startup_is_read_afterwards(
    hass, loaded_entry, advertise, clock, soil_sensor
):
    hass.set_state(CoreState.starting)
    await advertise()
    assert soil_sensor.connections == 0
    hass.set_state(CoreState.running)
    await clock.fire(CHECK_SECONDS)
    assert soil_sensor.connections == 1


async def test_an_equal_advertisement_is_read_when_the_interval_ends(
    start, advertise, pass_time, soil_sensor, moisture
):
    await start(60)
    await advertise()
    soil_sensor.report = {3: number(51)}
    await pass_time(59)
    assert (soil_sensor.connections, moisture()) == (1, "42")
    await pass_time(1)
    assert (soil_sensor.connections, moisture()) == (2, "51")


async def test_the_interval_is_fifteen_minutes_by_default(
    loaded_entry, advertise, pass_time, soil_sensor
):
    await advertise()
    await pass_time(899)
    assert soil_sensor.connections == 1
    await pass_time(1)
    assert soil_sensor.connections == 2


async def test_a_read_that_is_due_waits_up_to_thirty_seconds(
    loaded_entry, advertise, clock, soil_sensor
):
    await advertise()
    clock.now += 900
    await advertise()
    await clock.fire(CHECK_SECONDS - 1)
    assert soil_sensor.connections == 1
    await clock.fire(CHECK_SECONDS)
    assert soil_sensor.connections == 2


async def test_a_sensor_that_stopped_advertising_is_not_read(
    loaded_entry, advertise, clock, soil_sensor
):
    await advertise()
    clock.now += 900
    await clock.fire(CHECK_SECONDS)
    assert soil_sensor.connections == 1


@pytest.mark.parametrize(
    "intervals",
    [
        (900, 1800, 3600, 3600, 3600),
        (60, 120, 240, 480, 960, 1920, 3600, 3600),
    ],
)
async def test_each_failure_in_a_row_doubles_the_interval_up_to_an_hour(
    start, advertise, pass_time, soil_sensor, intervals
):
    await start(intervals[0])
    soil_sensor.is_reachable = False
    await advertise()
    for failures, interval in enumerate(intervals[1:], start=1):
        await pass_time(interval - 1)
        assert soil_sensor.connections == failures
        await pass_time(1)
        assert soil_sensor.connections == failures + 1


async def test_a_successful_read_restores_the_interval(
    loaded_entry, advertise, pass_time, soil_sensor, moisture
):
    soil_sensor.is_reachable = False
    await advertise()
    await pass_time(1800)
    soil_sensor.is_reachable = True
    await pass_time(3600)
    assert (soil_sensor.connections, moisture()) == (3, "42")
    await pass_time(899)
    assert soil_sensor.connections == 3
    await pass_time(1)
    assert soil_sensor.connections == 4


async def test_a_read_queued_behind_another_does_not_connect(
    hass, loaded_entry, advertise, clock, soil_sensor
):
    soil_sensor.may_connect.clear()
    await advertise(wait_background_tasks=False)
    clock.now += 60
    await clock.fire(CHECK_SECONDS, wait_background_tasks=False)
    soil_sensor.may_connect.set()
    await hass.async_block_till_done(wait_background_tasks=True)
    await clock.fire(CHECK_SECONDS)
    assert soil_sensor.connections == 1


async def test_a_failed_read_keeps_the_last_values(
    loaded_entry, advertise, pass_time, soil_sensor, moisture
):
    await advertise()
    soil_sensor.is_reachable = False
    await pass_time(900)
    assert (soil_sensor.connections, moisture()) == (2, "42")


async def test_a_sensor_with_nothing_to_report_keeps_the_last_values(
    loaded_entry, advertise, pass_time, soil_sensor, moisture
):
    await advertise()
    soil_sensor.report = {}
    await pass_time(900)
    assert (soil_sensor.connections, moisture()) == (2, "42")


async def test_three_silent_handshakes_in_a_row_ask_for_credentials(
    hass, loaded_entry, advertise, pass_time, soil_sensor
):
    soil_sensor.local_key = "zzzzzzzzzzzzzzzz"
    await advertise()
    await pass_time(1800)
    assert soil_sensor.connections == 2
    assert not reauth_flows(hass)
    await pass_time(3600)
    assert soil_sensor.connections == 3
    assert len(reauth_flows(hass)) == 1


async def test_a_dismissed_form_returns_after_three_more_silent_handshakes(
    hass, loaded_entry, advertise, pass_time, soil_sensor
):
    soil_sensor.local_key = "zzzzzzzzzzzzzzzz"
    await advertise()
    await pass_time(3600)
    await pass_time(3600)
    [flow] = reauth_flows(hass)
    hass.config_entries.flow.async_abort(flow["flow_id"])
    await pass_time(3600)
    await pass_time(3600)
    assert not reauth_flows(hass)
    await pass_time(3600)
    assert len(reauth_flows(hass)) == 1


async def test_a_successful_read_forgets_the_silent_handshakes(
    hass, loaded_entry, advertise, pass_time, soil_sensor
):
    good_key = soil_sensor.local_key
    soil_sensor.local_key = "zzzzzzzzzzzzzzzz"
    await advertise()
    await pass_time(1800)
    soil_sensor.local_key = good_key
    await pass_time(3600)
    soil_sensor.local_key = "zzzzzzzzzzzzzzzz"
    await pass_time(900)
    await pass_time(1800)
    assert soil_sensor.connections == 5
    assert not reauth_flows(hass)


async def test_another_failure_in_between_restarts_the_count(
    hass, loaded_entry, advertise, pass_time, soil_sensor
):
    soil_sensor.local_key = "zzzzzzzzzzzzzzzz"
    await advertise()
    await pass_time(3600)
    soil_sensor.is_reachable = False
    await pass_time(3600)
    soil_sensor.is_reachable = True
    await pass_time(3600)
    await pass_time(3600)
    assert not reauth_flows(hass)
    await pass_time(3600)
    assert len(reauth_flows(hass)) == 1


async def test_a_sensor_out_of_reach_never_asks_for_credentials(
    hass, loaded_entry, advertise, pass_time, soil_sensor
):
    soil_sensor.is_reachable = False
    await advertise()
    for _ in range(5):
        await pass_time(3600)
    assert soil_sensor.connections == 6
    assert not reauth_flows(hass)


async def test_a_rejected_pairing_asks_for_credentials_at_once(
    hass, loaded_entry, advertise, pass_time, soil_sensor
):
    soil_sensor.accepts_pairing = False
    await advertise()
    assert len(reauth_flows(hass)) == 1
    await pass_time(1799)
    assert soil_sensor.connections == 1


async def test_a_sensor_out_of_reach_at_startup_does_not_hold_the_setup(
    loaded_entry, advertise, clock, soil_sensor, moisture
):
    assert loaded_entry.state is ConfigEntryState.LOADED
    assert moisture() == STATE_UNAVAILABLE
    for _ in range(3):
        await clock.tick(3600)
    assert soil_sensor.connections == 0
    await advertise()
    assert moisture() == "42"


@pytest.mark.usefixtures("loaded_entry")
async def test_availability_follows_the_advertisements(
    advertise, clock, proxy, soil_sensor, moisture
):
    soil_sensor.is_reachable = False
    await advertise()
    assert moisture() == STATE_UNKNOWN
    await clock.tick(300)
    assert moisture() == STATE_UNKNOWN
    proxy.lose(ADDRESS)
    await clock.tick(300)
    assert moisture() == STATE_UNAVAILABLE
    await advertise()
    assert moisture() == STATE_UNKNOWN


async def test_a_sensor_that_returns_shows_the_last_values(
    loaded_entry, advertise, clock, proxy, moisture
):
    await advertise()
    proxy.lose(ADDRESS)
    await clock.tick(300)
    assert moisture() == STATE_UNAVAILABLE
    await advertise()
    assert moisture() == "42"


@pytest.mark.usefixtures("loaded_entry")
async def test_a_sensor_that_returns_through_a_weaker_proxy_is_available(
    hass, advertise, clock, proxy, moisture
):
    """
    Home Assistant does not announce it: another proxy still owns the sensor.

    That one hears it better and cannot connect to it.
    """
    listener = BluetoothProxy(LISTENER_ADDRESS, connectable=False)
    unregister = async_register_scanner(hass, listener)
    await advertise()
    proxy.lose(ADDRESS)
    heard = {"rssi": -40, "source": LISTENER_ADDRESS, "connectable": False}
    listener.hear(hass, service_info(time=clock.now, **heard))
    await clock.tick(300)
    listener.hear(hass, service_info(time=clock.now, **heard))
    assert moisture() == STATE_UNAVAILABLE
    await advertise(rssi=-90)
    assert moisture() == STATE_UNAVAILABLE
    await clock.fire(CHECK_SECONDS)
    assert moisture() == "42"
    unregister()


async def test_an_advertisement_no_proxy_can_connect_to_does_not_count(
    loaded_entry, advertise, soil_sensor, moisture
):
    await advertise(connectable=False)
    assert moisture() == STATE_UNAVAILABLE
    assert soil_sensor.connections == 0


@pytest.fixture
async def mid_read(hass, loaded_entry, advertise, soil_sensor):
    """Return a loaded entry whose sensor is connected and has not answered yet."""
    soil_sensor.answers = False
    with patch("tuya_ble_sdk.client.RESPONSE_TIMEOUT", 60):
        await advertise(wait_background_tasks=False)
        await soil_sensor.connected.wait()
        yield loaded_entry


async def test_unloading_during_a_read_releases_the_sensor(
    hass, mid_read, clock, soil_sensor
):
    assert await hass.config_entries.async_unload(mid_read.entry_id)
    assert mid_read.state is ConfigEntryState.NOT_LOADED
    assert soil_sensor.open_links == 0
    await clock.fire(CHECK_SECONDS)
    assert soil_sensor.connections == 1
    assert not reauth_flows(hass)


async def test_reloading_during_a_read_never_opens_a_second_link(
    hass, mid_read, advertise, soil_sensor
):
    soil_sensor.answers = True
    await hass.config_entries.async_reload(mid_read.entry_id)
    await advertise()
    assert soil_sensor.connections == 2
    assert soil_sensor.most_open_links == 1
    assert soil_sensor.open_links == 0


@pytest.fixture
async def mid_disconnect(loaded_entry, advertise, soil_sensor):
    """Return a loaded entry whose read has ended and whose link is still open."""
    soil_sensor.may_disconnect.clear()
    await advertise(wait_background_tasks=False)
    await soil_sensor.disconnecting.wait()
    return loaded_entry


async def test_unloading_during_the_disconnection_waits_for_it(
    hass, mid_disconnect, soil_sensor
):
    unload = hass.async_create_task(
        hass.config_entries.async_unload(mid_disconnect.entry_id)
    )
    for _ in range(20):
        await asyncio.sleep(0)
    assert not unload.done()
    assert soil_sensor.open_links == 1
    soil_sensor.may_disconnect.set()
    assert await unload
    assert soil_sensor.open_links == 0


async def test_reloading_during_the_disconnection_never_opens_a_second_link(
    hass, mid_disconnect, advertise, soil_sensor
):
    hass.loop.call_later(0.05, soil_sensor.may_disconnect.set)
    await hass.config_entries.async_reload(mid_disconnect.entry_id)
    await advertise()
    assert soil_sensor.connections == 2
    assert soil_sensor.most_open_links == 1


async def test_a_disconnection_that_hangs_does_not_hold_the_unload(
    hass, mid_read, soil_sensor
):
    """Home Assistant waits ten seconds. The slowest case uses the real times."""
    soil_sensor.may_disconnect.clear()
    started = hass.loop.time()
    assert await hass.config_entries.async_unload(mid_read.entry_id)
    assert mid_read.state is ConfigEntryState.NOT_LOADED
    assert hass.loop.time() - started < 8


async def test_unloading_while_the_report_is_awaited_releases_the_sensor(
    hass, loaded_entry, advertise, soil_sensor
):
    soil_sensor.report = {}
    with patch("tuya_ble_sdk.client.FIRST_REPORT_TIMEOUT", 60):
        await advertise(wait_background_tasks=False)
        await soil_sensor.asked_for_report.wait()
        assert await hass.config_entries.async_unload(loaded_entry.entry_id)
    assert (soil_sensor.connections, soil_sensor.open_links) == (1, 0)


async def test_stopping_home_assistant_during_a_read_releases_the_sensor(
    hass, mid_read, soil_sensor
):
    await hass.async_stop(force=True)
    assert soil_sensor.open_links == 0


def records_of(caplog):
    return [
        (record.levelname, record.exc_info is not None)
        for record in caplog.records
        if record.name.startswith("custom_components.tuya_ble")
        and record.levelname != "DEBUG"
    ]


async def test_an_outage_is_logged_once_as_information(
    loaded_entry, advertise, pass_time, soil_sensor, caplog
):
    soil_sensor.is_reachable = False
    await advertise()
    await pass_time(3600)
    assert records_of(caplog) == [("INFO", False)]
    soil_sensor.is_reachable = True
    await pass_time(3600)
    await pass_time(900)
    assert records_of(caplog) == [("INFO", False), ("INFO", False)]


async def test_a_failure_the_sdk_lets_through_also_doubles_the_interval(
    loaded_entry, advertise, pass_time, soil_sensor, caplog
):
    soil_sensor.write_error = EOFError()
    await advertise()
    assert soil_sensor.open_links == 0
    assert records_of(caplog) == [("INFO", False)]
    assert "EOFError" in caplog.text
    await pass_time(1799)
    assert soil_sensor.connections == 1
    await pass_time(1)
    assert soil_sensor.connections == 2


async def test_the_log_never_identifies_the_sensor(
    loaded_entry, advertise, pass_time, soil_sensor, caplog
):
    soil_sensor.is_reachable = False
    await advertise()
    soil_sensor.is_reachable = True
    soil_sensor.accepts_pairing = False
    await pass_time(3600)
    soil_sensor.accepts_pairing = True
    await pass_time(3600)
    lines = [
        record.getMessage()
        for record in caplog.records
        if record.name.startswith("custom_components.tuya_ble")
    ]
    assert lines
    assert not [
        value
        for value in (ADDRESS, "DDEEFF", *CONFIG_DATA.values())
        if value != "gvygg3m8" and value in "\n".join(lines)
    ]


@pytest.mark.usefixtures("loaded_entry")
async def test_the_refused_key_is_logged_once_while_the_form_is_open(
    hass, advertise, pass_time, soil_sensor, caplog
):
    soil_sensor.accepts_pairing = False
    await advertise()
    await pass_time(3600)
    assert len(reauth_flows(hass)) == 1
    assert soil_sensor.connections == 2
    assert [level for level, _ in records_of(caplog)].count("WARNING") == 1


async def test_a_bug_logs_its_traceback_once_until_the_next_reading(
    loaded_entry, advertise, pass_time, soil_sensor, caplog
):
    soil_sensor.is_reachable = False
    await advertise()
    soil_sensor.is_reachable = True
    bug = KeyError(f"no path for dev_{ADDRESS.replace(':', '_')}")
    soil_sensor.write_error = bug
    await pass_time(3600)
    await pass_time(3600)
    errors = [
        record.getMessage()
        for record in caplog.records
        if record.levelname == "ERROR" and "tuya_ble" in record.name
    ]
    assert len(errors) == 1
    assert "Traceback (most recent call last)" in errors[0]
    assert "in write_gatt_char" in errors[0]
    assert "KeyError" in errors[0]
    assert "AA_BB" not in errors[0]
    soil_sensor.write_error = None
    await pass_time(3600)
    soil_sensor.write_error = bug
    await pass_time(3600)
    assert caplog.text.count("Traceback (most recent call last)") == 2


@pytest.mark.usefixtures("loaded_entry")
async def test_a_refused_key_adds_nothing_to_an_open_reconfiguration(
    hass, config_entry, advertise, soil_sensor, caplog
):
    await config_entry.start_reconfigure_flow(hass)
    soil_sensor.accepts_pairing = False
    await advertise()
    assert soil_sensor.connections == 1
    assert not reauth_flows(hass)
    assert "WARNING" not in [level for level, _ in records_of(caplog)]


async def test_the_sensor_is_heard_without_an_active_scan(loaded_entry):
    """A scan request would cost battery at every advertisement."""
    coordinator = loaded_entry.runtime_data.coordinator
    assert coordinator.mode is BluetoothScanningMode.PASSIVE


async def test_a_sensor_nobody_can_connect_to_is_not_read(
    hass, loaded_entry, clock, soil_sensor
):
    """The last path that could connect may be gone when the check runs."""
    listener = BluetoothProxy(LISTENER_ADDRESS, connectable=False)
    unregister = async_register_scanner(hass, listener)
    heard = service_info(time=clock.now, source=LISTENER_ADDRESS, connectable=False)
    listener.hear(hass, heard)
    loaded_entry.runtime_data.coordinator._async_handle_bluetooth_event(
        heard, BluetoothChange.ADVERTISEMENT
    )
    await hass.async_block_till_done(wait_background_tasks=True)
    assert soil_sensor.connections == 0
    unregister()
