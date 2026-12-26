"""Error nobody foresaw."""

from .api_client_error import TuyaBleApiClientError


class TuyaBleApiClientUnexpectedError(TuyaBleApiClientError):
    """Something other than the SDK or the Bluetooth stack failed, which is a bug."""

    def __init__(self, message: str, details: str) -> None:
        """Keep the traceback as text, since the addresses in it are masked."""
        super().__init__(message)
        self.details = details
