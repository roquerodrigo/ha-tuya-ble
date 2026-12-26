"""Product the integration supports."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class TuyaBleProduct:
    """
    Product the integration supports.

    The translation key names the device in the language of the user.
    """

    product_id: str
    translation_key: str
    model: str
