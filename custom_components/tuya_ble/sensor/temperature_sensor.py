"""Sensor with the temperature of the soil."""

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import UnitOfTemperature

from ..entities import TuyaBleEntity


class TuyaBleTemperatureSensor(TuyaBleEntity, SensorEntity):
    """Temperature of the soil."""

    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_icon = "mdi:thermometer"
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 1
    _attr_translation_key = "temperature"

    @property
    def native_value(self) -> float | None:
        """Return the temperature the sensor last reported."""
        return self.coordinator.data.temperature
