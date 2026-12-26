"""Runtime data stored on the config entry."""

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry

    from ..coordinators import TuyaBleReadingCoordinator
    from .product import TuyaBleProduct


@dataclass(frozen=True, slots=True)
class TuyaBleData:
    """What a loaded entry of Tuya BLE holds."""

    coordinator: TuyaBleReadingCoordinator
    product: TuyaBleProduct


type TuyaBleConfigEntry = ConfigEntry[TuyaBleData]
