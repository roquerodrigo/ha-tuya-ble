"""Error of a handshake the sensor ignored."""

from .api_client_communication_error import TuyaBleApiClientCommunicationError


class TuyaBleApiClientHandshakeTimeoutError(TuyaBleApiClientCommunicationError):
    """
    The connection opened and the sensor ignored the first frame of the handshake.

    The local key protects that frame, so a wrong key looks like this. A sensor that is
    busy also drops frames, so a single one proves nothing.
    """
