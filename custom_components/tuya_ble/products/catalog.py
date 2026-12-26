"""Catalog of the supported products."""

from types import MappingProxyType
from typing import TYPE_CHECKING

from ..const import PRODUCT_ID_SOIL_SENSOR
from ..models import TuyaBleProduct

if TYPE_CHECKING:
    from collections.abc import Mapping

SUPPORTED_PRODUCTS: Mapping[str, TuyaBleProduct] = MappingProxyType(
    {
        PRODUCT_ID_SOIL_SENSOR: TuyaBleProduct(
            product_id=PRODUCT_ID_SOIL_SENSOR,
            translation_key="soil_sensor",
            model="SGS01",
        ),
    }
)


def get_product(product_id: str | None) -> TuyaBleProduct | None:
    """Return a product, or ``None`` when it is not known or not supported."""
    return None if product_id is None else SUPPORTED_PRODUCTS.get(product_id)
