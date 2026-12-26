"""Sensor seen over Bluetooth."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class TuyaBleDiscovery:
    """Sensor seen over Bluetooth, whose product is only known while it is not bound."""

    address: str
    name: str
    uuid: str
    product_id: str | None
