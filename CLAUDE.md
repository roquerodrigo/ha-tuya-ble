# CLAUDE.md

Guidance for Claude Code (claude.ai/code) agents working in this repository.

## Always read `CODE_STYLE.md` first

Before creating, renaming or restructuring any file/class/function, **read [`CODE_STYLE.md`](./CODE_STYLE.md)**. It is the single source of truth for conventions: language, file organisation, naming, typing, properties vs `__init__`, imports, docstrings, comments, coordinator pattern, diagnostics layout, translations, lint workflow.

For user-facing topics (supported devices, installation, configuration, entities), see [`README.md`](./README.md); for the development setup and commands, see [`CONTRIBUTING.md`](./CONTRIBUTING.md).

This file deliberately avoids restating those rules. It only adds:

1. The verification workflow agents must run after every change.
2. The architectural reasoning that is not obvious from `CODE_STYLE.md` alone.
3. The device and protocol notes the design rests on.

## Verification workflow

**After every code change, always run lint then tests, in that order, before declaring the task done. Either run `scripts/lint` (a thin wrapper that only chains the four commands) or run them directly:**

```bash
uv run ruff format --check .
uv run ruff check .
uv run mypy
uv run pytest
```

- Lint runs `ruff format`, `ruff check` and `mypy` — all configured in `pyproject.toml`. Fix any failure and re-run before moving on.
- `pytest` enforces a **90 % coverage gate** (`--cov-fail-under` in `pyproject.toml`).

Both gates mirror CI (`.github/workflows/ci.yml`). Skip this only when the change literally cannot affect lint or tests (e.g., README-only edits).

## Home Assistant version

The repository always runs on the **latest stable** Home Assistant. Check PyPI and bump before any other change. The version is written in three places that must be equal, and `tests/test_versions.py` fails when they are not:

1. `pyproject.toml` `[dependency-groups] dev`: `homeassistant==<X.Y.Z>`.
2. The same group: `pytest-homeassistant[bluetooth]==<X.Y.Z>`. Home Assistant publishes the harness with its own version number. The `bluetooth` extra pins `habluetooth`, which the harness patches: without it, a new lock resolves an incompatible release and every test fails.
3. `hacs.json`: `"homeassistant": "<X.Y.Z>"`, the minimum HACS enforces.

`pytest` and `pytest-asyncio` are not pinned directly, because the harness pins them; `pytest-cov` is, because it does not.

`bleak` and `dbus-fast` are pinned to the versions the `bluetooth` integration of that Home Assistant requires, since the harness leaves them out. The same test checks every library of that integration, and Dependabot ignores these two: set them by hand in the bump.

## The `tuya-ble-sdk` library

The protocol and the Tuya account live in the companion SDK [`tuya-ble-sdk`](https://github.com/roquerodrigo/tuya-ble-sdk), pinned with `==` in `manifest.json` and in the `dev` group (`tests/test_manifest.py` keeps the two equal). Dependabot only edits the second one; on its pull requests `.github/workflows/manifest-requirements.yml` carries the pin over to the manifest. A defect of the protocol is fixed there.

- `async_read_data_points` runs one whole session: connect, handshake, one report, disconnect. It is bounded by a deadline of its own (60 s) and disconnects in a `finally`, for at most 5 s. A cancellation that lands during that disconnection interrupts it and leaves the link open, so `TuyaBleApiClient` runs the session in a task of its own: when the read is cancelled, that task has `CANCELLATION_GRACE_SECONDS` (2 s) to finish, and only then is cancelled and waited for.
- An empty report is an answer: the sensor acknowledges the request and stays quiet when it has nothing to say.
- `CloudDevice` and `TuyaBleCredentials` print the local key in their `repr`. Never log them.

## Architecture

One config entry is one physical sensor, which runs on a battery, sleeps most of the time and accepts one connection at a time. Everything below follows from that.

### When the sensor is read

`TuyaBleReadingCoordinator` extends `ActiveBluetoothDataUpdateCoordinator`: Home Assistant calls `_needs_poll` on an advertisement, and `scan_interval` (options, 900 s by default) is the shortest time between two reads, not a schedule.

- **Advertisements alone are not enough.** Home Assistant drops one whose payload equals the previous one, and these sensors always broadcast the same, so the callback runs once. A timer (`POLL_CHECK_INTERVAL_SECONDS`) hands the last advertisement to the coordinator again. It also brings the entities back when the sensor returns through a weaker proxy, which Home Assistant does not announce.
- **A read costs a connection.** A Bluetooth proxy has about three, shared by every device behind it, and a failed read holds one for up to a minute. So `poll_interval_seconds` doubles with every consecutive failure, up to an hour, and returns to `scan_interval` on the first success.
- **A queued read checks the interval again.** Home Assistant runs the read through a `Debouncer` that asks `_needs_poll` only when it schedules a call. A check that happens during a read leaves a call queued, which then runs without asking.
- **The entry owns the read.** Unloading it cancels the read, waits for the disconnection to end and shuts the debouncer down. The wait is bounded to 7 s. A disconnection still under way when the 2 s of grace end is interrupted, and the link may stay open. Home Assistant itself does not wait for a disconnection that was already under way when it stops. Otherwise a reload opens a second connection, and the read left behind re-arms a timer and may ask for credentials.

### Availability and values

- The entities are available while a proxy that can connect hears the sensor, whatever the result of the reads. A sensor in reach that cannot be read keeps its last values.
- A report only has what the sensor wants to say, so `parse_reading` merges it over the last reading. `None` means never reported, or reported in a form that cannot be read. 0 is a value.
- The reading also keeps every datapoint as it came, for the diagnostics: they are what a new product is added from. A value that holds the address, the uuid, the device id or the local key is redacted there.
- The setup never waits for the sensor. The entities are unavailable until it is heard, and unknown until the first report.

### When the credentials are asked for again

A sensor that rejects the pairing raises `TuyaBleApiClientAuthenticationError`, and reauthentication starts at once. A wrong local key usually does **not** raise it: the sensor ignores the first frame of the handshake, which that key protects (`TuyaBleApiClientHandshakeTimeoutError`). A busy sensor also drops frames, so it takes `SILENT_HANDSHAKES_BEFORE_REAUTH` in a row. Any other outcome in between, a sensor out of reach included, restarts the count.

### Config flow

- `bluetooth` and `user` find the sensor, and only need its uuid. **The product id is not readable once the sensor is bound to a Tuya account**: it broadcasts an obfuscated value, which still decrypts the uuid. The account names the product, or the manual form asks for it.
- `bluetooth_confirm`, `reauth_confirm` and `reconfigure` are the same menu, with two ways to provide the credentials: `account` and `manual`. The account is used for one lookup, in an HTTP session of its own, and never stored.
- The credentials are **not** tried while the flow is open. The sensor is asleep most of the time, so an attempt would time out far more often than it would find a typo.
- The unique id of the entry is the formatted address, and the one of an entity starts with the address as Home Assistant received it, in capitals.
- There is no update listener. `TuyaBleOptionsFlow` extends `OptionsFlowWithReload`, and reauth and reconfigure reload through `async_update_reload_and_abort`, also when the entry failed to load. A listener would reload the entry whenever Home Assistant writes to it, which it does when it discovers a sensor that already has one.

### Adding a product

`products/catalog.py` has the supported products by id, and `sensor/product_sensors.py` the sensors of each one. A product with other datapoints also needs its own parser: the numbers in `api/parsers/reading_parser.py` are those of the SGS01.

### Tests

The suite runs on the real `bluetooth` component and on the real SDK. Only the edges are fake: `tests/bluetooth_proxy.py` is the scanner, `tests/soil_sensor.py` speaks the protocol in place of `establish_connection`, and `tests/clock.py` moves the monotonic clock of the whole Bluetooth stack. Make the sensor fail the way the real one does, such as with another local key, and never replace a class of the integration. `tests/test_compatibility.py` holds what existing installations have stored and may only change together with a migration.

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
