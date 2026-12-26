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
