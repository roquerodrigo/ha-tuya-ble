"""What the form of the Tuya account collects."""

from typing import TypedDict


class TuyaBleAccountCredentials(TypedDict):
    """
    What the form of the Tuya account collects.

    They are used for one lookup and never stored: the integration only needs the
    account to learn the credentials of the sensor.
    """

    email: str
    password: str
    country_code: str
    region: str
