from tuya_ble_sdk import SERVICE_UUID

from custom_components.tuya_ble.api import parse_discovery
from custom_components.tuya_ble.models import TuyaBleDiscovery

from ...conftest import ADDRESS, PRODUCT_ID, UUID, service_info


def test_a_sensor_that_is_not_bound_names_its_product():
    assert parse_discovery(service_info()) == TuyaBleDiscovery(
        address=ADDRESS, name="TY", uuid=UUID, product_id=PRODUCT_ID
    )


def test_a_bound_sensor_only_discloses_its_uuid():
    assert parse_discovery(service_info(is_bound=True)) == TuyaBleDiscovery(
        address=ADDRESS, name="TY", uuid=UUID, product_id=None
    )


def test_an_advertisement_without_a_uuid_is_not_a_sensor():
    assert parse_discovery(service_info(with_uuid=False)) is None


def test_a_malformed_advertisement_is_not_a_sensor():
    info = service_info()
    info.service_data[SERVICE_UUID] = b"\x00\xff"
    assert parse_discovery(info) is None
