"""Sensor with the charge of the battery."""

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import PERCENTAGE, EntityCategory

from ..entities import TuyaBleEntity


class TuyaBleBatterySensor(TuyaBleEntity, SensorEntity):
    """Remaining charge of the battery."""

    _attr_device_class = SensorDeviceClass.BATTERY
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_translation_key = "battery"

    @property
    def native_value(self) -> int | None:
        """Return the charge the sensor last reported."""
        return self.coordinator.data.battery
