"""Soil sensor that speaks the Tuya protocol under the real SDK."""

import asyncio

from bleak.exc import BleakError
from tuya_ble_sdk import TuyaBleProtocolError
from tuya_ble_sdk.crypto import login_key, session_key
from tuya_ble_sdk.protocol import (
    SECURITY_FLAG_LOGIN_KEY,
    SECURITY_FLAG_SESSION_KEY,
    Frame,
    PacketReassembler,
    TuyaBleCommandCode,
    build_packets,
    security_flag_of,
)

PROTOCOL_VERSION = 3
SRAND = b"srand!"
DEVICE_INFO = (
    bytes([1, 2, PROTOCOL_VERSION, 0, 0, 1]) + SRAND + bytes([9, 3]) + bytes(range(32))
)

RAW, BOOLEAN, VALUE, STRING, ENUM = range(5)


def number(value: int) -> tuple[int, bytes]:
    return VALUE, value.to_bytes(4, "big", signed=True)


def position(value: int) -> tuple[int, bytes]:
    return ENUM, bytes([value])


FULL_REPORT = {
    3: number(42),
    5: number(260),
    9: position(0),
    14: position(1),
    15: number(77),
}


class SoilSensor:
    """
    What the radio reaches, in place of ``establish_connection`` of the SDK.

    ``report`` is what the sensor sends when asked, by datapoint. It only understands
    who knows ``local_key`` and stays silent for the others, as the real one does.
    """

    def __init__(self, local_key: str) -> None:
        self.local_key = local_key
        self.report = dict(FULL_REPORT)
        self.is_reachable = True
        self.accepts_pairing = True
        self.answers = True
        self.write_error: Exception | None = None
        self.connections = 0
        self.open_links = 0
        self.most_open_links = 0
        self.may_connect = asyncio.Event()
        self.may_connect.set()
        self.connected = asyncio.Event()
        self.may_disconnect = asyncio.Event()
        self.may_disconnect.set()
        self.disconnecting = asyncio.Event()
        self.asked_for_report = asyncio.Event()
        self._notify = None
        self._reassembler = PacketReassembler()
        self._sequence_number = 100

    async def connect(self, *_args, **_kwargs) -> SoilSensor:
        self.connections += 1
        await self.may_connect.wait()
        if not self.is_reachable:
            msg = "device not found"
            raise BleakError(msg)
        self.open_links += 1
        self.most_open_links = max(self.most_open_links, self.open_links)
        self._reassembler = PacketReassembler()
        self.connected.set()
        return self

    async def start_notify(self, _characteristic, callback) -> None:
        self._notify = callback

    async def disconnect(self) -> None:
        self.disconnecting.set()
        await self.may_disconnect.wait()
        self.open_links -= 1

    async def write_gatt_char(self, _characteristic, packet, **_kwargs) -> None:
        if self.write_error is not None:
            raise self.write_error
        payload = self._reassembler.feed(bytes(packet))
        if payload is None or not self.answers:
            return
        try:
            frame = Frame.decode(payload, self._key(security_flag_of(payload)))
        except TuyaBleProtocolError:
            return
        self._answer(frame)

    def _key(self, security_flag: int) -> bytes:
        if security_flag == SECURITY_FLAG_LOGIN_KEY:
            return login_key(self.local_key)
        return session_key(self.local_key, SRAND)

    def _answer(self, frame: Frame) -> None:
        match TuyaBleCommandCode.from_value(frame.code):
            case TuyaBleCommandCode.SENDER_DEVICE_INFO:
                self._send(frame, DEVICE_INFO, SECURITY_FLAG_LOGIN_KEY)
            case TuyaBleCommandCode.SENDER_PAIR:
                self._send(frame, b"\x02" if self.accepts_pairing else b"\x01")
            case TuyaBleCommandCode.SENDER_DEVICE_STATUS:
                self._send(frame, b"\x00")
                self.asked_for_report.set()
                if self.report:
                    self._send_report()

    def _send_report(self) -> None:
        data = b"".join(
            bytes([identifier, data_type, len(value)]) + value
            for identifier, (data_type, value) in self.report.items()
        )
        self._notify_frame(0, TuyaBleCommandCode.RECEIVE_DATA_POINT, data)

    def _send(
        self, request: Frame, data: bytes, security_flag=SECURITY_FLAG_SESSION_KEY
    ) -> None:
        self._notify_frame(request.sequence_number, request.code, data, security_flag)

    def _notify_frame(
        self, response_to, code, data, security_flag=SECURITY_FLAG_SESSION_KEY
    ) -> None:
        self._sequence_number += 1
        payload = Frame(
            sequence_number=self._sequence_number,
            response_to=response_to,
            code=code,
            data=data,
        ).encode(self._key(security_flag), security_flag)
        for packet in build_packets(payload, PROTOCOL_VERSION):
            asyncio.get_running_loop().call_soon(self._notify, None, bytearray(packet))
