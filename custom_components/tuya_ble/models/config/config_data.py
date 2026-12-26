"""What a config entry persists about a sensor."""

from typing import TypedDict


class TuyaBleConfigData(TypedDict):
    """
    What a config entry persists about a sensor.

    The address and the uuid come from the advertisement. The device id and the local
    key come from the Tuya account.
    """

    address: str
    product_id: str
    uuid: str
    device_id: str
    local_key: str
