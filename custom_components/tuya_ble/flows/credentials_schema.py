"""Form schema of the credentials of a sensor."""

import probatio
from homeassistant.const import CONF_DEVICE_ID
from homeassistant.helpers import selector

from ..const import CONF_LOCAL_KEY, CONF_PRODUCT_ID
from ..products import SUPPORTED_PRODUCTS


def build_credentials_schema(
    default_device_id: str | None = None,
    *,
    ask_for_product: bool = False,
) -> probatio.Schema:
    """Return the form of the credentials, with the product when it is not known."""
    schema: dict[probatio.Marker, selector.TextSelector | selector.SelectSelector] = {
        probatio.Required(
            CONF_DEVICE_ID,
            default=probatio.UNDEFINED
            if default_device_id is None
            else default_device_id,
        ): selector.TextSelector(
            selector.TextSelectorConfig(type=selector.TextSelectorType.TEXT),
        ),
        probatio.Required(CONF_LOCAL_KEY): selector.TextSelector(
            selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD),
        ),
    }
    if ask_for_product:
        schema[probatio.Required(CONF_PRODUCT_ID)] = selector.SelectSelector(
            selector.SelectSelectorConfig(
                options=sorted(SUPPORTED_PRODUCTS),
                translation_key="product",
            ),
        )
    return probatio.Schema(schema)
