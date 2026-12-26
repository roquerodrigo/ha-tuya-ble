"""Diagnostics support for tuya_ble."""

from dataclasses import asdict
from typing import TYPE_CHECKING

from homeassistant.components.bluetooth import async_last_service_info
from homeassistant.components.diagnostics import async_redact_data
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_ADDRESS, CONF_DEVICE_ID

from .const import CONF_LOCAL_KEY, CONF_UUID

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from .models import JsonObject, TuyaBleConfigEntry, TuyaBleDiagnosticsPayload

TO_REDACT: frozenset[str] = frozenset(
    {CONF_ADDRESS, CONF_DEVICE_ID, CONF_LOCAL_KEY, CONF_UUID}
)


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant,
    entry: TuyaBleConfigEntry,
) -> TuyaBleDiagnosticsPayload:
    """
    Return diagnostics without the entry title, which ends in the address.

    They are also asked for when the setup failed, and the runtime data only
    exists on a loaded entry.
    """
    reading = None
    if entry.state is ConfigEntryState.LOADED:
        reading = asdict(entry.runtime_data.coordinator.data)
    return {
        "entry": {
            "version": entry.version,
            "domain": entry.domain,
            "data": async_redact_data(entry.data, TO_REDACT),
            "options": async_redact_data(entry.options, TO_REDACT),
        },
        "advertisement": _advertisement(hass, entry),
        "reading": reading,
    }


def _advertisement(hass: HomeAssistant, entry: TuyaBleConfigEntry) -> JsonObject | None:
    """
    Return how well the sensor was last heard.

    Its payload carries the uuid, its name may be the address, and the source is the
    address of the adapter or proxy.
    """
    service_info = async_last_service_info(
        hass, entry.data[CONF_ADDRESS], connectable=True
    )
    if service_info is None:
        return None
    return {"rssi": service_info.rssi, "connectable": service_info.connectable}
