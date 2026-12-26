"""What the manual form collects."""

from typing import NotRequired, TypedDict


class TuyaBleCredentialsInput(TypedDict):
    """What the manual form collects, with the product only when it is not known."""

    device_id: str
    local_key: str
    product_id: NotRequired[str]
