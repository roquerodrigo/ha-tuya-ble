"""Payload of the diagnostics dump."""

from typing import TYPE_CHECKING, TypedDict

if TYPE_CHECKING:
    from ..json_types import JsonObject
    from .diagnostics_entry import TuyaBleDiagnosticsEntry


class TuyaBleDiagnosticsPayload(TypedDict):
    """Payload of the diagnostics dump."""

    entry: TuyaBleDiagnosticsEntry
    advertisement: JsonObject | None
    reading: JsonObject | None
    data_points: JsonObject | None
