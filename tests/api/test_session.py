import asyncio

import pytest
from bleak.backends.device import BLEDevice
from tuya_ble_sdk import TuyaBleCredentials

from custom_components.tuya_ble.api.session import TuyaBleSession

from ..conftest import ADDRESS, DEVICE_ID, LOCAL_KEY, UUID


async def test_a_cancellation_waits_for_the_disconnection_and_is_not_lost(
    hass, soil_sensor
):
    soil_sensor.may_disconnect.clear()
    session = TuyaBleSession(
        hass,
        BLEDevice(address=ADDRESS, name="TY", details={}),
        TuyaBleCredentials(UUID, DEVICE_ID, LOCAL_KEY),
    )
    read = hass.async_create_task(session.async_read_data_points())
    await soil_sensor.disconnecting.wait()
    for _ in range(2):
        read.cancel()
        await asyncio.sleep(0)
        await asyncio.sleep(0)
    assert not read.done()
    soil_sensor.may_disconnect.set()
    with pytest.raises(asyncio.CancelledError):
        await read
    assert soil_sensor.open_links == 0
