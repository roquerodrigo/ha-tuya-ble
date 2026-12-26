"""Diagnostics support for tuya_ble."""

from dataclasses import asdict
from typing import TYPE_CHECKING

from homeassistant.components.bluetooth import async_last_service_info
from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_ADDRESS, CONF_DEVICE_ID

from .const import CONF_LOCAL_KEY, CONF_UUID

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from .models import JsonObject, TuyaBleConfigEntry, TuyaBleDiagnosticsPayload

TO_REDACT: frozenset[str] = frozenset({CONF_DEVICE_ID, CONF_LOCAL_KEY, CONF_UUID})


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant,
    entry: TuyaBleConfigEntry,
) -> TuyaBleDiagnosticsPayload:
    """Return diagnostics for a config entry."""
    return {
        "entry": {
            "title": entry.title,
            "version": entry.version,
            "domain": entry.domain,
            "data": async_redact_data(entry.data, TO_REDACT),
            "options": async_redact_data(entry.options, TO_REDACT),
        },
        "advertisement": _advertisement(hass, entry),
        "reading": asdict(entry.runtime_data.coordinator.data),
    }


def _advertisement(hass: HomeAssistant, entry: TuyaBleConfigEntry) -> JsonObject | None:
    """
    Return how the last advertisement of the sensor was heard.

    Its payload is left out, since it carries the uuid.
    """
    service_info = async_last_service_info(
        hass, entry.data[CONF_ADDRESS], connectable=True
    )
    if service_info is None:
        return None
    return {
        "name": service_info.name,
        "rssi": service_info.rssi,
        "source": service_info.source,
        "connectable": service_info.connectable,
    }
