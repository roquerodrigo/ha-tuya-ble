"""Removal of Bluetooth addresses from what reaches the log."""

import re

# Six pairs, or five when the text was cut, with one separator between them all; the
# form of BlueZ paths included. Also twelve digits together, except those that end a
# UUID, and three groups of four.
_ADDRESS = re.compile(
    r"(?<![0-9A-F])(?:"
    r"[0-9A-F]{2}([:_-])[0-9A-F]{2}(?:\1[0-9A-F]{2}){3,4}"
    r"|(?<![0-9A-F]{4}-)[0-9A-F]{12}"
    r"|[0-9A-F]{4}(?:\.[0-9A-F]{4}){2}"
    r")(?![0-9A-F])",
    re.IGNORECASE,
)


def mask_addresses(text: str) -> str:
    """Return a text without the addresses of sensors, adapters and proxies."""
    return _ADDRESS.sub("<address>", text)
