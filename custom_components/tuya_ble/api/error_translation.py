"""Map the errors of the SDK onto those of the clients."""

from contextlib import contextmanager
from typing import TYPE_CHECKING

from tuya_ble_sdk import (
    TuyaBleAuthenticationError,
    TuyaBleCloudError,
    TuyaBleConnectionError,
    TuyaBleError,
    TuyaBleHandshakeTimeoutError,
)

from .exceptions import (
    TuyaBleApiClientAuthenticationError,
    TuyaBleApiClientCommunicationError,
    TuyaBleApiClientError,
    TuyaBleApiClientHandshakeTimeoutError,
    TuyaBleApiClientResponseError,
)

if TYPE_CHECKING:
    from collections.abc import Iterator


@contextmanager
def translated_errors() -> Iterator[None]:
    """Raise the errors of the SDK as errors of the client."""
    try:
        yield
    except TuyaBleAuthenticationError as exception:
        raise TuyaBleApiClientAuthenticationError(str(exception)) from exception
    except TuyaBleHandshakeTimeoutError as exception:
        raise TuyaBleApiClientHandshakeTimeoutError(str(exception)) from exception
    except TuyaBleConnectionError as exception:
        raise TuyaBleApiClientCommunicationError(str(exception)) from exception
    except TuyaBleCloudError as exception:
        raise TuyaBleApiClientResponseError(str(exception)) from exception
    except TuyaBleError as exception:
        raise TuyaBleApiClientError(str(exception)) from exception
