"""Error of a request the Tuya account refused."""

from .api_client_error import TuyaBleApiClientError


class TuyaBleApiClientResponseError(TuyaBleApiClientError):
    """The Tuya account answered, and the answer was a refusal."""
