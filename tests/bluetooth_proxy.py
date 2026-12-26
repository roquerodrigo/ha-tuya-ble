"""Bluetooth proxy that the real ``bluetooth`` component listens to."""

from typing import TYPE_CHECKING

from homeassistant.components.bluetooth import async_get_advertisement_callback
from pytest_homeassistant.components.bluetooth import (
    FakeScanner,
    generate_advertisement_data,
)

if TYPE_CHECKING:
    from habluetooth import BluetoothServiceInfoBleak

PROXY_ADDRESS = "02:00:00:00:00:01"
LISTENER_ADDRESS = "02:00:00:00:00:02"


class BluetoothProxy(FakeScanner):
    """Proxy that keeps listing a sensor for as long as it is within reach."""

    def __init__(self, address=PROXY_ADDRESS, *, connectable=True) -> None:
        super().__init__(address, "proxy", connectable=connectable)
        self._within_reach = {}

    @property
    def discovered_devices_and_advertisement_data(self):
        return self._within_reach

    def hear(self, hass, service_info: BluetoothServiceInfoBleak) -> None:
        self._within_reach[service_info.address] = (
            service_info.device,
            generate_advertisement_data(),
        )
        async_get_advertisement_callback(hass)(service_info)

    def lose(self, address: str) -> None:
        self._within_reach.pop(address)
