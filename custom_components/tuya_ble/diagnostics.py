"""Diagnostics support for tuya_ble."""

from dataclasses import asdict
from typing import TYPE_CHECKING, cast

from homeassistant.components.bluetooth import async_last_service_info
from homeassistant.components.diagnostics import REDACTED, async_redact_data
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_ADDRESS, CONF_DEVICE_ID

from .api import mask_addresses
from .const import CONF_LOCAL_KEY, CONF_UUID

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from tuya_ble_sdk import DataPointValue

    from .models import (
        JsonObject,
        JsonPrimitive,
        TuyaBleConfigData,
        TuyaBleConfigEntry,
        TuyaBleDiagnosticsPayload,
    )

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
    reading: JsonObject | None = None
    data_points: JsonObject | None = None
    if entry.state is ConfigEntryState.LOADED:
        values = asdict(entry.runtime_data.coordinator.data)
        values.pop("data_points")
        reading = values
        data_points = _data_points(entry)
    return {
        "entry": {
            "version": entry.version,
            "domain": entry.domain,
            "data": async_redact_data(entry.data, TO_REDACT),
            "options": async_redact_data(entry.options, TO_REDACT),
        },
        "advertisement": _advertisement(hass, entry),
        "reading": reading,
        "data_points": data_points,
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


def _data_points(entry: TuyaBleConfigEntry) -> JsonObject:
    """
    Return every datapoint as it came, which is what a new product is added from.

    Those no entity reads and those in an unforeseen form are here too.
    """
    config = cast("TuyaBleConfigData", entry.data)
    return {
        str(identifier): {
            "type": data_point.data_type.name.lower(),
            "value": _data_point_value(data_point.value, config),
        }
        for identifier, data_point in sorted(
            entry.runtime_data.coordinator.data.data_points.items()
        )
    }


def _data_point_value(
    value: DataPointValue, config: TuyaBleConfigData
) -> JsonPrimitive:
    """Return a value for JSON, redacted when it holds what identifies the sensor."""
    if isinstance(value, int):
        return value
    content = value.encode() if isinstance(value, str) else value
    address = bytes.fromhex(config["address"].replace(":", ""))
    texts = (
        config["address"],
        address.hex(),
        config["device_id"],
        config["local_key"],
        config["uuid"],
    )
    if (
        address in content
        or address[::-1] in content
        or any(text.lower().encode() in content.lower() for text in texts)
    ):
        return REDACTED
    return mask_addresses(value) if isinstance(value, str) else value.hex()
