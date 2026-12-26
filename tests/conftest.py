from hashlib import md5
from typing import TYPE_CHECKING
from unittest.mock import AsyncMock, patch

import pytest
from bleak.backends.device import BLEDevice
from habluetooth import BluetoothServiceInfoBleak
from homeassistant.components.bluetooth import async_register_scanner
from pytest_homeassistant.common import MockConfigEntry
from tuya_ble_sdk import SERVICE_UUID, CloudDevice, TuyaBleCloudClient
from tuya_ble_sdk.crypto import encrypt
from tuya_ble_sdk.protocol import MANUFACTURER_DATA_IDENTIFIER

from custom_components import tuya_ble
from custom_components.tuya_ble.const import DOMAIN

from .bluetooth_proxy import PROXY_ADDRESS, BluetoothProxy
from .clock import READERS, Clock
from .soil_sensor import SoilSensor

if TYPE_CHECKING:
    from collections.abc import Callable, Generator

ADDRESS = "AA:BB:CC:DD:EE:FF"
PRODUCT_ID = "gvygg3m8"
UUID = "0123456789abcdef"
DEVICE_ID = "dddddddddddddddd"
LOCAL_KEY = "abcdef0123456789"
OBFUSCATED_PRODUCT_RECORD = bytes.fromhex("00112233445566ff")

CONFIG_DATA = {
    "address": ADDRESS,
    "product_id": PRODUCT_ID,
    "uuid": UUID,
    "device_id": DEVICE_ID,
    "local_key": LOCAL_KEY,
}
CLOUD_DEVICE = CloudDevice(
    device_id=DEVICE_ID,
    local_key=LOCAL_KEY,
    uuid=UUID,
    mac=ADDRESS.replace(":", ""),
    product_id=PRODUCT_ID,
    name="Soil sensor",
)


@pytest.fixture(autouse=True)
def fail_on_deprecated_usage(caplog) -> Generator:
    yield
    assert not [
        record.getMessage()
        for phase in ("setup", "call")
        for record in caplog.get_records(phase)
        if record.name == "homeassistant.helpers.frame"
    ]


def encrypted_uuid_for(product_record: bytes, uuid: str = UUID) -> bytes:
    """Encrypt a uuid the way an advertisement carries it."""
    key = md5(product_record).digest()
    return encrypt(key, key, uuid.encode())


def service_info(
    *,
    address: str = ADDRESS,
    is_bound: bool = False,
    with_uuid: bool = True,
    connectable: bool = True,
    **heard: float | str,
) -> BluetoothServiceInfoBleak:
    """
    Return what Home Assistant hears from a sensor.

    One bound to a Tuya account broadcasts bytes that name no product and still
    decrypt the uuid.
    """
    record = OBFUSCATED_PRODUCT_RECORD if is_bound else PRODUCT_ID.encode()
    uuid_record = bytes([0x80, 3, 0, 0, 1, 0]) + encrypted_uuid_for(record)
    return BluetoothServiceInfoBleak(
        name="TY",
        address=address,
        manufacturer_data=(
            {MANUFACTURER_DATA_IDENTIFIER: uuid_record} if with_uuid else {}
        ),
        service_data={SERVICE_UUID: b"\x00" + record},
        service_uuids=[SERVICE_UUID],
        device=BLEDevice(address=address, name="TY", details={}),
        advertisement=None,
        connectable=connectable,
        tx_power=None,
        **{"rssi": -67, "source": PROXY_ADDRESS, "time": 0} | heard,
    )


@pytest.fixture
def soil_sensor() -> Generator[SoilSensor]:
    """Put a soil sensor under the SDK, which waits for it only briefly."""
    sensor = SoilSensor(LOCAL_KEY)
    with patch.multiple(
        "tuya_ble_sdk.client",
        establish_connection=sensor.connect,
        RESPONSE_TIMEOUT=0.05,
        FIRST_REPORT_TIMEOUT=0.05,
        REPORT_QUIET_PERIOD=0.01,
    ):
        yield sensor


@pytest.fixture
def clock(hass) -> Generator[Clock]:
    clock = Clock(hass)
    patches = [patch(reader, clock.read) for reader in READERS]
    for each in patches:
        each.start()
    yield clock
    for each in patches:
        each.stop()


@pytest.fixture
def proxy(hass, enable_bluetooth, clock) -> Generator[BluetoothProxy]:
    """Bring the ``bluetooth`` component up with a proxy that can connect."""
    proxy = BluetoothProxy()
    unregister = async_register_scanner(hass, proxy, connection_slots=3)
    yield proxy
    unregister()


@pytest.fixture
def advertise(hass, proxy, clock) -> Callable:
    """Let a sensor announce itself and Home Assistant do what follows from it."""

    async def advertise(*, wait_background_tasks=True, **changes) -> None:
        proxy.hear(hass, service_info(time=clock.now, **changes))
        await hass.async_block_till_done(wait_background_tasks=wait_background_tasks)

    return advertise


@pytest.fixture
def config_entry(hass, proxy, soil_sensor) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="SGS01 DDEEFF",
        data=CONFIG_DATA,
        unique_id=ADDRESS.lower(),
    )
    entry.add_to_hass(hass)
    return entry


@pytest.fixture
async def loaded_entry(hass, config_entry) -> MockConfigEntry:
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    return config_entry


@pytest.fixture
def list_devices() -> Generator[AsyncMock]:
    """Replace the only request to the Tuya account, everywhere it is used."""
    with patch.object(
        TuyaBleCloudClient, "async_list_devices", autospec=True
    ) as list_devices:
        list_devices.return_value = [CLOUD_DEVICE]
        yield list_devices


@pytest.fixture
def setups() -> Generator[AsyncMock]:
    """Count how many times an entry is set up."""
    with patch.object(
        tuya_ble, "async_setup_entry", wraps=tuya_ble.async_setup_entry
    ) as setups:
        yield setups
