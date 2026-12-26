"""Error of a sensor or an account that cannot be reached."""

from .api_client_error import TuyaBleApiClientError


class TuyaBleApiClientCommunicationError(TuyaBleApiClientError):
    """The connection could not be opened, or nobody answered on it."""
