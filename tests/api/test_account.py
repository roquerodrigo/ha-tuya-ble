from dataclasses import replace

import pytest
from tuya_ble_sdk import (
    TuyaBleAuthenticationError,
    TuyaBleCloudError,
    TuyaBleConnectionError,
    TuyaBleProtocolError,
)

from custom_components.tuya_ble.api import (
    TuyaBleAccount,
    TuyaBleApiClientAuthenticationError,
    TuyaBleApiClientCommunicationError,
    TuyaBleApiClientError,
    TuyaBleApiClientResponseError,
)

from ..conftest import ADDRESS, CLOUD_DEVICE, UUID

CREDENTIALS = {
    "email": "jane.doe@example.com",
    "password": "test-password",
    "country_code": "55",
    "region": "us",
}
OTHER_DEVICE = replace(CLOUD_DEVICE, uuid="another uuid", mac="020000000099")


@pytest.fixture
def find(hass, list_devices):
    account = TuyaBleAccount(hass, CREDENTIALS)
    return lambda: account.async_find_device(UUID, ADDRESS)


async def test_the_uuid_finds_the_device(find, list_devices):
    found = replace(CLOUD_DEVICE, mac="")
    list_devices.return_value = [OTHER_DEVICE, found]
    assert await find() == found


async def test_the_address_finds_a_device_with_an_older_uuid(find, list_devices):
    found = replace(CLOUD_DEVICE, uuid="older uuid", mac=ADDRESS.lower())
    list_devices.return_value = [OTHER_DEVICE, found]
    assert await find() == found


@pytest.mark.parametrize(
    "devices", [[], [OTHER_DEVICE], [replace(OTHER_DEVICE, mac="")]]
)
async def test_a_device_the_account_does_not_have(find, list_devices, devices):
    list_devices.return_value = devices
    assert await find() is None


@pytest.mark.parametrize(
    ("raised", "error"),
    [
        (TuyaBleAuthenticationError("rejected"), TuyaBleApiClientAuthenticationError),
        (TuyaBleConnectionError("offline"), TuyaBleApiClientCommunicationError),
        (
            TuyaBleCloudError("login", "REQUEST_TOO_FREQUENTLY", "later"),
            TuyaBleApiClientResponseError,
        ),
        (TuyaBleProtocolError("nonsense"), TuyaBleApiClientError),
    ],
)
async def test_each_error_of_the_library_has_its_own(find, list_devices, raised, error):
    list_devices.side_effect = raised
    with pytest.raises(TuyaBleApiClientError) as wrapped:
        await find()
    assert type(wrapped.value) is error
