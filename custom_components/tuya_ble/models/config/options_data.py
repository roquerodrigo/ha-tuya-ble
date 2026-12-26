"""Options persisted on the config entry."""

from typing import TypedDict


class TuyaBleOptionsData(TypedDict, total=False):
    """Options persisted on the config entry."""

    scan_interval: int
