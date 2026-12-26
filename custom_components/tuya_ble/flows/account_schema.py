"""Form schema of the Tuya account."""

from typing import TYPE_CHECKING

import probatio
from homeassistant.const import CONF_EMAIL, CONF_PASSWORD, CONF_REGION
from homeassistant.helpers import selector
from tuya_ble_sdk import DEFAULT_REGION, REGIONS

from ..const import CONF_COUNTRY_CODE

if TYPE_CHECKING:
    from ..models import TuyaBleAccountCredentials


def build_account_schema(
    defaults: TuyaBleAccountCredentials | None = None,
) -> probatio.Schema:
    """Return the form of the account, optionally with what was already typed."""
    return probatio.Schema(
        {
            probatio.Required(
                CONF_EMAIL,
                default=defaults["email"] if defaults else probatio.UNDEFINED,
            ): selector.TextSelector(
                selector.TextSelectorConfig(type=selector.TextSelectorType.EMAIL),
            ),
            probatio.Required(CONF_PASSWORD): selector.TextSelector(
                selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD),
            ),
            probatio.Required(
                CONF_COUNTRY_CODE,
                default=defaults["country_code"] if defaults else probatio.UNDEFINED,
            ): selector.TextSelector(
                selector.TextSelectorConfig(type=selector.TextSelectorType.TEXT),
            ),
            probatio.Required(
                CONF_REGION,
                default=defaults["region"] if defaults else DEFAULT_REGION,
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=list(REGIONS),
                    mode=selector.SelectSelectorMode.DROPDOWN,
                    translation_key="region",
                ),
            ),
        },
    )
