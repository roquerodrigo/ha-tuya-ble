# CLAUDE.md

Guidance for Claude Code (claude.ai/code) agents working in this repository.

## Always read `CODE_STYLE.md` first

Before creating, renaming or restructuring any file/class/function, **read [`CODE_STYLE.md`](./CODE_STYLE.md)**. It is the single source of truth for conventions: language, file organisation, naming, typing, properties vs `__init__`, imports, docstrings, comments, coordinator pattern, diagnostics layout, translations, lint workflow.

For user-facing topics (supported devices, installation, configuration, entities), see [`README.md`](./README.md); for the development setup and commands, see [`CONTRIBUTING.md`](./CONTRIBUTING.md).

This file deliberately avoids restating those rules. It only adds:

1. The verification workflow agents must run after every change.
2. The architectural reasoning that is not obvious from `CODE_STYLE.md` alone.
3. The device and protocol notes the design rests on.

## Current state

`custom_components/tuya_ble/` reads a Tuya BLE device over Bluetooth. The
protocol lives in the companion SDK `tuya-ble-sdk`, which this integration pins
exactly from `manifest.json`. The architecture section below records what
exists and why.

## Verification workflow

**After every code change, always run lint then tests, in that order, before declaring the task done. Either run `scripts/lint` (a thin wrapper that only chains the four commands) or run them directly:**

```bash
uv run ruff format --check .
uv run ruff check .
uv run mypy custom_components/tuya_ble
uv run pytest
```

- Lint runs `ruff format`, `ruff check` and `mypy` — all configured in `pyproject.toml`. Fix any failure and re-run before moving on.
- `pytest` enforces a **90 % coverage gate** (`--cov-fail-under` in `pyproject.toml`).

Both gates mirror CI (`.github/workflows/ci.yml`). Skip this only when the change literally cannot affect lint or tests (e.g., README-only edits).

## Bumping the Home Assistant version

The Home Assistant version is pinned in two places and **must be updated together**, otherwise CI, HACS and the test harness drift apart:

1. `pyproject.toml` `[dependency-groups] dev` — `homeassistant==<X.Y.Z>` (runtime/CI lint + mypy) **and** `pytest-homeassistant-custom-component==<matching release>` (the test harness ships its own pinned `homeassistant`; the two pins must come from the same HA release, otherwise lint and tests resolve different cores).
2. `hacs.json` — `"homeassistant": "<X.Y.Z>"` (minimum HA core enforced by HACS).

Verify the pairing on PyPI before committing: the `requires_dist` of `pytest-homeassistant-custom-component` must list the same `homeassistant==<X.Y.Z>` you pinned in `pyproject.toml`.

`pytest`, `pytest-asyncio` and `pytest-cov` are not pinned directly: the harness pins them, so they move with it. Dependabot ignores both `homeassistant` and the harness.

The Bluetooth and USB stack in the `dev` group (the packages listed after the harness in the `ignore` block of `.github/dependabot.yml`) is pinned by Home Assistant's own `bluetooth` and `usb` components, so Dependabot ignores it too and it moves with the Home Assistant bump: in the same change, set each of those pins to the version the new Home Assistant release pins.

## Architecture

One config entry is one physical device, driven by Bluetooth advertisements:

```
config_flow.py   → reads the advertisement, then reads device_id + local_key
                   from the Tuya account (account.py) or asks for them
__init__.py      → builds the coordinator and forwards the sensor platform
coordinator.py   → polls when a reading is due; returns the datapoints
sensor/          → one class per entity, picked from a per-product table
```

### Why the coordinator is not a `DataUpdateCoordinator`

The supported devices are battery powered and only listen for a moment after
they advertise, so `coordinator.py` uses `ActiveBluetoothDataUpdateCoordinator`:
Home Assistant calls `needs_poll_method` on every advertisement, and
`scan_interval` (options flow, default 900 s) becomes the minimum spacing
between two readings rather than a schedule. The coordinator holds no client —
`TuyaBleClient` is built per poll, connects, reads one report and disconnects.

**Advertisements alone are not enough**, and this is the non-obvious part.
Home Assistant returns early from an advertisement whose payload is
byte-identical to the previous one (`habluetooth.manager`), and these sensors
broadcast a constant payload — so the callback fires once, when the entry
loads, and never again. Measured against real hardware, the device was read
only after a reload, whatever `scan_interval` said. `async_poll_if_due`, wired
to a `POLL_CHECK_INTERVAL_SECONDS` timer in `async_setup_entry`, therefore
re-offers the last advertisement to the same `_needs_poll`, which stays the
single decision point. The timer ticks faster than the interval so a reading is
not delayed a whole extra cycle by the tick grid.

A reading that returns no datapoint is normal — the device acknowledges the
request and stays quiet unless it has something to report — so the coordinator
keeps the previous values instead of surfacing an error.

**A reading costs a connection slot**, and that is the second non-obvious
part. An ESPHome Bluetooth proxy shares three of them between every device
behind it, and a read holds one from the first connection attempt until the
disconnect — up to a minute when the device is asleep or out of range. Two
things keep that from starving the proxy:

- `poll_interval_seconds` doubles with every consecutive failed read, up to
  `MAX_POLL_INTERVAL_SECONDS` (1 h), and drops back to `scan_interval` on the
  first successful one. Without it a device that always fails is retried at
  full rate forever.
- `_async_poll_device` re-checks that a read is due before connecting. Home
  Assistant drives the poll through a `Debouncer` that consults
  `needs_poll_method` only when it *schedules* a call, so a read that outlasts
  `POLL_CHECK_INTERVAL_SECONDS` leaves a call queued and the debouncer then
  runs it unconditionally — a second connection the interval never allowed
  for.

The session itself is bounded on the SDK side (`SESSION_TIMEOUT`,
`CONNECT_TIMEOUT`), so the slot always comes back.

A `TuyaBleAuthenticationError` from the SDK means the stored local key was
rejected; the coordinator starts the reauth flow and re-raises.

A wrong key usually does **not** raise that error: the device never says
"wrong key", it just drops the handshake frame the key protects, which the SDK
reports as `TuyaBleHandshakeTimeoutError`. A busy device drops frames too, so
the coordinator only opens reauth after `SILENT_HANDSHAKES_BEFORE_REAUTH` (3)
consecutive silent handshakes; any successful read resets the count.

### Entry typing

The `data/` package holds one TypedDict/dataclass per file. `data/__init__.py`
defines the `type` aliases — `TuyaBleConfigEntry = ConfigEntry[TuyaBleData]`,
`TuyaBleDataPoints = Mapping[int, DataPoint]`, `JsonPrimitive`/`JsonValue`/
`JsonObject` — and re-exports every symbol. `TuyaBleData(coordinator, product,
integration)` lives in `data/runtime.py`. State lives on `entry.runtime_data`,
never on `hass.data`.

`data/config_data.py` is what one entry stores: `address` and `product_id` come
from the advertisement, `uuid` is decrypted from it, and `device_id` /
`local_key` come from the user's Tuya account.

### Config flow surface

- `async_step_bluetooth` — discovery; parses the advertisement, aborts with
  `not_supported` when the uuid cannot be read, and sets the unique id from the
  formatted MAC.
- `async_step_bluetooth_confirm` — a menu between the two ways to hand over the
  credentials: `account` and `manual`.
- `async_step_account` — signs into the Tuya account through `account.py` and
  reads `device_id`, `local_key` and the product from the record whose uuid (or
  MAC) matches the device. The account credentials are used for that one lookup
  and never written to the entry.
- `async_step_manual` — asks for `device_id` and `local_key`, plus the product
  when neither the advertisement nor the account named it.
- `async_step_user` — lists the supported devices seen nearby.
- `async_step_reauth` / `async_step_reauth_confirm` and
  `async_step_reconfigure` — the same menu, adopting the device from the entry
  first; both funnel into `_async_store`, which updates the entry instead of
  creating one.

The credentials are **not** tried against the device while the flow is open: it
is asleep most of the time, so a connection attempt would time out far more
often than it would catch a typo. `_validate` only rejects what cannot possibly
work; a wrong local key surfaces later as a reauth prompt, once the device
has ignored enough handshakes (see the coordinator section above).

### Products

`products.py` is the catalogue of supported devices, keyed by product id.
`sensor/` maps the same key to the entity classes that product exposes, so a
second device is a table entry rather than a new platform.

The product id is **not** reliably readable from the air: a device bound to a
Tuya account broadcasts an obfuscated value in its place (those bytes still
decrypt the uuid — they are the key material — but they name no product).
Discovery therefore only requires the uuid, and the product is asked for
whenever the advertisement did not name it.

### Diagnostics

`diagnostics.py` returns `TuyaBleDiagnosticsPayload`. `device_id`, `local_key`
and `uuid` are redacted via `async_redact_data` (driven by
`TO_REDACT: frozenset[str]`); the dump also carries a summary of the last
advertisement and the last datapoint report.

## Device and protocol notes

The protocol is ported from
[`PlusPlus-ua/ha_tuya_ble`](https://github.com/PlusPlus-ua/ha_tuya_ble) (MIT);
keep the credit in the README.

The SGS01 advertises service `0000a201-0000-1000-8000-00805f9b34fb`. Its
service data carries the product id record, and its manufacturer data
(`0x07D0`) carries the protocol version, the bound flag (bit `0x80`) and the
encrypted device uuid. Decrypting `manufacturer_data[6:]` with AES-128-CBC,
key and IV both `md5(product_id record)`, yields the uuid in ASCII.

| DP | Code | Type | Meaning |
| --- | --- | --- | --- |
| 3 | `humidity` | value | soil moisture, % |
| 5 | `temp_current` | value | temperature, ÷10, °C |
| 9 | `temp_unit_convert` | enum `c`/`f` | display unit on the device |
| 14 | `battery_state` | enum `low`/`middle`/`high` | battery state |
| 15 | `battery_percentage` | value | battery, % |

Watch out for:

- **A bound device obfuscates its product id record.** The bytes are no longer
  printable, though `md5()` of them still decrypts the uuid. Hash the record as
  broadcast; decoding it as text first rejects every bound device.
- **A rejected `PAIR` means a stale local key.** The device was re-paired in
  the Tuya app after the key was read; read it again.
- **Protocol version 3.** The reference implementation branches on the version
  in a few places (`DPS_V4` codes exist for v4 devices). Test against what the
  device answers.
- **One connection at a time.** The Tuya app on a phone holds the device while
  it is open, so a failing connection during development is often that.
- Both repositories are public: no local keys, device ids or MACs in the code,
  the tests or the commit messages.
