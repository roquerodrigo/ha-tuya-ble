import pytest

from custom_components.tuya_ble.api import mask_addresses


@pytest.mark.parametrize(
    ("text", "masked"),
    [
        ("02:00:00:AB:CD:EF - TY -> 02:00:00:00:00:01", "<address> - TY -> <address>"),
        ("TY -> 02:00:00:00:00", "TY -> <address>"),
        (
            "/org/bluez/hci0/dev_02_00_00_AB_CD_EF/service",
            "/org/bluez/hci0/dev_<address>/service",
        ),
        ("02-00-00-ab-cd-ef", "<address>"),
        ("proxy-020000abcdef", "proxy-<address>"),
        ("0200.00ab.cdef", "<address>"),
    ],
)
def test_an_address_in_any_notation_is_masked(text, masked):
    assert mask_addresses(text) == masked


@pytest.mark.parametrize(
    "text",
    [
        "Characteristic 00002b10-0000-1000-8000-00805f9b34fb was not found",
        "at 12:34:56 after 1700000000 ms",
        "code 0x0000000085",
    ],
)
def test_the_rest_of_the_text_stays(text):
    assert mask_addresses(text) == text
