"""Error of rejected credentials."""

from .api_client_error import TuyaBleApiClientError


class TuyaBleApiClientAuthenticationError(TuyaBleApiClientError):
    """The sensor rejected the local key, or the account the password."""
