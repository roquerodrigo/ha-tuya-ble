"""Sensor with the coarse level of the battery."""

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.const import EntityCategory

from ..entities import TuyaBleEntity
from ..models import TuyaBleBatteryState

BATTERY_STATES = [state.value for state in TuyaBleBatteryState]


class TuyaBleBatteryStateSensor(TuyaBleEntity, SensorEntity):
    """Coarse level of the battery."""

    _attr_device_class = SensorDeviceClass.ENUM
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:battery-heart-variant"
    _attr_options = BATTERY_STATES
    _attr_translation_key = "battery_state"

    @property
    def native_value(self) -> str | None:
        """Return the level the sensor last reported."""
        return self.coordinator.data.battery_state
