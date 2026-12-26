"""Parser of the advertisement of a sensor."""

from typing import TYPE_CHECKING

from tuya_ble_sdk import TuyaBleError, parse_advertisement

from ...const import LOGGER
from ...models import TuyaBleDiscovery

if TYPE_CHECKING:
    from homeassistant.components.bluetooth import BluetoothServiceInfoBleak


def parse_discovery(service_info: BluetoothServiceInfoBleak) -> TuyaBleDiscovery | None:
    """
    Return the sensor behind an advertisement, or ``None`` when it cannot be paired.

    Only the uuid is mandatory: the handshake needs it, and it ties the sensor to its
    record in the Tuya account. A sensor bound to an account broadcasts no readable
    product.
    """
    try:
        advertisement = parse_advertisement(
            service_info.service_data, service_info.manufacturer_data
        )
    except TuyaBleError as exception:
        LOGGER.debug("Failed to read an advertisement: %s", exception)
        return None
    if advertisement.uuid is None:
        return None
    return TuyaBleDiscovery(
        address=service_info.address,
        name=service_info.name,
        uuid=advertisement.uuid,
        product_id=advertisement.product_id,
    )
