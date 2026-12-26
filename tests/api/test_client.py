import asyncio
import gc
from unittest.mock import patch

import pytest
from bleak.backends.device import BLEDevice
from tuya_ble_sdk import TuyaBleCredentials

from custom_components.tuya_ble.api import (
    TuyaBleApiClient,
    TuyaBleApiClientAuthenticationError,
    TuyaBleApiClientCommunicationError,
    TuyaBleApiClientError,
    TuyaBleApiClientHandshakeTimeoutError,
)
from custom_components.tuya_ble.models import TuyaBleReading

from ..conftest import ADDRESS, DEVICE_ID, LOCAL_KEY, UUID
from ..soil_sensor import VALUE

LAST_KNOWN = TuyaBleReading(soil_moisture=51)


@pytest.fixture
def read(hass, soil_sensor):
    client = TuyaBleApiClient(hass, TuyaBleCredentials(UUID, DEVICE_ID, LOCAL_KEY))
    device = BLEDevice(address=ADDRESS, name="TY", details={})
    return lambda: client.async_get_reading(device, LAST_KNOWN)


def leave(sensor):
    sensor.is_reachable = False


def use_another_key(sensor):
    sensor.local_key = "zzzzzzzzzzzzzzzz"


def refuse_the_pairing(sensor):
    sensor.accepts_pairing = False


def report_nonsense(sensor):
    sensor.report = {3: (VALUE, b"\x00" * 200), 4: (99, b"\x00")}


async def test_a_read_leaves_no_link_open(read, soil_sensor):
    reading = await read()
    assert (reading.soil_moisture, reading.temperature) == (42, 26.0)
    assert (reading.battery, reading.battery_state) == (77, "middle")
    assert (soil_sensor.connections, soil_sensor.open_links) == (1, 0)


@pytest.mark.parametrize(
    ("fail", "error"),
    [
        (leave, TuyaBleApiClientCommunicationError),
        (use_another_key, TuyaBleApiClientHandshakeTimeoutError),
        (refuse_the_pairing, TuyaBleApiClientAuthenticationError),
    ],
)
async def test_a_failed_read_leaves_no_link_open(read, soil_sensor, fail, error):
    fail(soil_sensor)
    with pytest.raises(TuyaBleApiClientError) as raised:
        await read()
    assert type(raised.value) is error
    assert (soil_sensor.connections, soil_sensor.open_links) == (1, 0)


async def test_a_report_that_cannot_be_read_keeps_the_last_values(read, soil_sensor):
    report_nonsense(soil_sensor)
    assert await read() == LAST_KNOWN


async def test_a_cancellation_waits_for_the_disconnection_and_is_not_lost(
    hass, read, soil_sensor
):
    soil_sensor.may_disconnect.clear()
    task = hass.async_create_task(read())
    await soil_sensor.disconnecting.wait()
    task.cancel()
    hass.loop.call_later(0.05, soil_sensor.may_disconnect.set)
    with pytest.raises(asyncio.CancelledError):
        await task
    assert soil_sensor.open_links == 0


async def test_a_cancelled_session_is_waited_for(hass, read, soil_sensor):
    soil_sensor.answers = False
    soil_sensor.may_disconnect.clear()
    with (
        patch("tuya_ble_sdk.client.RESPONSE_TIMEOUT", 60),
        patch("custom_components.tuya_ble.api.client.CANCELLATION_GRACE_SECONDS", 0.01),
    ):
        task = hass.async_create_task(read())
        await soil_sensor.connected.wait()
        task.cancel()
        await soil_sensor.disconnecting.wait()
        hass.loop.call_later(0.05, soil_sensor.may_disconnect.set)
        with pytest.raises(asyncio.CancelledError):
            await task
    assert soil_sensor.open_links == 0


async def test_a_second_cancellation_leaves_no_session_behind(hass, read, soil_sensor):
    soil_sensor.answers = False
    with patch("tuya_ble_sdk.client.RESPONSE_TIMEOUT", 60):
        task = hass.async_create_task(read())
        await soil_sensor.connected.wait()
        for _ in range(2):
            task.cancel()
            await asyncio.sleep(0)
            await asyncio.sleep(0)
        with pytest.raises(asyncio.CancelledError):
            await task
        async with asyncio.timeout(5):
            await soil_sensor.disconnecting.wait()
    assert soil_sensor.open_links == 0


async def test_a_failure_after_the_cancellation_is_not_logged(
    hass, read, soil_sensor, caplog
):
    soil_sensor.may_connect.clear()
    soil_sensor.is_reachable = False
    task = hass.async_create_task(read())
    await asyncio.sleep(0)
    task.cancel()
    hass.loop.call_later(0.05, soil_sensor.may_connect.set)
    with pytest.raises(asyncio.CancelledError):
        await task
    del task
    gc.collect()
    await asyncio.sleep(0)
    assert not [record for record in caplog.records if record.levelname == "ERROR"]
