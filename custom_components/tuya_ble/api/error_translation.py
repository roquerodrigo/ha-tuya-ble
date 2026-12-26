"""Map the errors of the SDK onto those of the clients."""

from contextlib import contextmanager
from typing import TYPE_CHECKING

from tuya_ble_sdk import (
    TuyaBleAuthenticationError,
    TuyaBleCloudError,
    TuyaBleConnectionError,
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
def translated_errors(address: str | None = None) -> Iterator[None]:
    """
    Raise the errors of the SDK as errors of the client.

    The Bluetooth stack may also raise errors the SDK does not know, which count as a
    failure like the others. The address of the sensor is left out of the text, which
    ends up in the log.
    """
    try:
        yield
    except TuyaBleAuthenticationError as exception:
        msg = _describe(exception, address)
        raise TuyaBleApiClientAuthenticationError(msg) from exception
    except TuyaBleHandshakeTimeoutError as exception:
        msg = _describe(exception, address)
        raise TuyaBleApiClientHandshakeTimeoutError(msg) from exception
    except TuyaBleConnectionError as exception:
        msg = _describe(exception, address)
        raise TuyaBleApiClientCommunicationError(msg) from exception
    except TuyaBleCloudError as exception:
        msg = _describe(exception, address)
        raise TuyaBleApiClientResponseError(msg) from exception
    except Exception as exception:
        msg = _describe(exception, address)
        raise TuyaBleApiClientError(msg) from exception


def _describe(exception: Exception, address: str | None) -> str:
    """Return the text of an error, or its name when it has none."""
    text = str(exception) or type(exception).__name__
    return text.replace(address, "the sensor") if address else text
