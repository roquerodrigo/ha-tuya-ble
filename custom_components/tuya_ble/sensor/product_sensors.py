"""Sensors each product has."""

from types import MappingProxyType
from typing import TYPE_CHECKING

from ..const import PRODUCT_ID_SOIL_SENSOR
from .battery_sensor import TuyaBleBatterySensor
from .battery_state_sensor import TuyaBleBatteryStateSensor
from .soil_moisture_sensor import TuyaBleSoilMoistureSensor
from .temperature_sensor import TuyaBleTemperatureSensor

if TYPE_CHECKING:
    from collections.abc import Mapping

    from ..entities import TuyaBleEntity
    from ..models import TuyaBleData

SENSORS_BY_PRODUCT: Mapping[str, tuple[type[TuyaBleEntity], ...]] = MappingProxyType(
    {
        PRODUCT_ID_SOIL_SENSOR: (
            TuyaBleSoilMoistureSensor,
            TuyaBleTemperatureSensor,
            TuyaBleBatterySensor,
            TuyaBleBatteryStateSensor,
        ),
    }
)


def build_product_sensors(data: TuyaBleData) -> list[TuyaBleEntity]:
    """Return the sensors of the product of an entry."""
    return [
        sensor(data.coordinator)
        for sensor in SENSORS_BY_PRODUCT[data.product.product_id]
    ]
