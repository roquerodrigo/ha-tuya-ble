"""Base entity for tuya_ble."""

from homeassistant.components.bluetooth.passive_update_coordinator import (
    PassiveBluetoothCoordinatorEntity,
)
from homeassistant.helpers.device_registry import CONNECTION_BLUETOOTH, DeviceInfo

from ..const import MANUFACTURER
from ..coordinators import TuyaBleReadingCoordinator


class TuyaBleEntity(PassiveBluetoothCoordinatorEntity[TuyaBleReadingCoordinator]):
    """Base entity for Tuya BLE."""

    _attr_has_entity_name = True

    @property
    def unique_id(self) -> str:
        """Return a unique id derived from the address of the sensor."""
        return f"{self.coordinator.address}_{self.translation_key}"

    @property
    def device_info(self) -> DeviceInfo:
        """Return the single device of the entry."""
        product = self.coordinator.config_entry.runtime_data.product
        return DeviceInfo(
            connections={(CONNECTION_BLUETOOTH, self.coordinator.address)},
            translation_key=product.translation_key,
            manufacturer=MANUFACTURER,
            model=product.model,
        )
