"""Map the errors of the SDK onto those of the clients."""

from contextlib import contextmanager
from traceback import format_exception
from typing import TYPE_CHECKING

from bleak.exc import BleakError
from tuya_ble_sdk import (
    TuyaBleAuthenticationError,
    TuyaBleCloudError,
    TuyaBleConnectionError,
    TuyaBleError,
    TuyaBleHandshakeTimeoutError,
)

from .address_mask import mask_addresses
from .exceptions import (
    TuyaBleApiClientAuthenticationError,
    TuyaBleApiClientCommunicationError,
    TuyaBleApiClientError,
    TuyaBleApiClientHandshakeTimeoutError,
    TuyaBleApiClientResponseError,
    TuyaBleApiClientUnexpectedError,
)

if TYPE_CHECKING:
    from collections.abc import Iterator


@contextmanager
def translated_errors() -> Iterator[None]:
    """
    Raise the errors of the SDK as errors of the client.

    The Bluetooth stack may also raise errors the SDK lets through. The text of all of
    them ends up in the log, so it holds no address.
    """
    try:
        yield
    except TuyaBleAuthenticationError as exception:
        msg = _describe(exception)
        raise TuyaBleApiClientAuthenticationError(msg) from exception
    except TuyaBleHandshakeTimeoutError as exception:
        msg = _describe(exception)
        raise TuyaBleApiClientHandshakeTimeoutError(msg) from exception
    except (TuyaBleConnectionError, BleakError, OSError, EOFError) as exception:
        msg = _describe(exception)
        raise TuyaBleApiClientCommunicationError(msg) from exception
    except TuyaBleCloudError as exception:
        msg = _describe(exception)
        raise TuyaBleApiClientResponseError(msg) from exception
    except TuyaBleError as exception:
        raise TuyaBleApiClientError(_describe(exception)) from exception
    except Exception as exception:
        details = mask_addresses("".join(format_exception(exception)))
        raise TuyaBleApiClientUnexpectedError(
            _describe(exception), details
        ) from exception


def _describe(exception: Exception) -> str:
    """Return the text of an error, or its name when it has none."""
    return mask_addresses(str(exception)) or type(exception).__name__
