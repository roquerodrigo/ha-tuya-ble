"""A supported product needs its sensors, its name and its label in the form."""

import json
from pathlib import Path

import pytest

from custom_components import tuya_ble
from custom_components.tuya_ble.products import SUPPORTED_PRODUCTS, get_product
from custom_components.tuya_ble.sensor.product_sensors import SENSORS_BY_PRODUCT


@pytest.mark.parametrize("product_id", [None, "unknown0"])
def test_a_product_that_is_not_supported(product_id):
    assert get_product(product_id) is None


def test_every_product_has_sensors():
    assert SENSORS_BY_PRODUCT.keys() == SUPPORTED_PRODUCTS.keys()
    assert all(SENSORS_BY_PRODUCT.values())


def test_every_product_is_named():
    english = json.loads(
        (Path(tuya_ble.__file__).parent / "translations" / "en.json").read_text()
    )
    names = {product.translation_key for product in SUPPORTED_PRODUCTS.values()}
    assert english["selector"]["product"]["options"].keys() == SUPPORTED_PRODUCTS.keys()
    assert english["device"].keys() == names
