"""Sensor with the moisture of the soil."""

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import PERCENTAGE

from ..entities import TuyaBleEntity


class TuyaBleSoilMoistureSensor(TuyaBleEntity, SensorEntity):
    """Moisture of the soil."""

    _attr_device_class = SensorDeviceClass.MOISTURE
    _attr_icon = "mdi:water-percent"
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_translation_key = "soil_moisture"

    @property
    def native_value(self) -> int | None:
        """Return the moisture the sensor last reported."""
        return self.coordinator.data.soil_moisture
