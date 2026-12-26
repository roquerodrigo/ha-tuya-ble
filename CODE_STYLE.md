# Code Style Guide

Style conventions for the `ha-tuya-ble` project. Before committing,
run `uv run ruff format --check .`, `uv run ruff check .` and
`uv run mypy` — all must exit cleanly.
`uv run pytest` (with the 90 % coverage gate) follows.

**Always read this file before adding or restructuring code.**

## Language

- Code is written in **English**: file names, class names, function names,
  variable names, dictionary keys, identifier strings, and also comments,
  documentation and commits.
- The conversation language with the user can be Portuguese or anything else;
  what is committed to disk stays English.
- User-facing strings live in `custom_components/tuya_ble/translations/{en,pt-BR}.json`
  only — never hardcoded in Python.

## File organization

- **The root of the integration holds only the modules Home Assistant looks up
  by name** (`__init__.py`, `config_flow.py`, `diagnostics.py`), plus `const.py`.
  Everything else lives in a package named after its concept:

  | Package | Holds |
  |---|---|
  | `api/` | `client.py` and `session.py` (the sensor), `account.py` (the Tuya account), `error_translation.py`, `address_mask.py`, `parsers/` (SDK data to model) and `exceptions/` |
  | `coordinators/` | one coordinator per file |
  | `entities/` | the base entity |
  | `flows/` | the options flow and one form schema builder per file |
  | `models/` | the data types, grouped by subject (`config/`, `diagnostics/`, `discovery/`, `product/`, `reading/`) |
  | `products/` | the catalog of supported products |
  | `sensor/` | one entity per file, `product_sensors.py` with the sensors of each product, and `__init__.py` with `PARALLEL_UPDATES` and `async_setup_entry` |

- **One top-level class per file, with no exceptions**: entities, models,
  TypedDicts, enums and exceptions. A platform is a package even with a single
  entity.
- Group by concept, then by kind. Split a package that starts to mix two
  subjects, and do not repeat its name in the files inside it.
- A package re-exports in `__init__.py` what the outside uses.
- A helper function lives in the file of the class that uses it, or in a file
  named after what it does. `type` aliases live next to the model they
  describe; the JSON ones are in `models/json_types.py`.
- **`__init__.py` of the integration package** wires `async_setup_entry` and
  `async_unload_entry` and nothing else.

## Models

- A model is a **clean value**: `@dataclass(frozen=True, slots=True)` with
  fields, and at most properties that only read them.
- No conversion inside it (`from_api`, `to_dict`), no I/O and no Home Assistant.
  A parser in `api/parsers/` turns what the SDK returns into the model. A value
  the sensor never reported, or reported in a form that cannot be read, is
  `None`, never 0.
- `TypedDict` only for what really is JSON: the entry data, the options, what a
  form collects and the diagnostics.

## Entities: one class per entity

- **One class per entity.** Every entity gets its own dedicated class — never
  share a generic class parameterized by an `EntityDescription` subclass with
  callable fields like `value_fn` or `action_fn`. Encode the entity's behaviour
  directly in its class via `@property` and class-level `_attr_*` constants, and
  name it `TuyaBle<Name><Platform>` (e.g. `TuyaBleSoilMoistureSensor`).
- The reason: each entity is a discrete contract; mixing them through a
  generic class hides the contract behind indirection and discourages per-entity
  refinement (icons, state attributes, custom logic).
- **Everything that describes an entity is declared in its class**, the icon
  included: `_attr_icon` when it is fixed, an `icon` property when it follows
  the state. Only names and state labels live elsewhere, in `translations/`,
  because each language has its own. There is no `icons.json`.

## Naming

- Public classes are prefixed with `TuyaBle`. The SDK uses the same prefix, so an
  error of the integration starts with `TuyaBleApiClient`.
- Concrete platform entities end with the entity type:
  `TuyaBleBatterySensor`, `TuyaBleTemperatureSensor`.
- Exception classes end with `Error`.
- Private attributes / functions are prefixed with `_`.

## Typing

**Strict typing. No generics, no `Any`.** Mypy (`uv run mypy`) enforces this.

Banned: `typing.Any`, `object` as a value type, bare `dict` / `list` / `tuple` /
`set`, `dict[str, Any]`, `Mapping[str, Any]`.

Required:

- Frozen dataclasses for the models and `TypedDict` for persisted JSON (see
  "Models").
- Named `type` aliases for recursive / shared shapes — `JsonPrimitive`,
  `JsonValue`, `JsonObject` in `models/json_types.py`.
- `frozenset[str]` / `tuple[str, ...]` for fixed string collections.
- `cast("TypedDictName", value)` at HA framework boundaries that hand us a
  permissive type (e.g. `entry.data` is `MappingProxyType[str, Any]`).

When narrowing an HA-provided callback signature, mypy reports `[override]`
(Liskov violation). Add `# type: ignore[override]` with a one-line comment
explaining the deliberate narrowing, and only where mypy asks for it.

## Properties and `__init__`

- **A fixed value is an `_attr_*` constant of the class; a value that can change
  is a `@property`.** `translation_key`, `icon`, `device_class`, units and `options` are
  constants. `unique_id`, `device_info`, `available` and the state are
  properties. `sensor/temperature_sensor.py` is the example.
- **Never assign `_attr_*` in `__init__` or in a method.** State the entity owns
  itself is a private field read by a property.
- When the body of `__init__` would only call `super().__init__(...)`, omit
  `__init__` entirely and let Python inherit the parent.

## Imports

- No `from __future__ import annotations`. Python 3.14 evaluates annotations
  only when they are read, so a name imported under `TYPE_CHECKING` needs no
  quotes. Quotes remain in `cast("Name", value)` and in the brackets of a base
  class.
- Relative imports (`from .module import …`, `from ..models import …`) are the
  convention, and `TID252` is ignored for the whole project.
- Move type-only imports into a `TYPE_CHECKING` block (Ruff `TC001`/`TC003`).
- `noqa` comments are reserved for unavoidable framework constraints (e.g.
  `# noqa: ARG001` for HA-framework callback parameters that must exist but go
  unused). Document the reason inline if non-obvious. Never silence to "make
  ruff happy" — fix the underlying code.

## Docstrings

- Every public class, function, method (including `@property`) and `__init__`
  has a docstring. Ruff enforces this via `D102`/`D107`.
- A single sentence is usually enough. Describe the *contract* or the *why*,
  not the obvious implementation.
- Module-level docstring at the top of every `.py` file.
- Avoid restating the type — the signature already does that.

## Comments

- Default to **no comments**. Add one only when the *why* is not obvious from
  the code: a hidden constraint, a workaround, a subtle invariant, or a
  deliberate type-system override.
- Never describe *what* the code does — well-named identifiers handle that.
- **No section dividers** like `# --- API payloads ---` to group related
  declarations. If a file has so many sections that you feel the need for
  visual separators, split it into multiple files instead.

## Logging

- Each module uses the package-level `LOGGER` from `const.py`
  (`LOGGER: Logger = getLogger(__package__)`); never call `logging.getLogger(...)`
  ad-hoc.
- Use **lazy `%`-formatting**, never f-strings — they force string interpolation
  even when the level is filtered:

  ```python
  LOGGER.warning("Refresh failed: %s", exception)   # ✓
  LOGGER.warning(f"Refresh failed: {exception}")    # ✗
  ```

- Levels:
  - `debug` — successful fetch summaries, every-poll diagnostics.
  - `info` — one-shot lifecycle (setup complete, reauth flow started).
  - `warning` — recoverable failures (transient API error, falling back).
  - `error` / `exception` — unrecoverable in current cycle; pair `exception`
    with caught exceptions inside `except` blocks for full tracebacks.
- Never log the local key or the password of the account, nor what `TO_REDACT`
  hides: the address, the uuid and the device id. The entry title ends in the
  address, so a log line names the entry by its id. Users attach both the log and
  the diagnostics to a report.

## Error messages

- Format: `"Failed to <verb> <object>: <cause>"` where `<cause>` is the
  exception or a short reason. Keep them short and grep-able.
- `config_flow._validate` rejects the credentials that cannot work. The others are
  not tried while the flow is open (see `CLAUDE.md`).
- `api/error_translation.py` turns every error of the SDK, and any other the
  Bluetooth stack raises, into one of `api/exceptions/`:
  `TuyaBleApiClientError` (base) → `…CommunicationError` (with
  `…HandshakeTimeoutError` under it), `…AuthenticationError`, `…ResponseError` and
  `…UnexpectedError`, which is a bug and the only one logged with its traceback.
  Everything above only catches this hierarchy. `mask_addresses` removes every
  Bluetooth address from the texts.
- An error raised during the setup carries a `translation_key`, with its text
  under `exceptions.<key>.message`.

## Coordinator and runtime data

- All state flows through `entry.runtime_data: TuyaBleData`
  (`models/runtime_data.py`), which holds only what the entities and the
  diagnostics read. Never store integration state in `hass.data`.
- The coordinator is an
  `ActiveBluetoothDataUpdateCoordinator["TuyaBleReading"]`, not a
  `DataUpdateCoordinator`: `CLAUDE.md` says why. Its base class of Home Assistant
  accepts neither `config_entry` nor `always_update`.
- `data` is never `None`: it starts as an empty `TuyaBleReading`.
- The setup never waits for the sensor, and a failed read never raises:
  - Every failure doubles the interval, up to `MAX_POLL_INTERVAL_SECONDS`, until
    the next successful read. The entities keep the last values.
  - `TuyaBleApiClientAuthenticationError`, or
    `SILENT_HANDSHAKES_BEFORE_REAUTH` ignored handshakes in a row, start the
    `SOURCE_REAUTH` flow.
  - The start and the end of an outage are logged once each, and the failures in
    between only at `debug`.
- A read runs in `entry.async_create_background_task`, so that unloading the entry
  cancels it and waits for the sensor to be released.

## Config / options / diagnostics

- `config_flow.py` carries `bluetooth`, `bluetooth_confirm`, `user`, `account`,
  `manual`, `reauth`, `reauth_confirm` and `reconfigure` steps. Every path ends in
  `_async_store`, which creates the entry or updates it through
  `async_update_reload_and_abort`.
- `flows/options_flow.py` holds the single `TuyaBleOptionsFlow` class, an
  `OptionsFlowWithReload`. New options keys go into the `TuyaBleOptionsData`
  TypedDict in `models/config/options_data.py`.
- `diagnostics.py` returns `TuyaBleDiagnosticsPayload`. Sensitive keys go into
  the `TO_REDACT: frozenset[str]` constant. The entry title is left out, because
  it ends in the address.

## Translations

- Two locales: `en.json` and `pt-BR.json`. `tests/test_translations.py`
  parametrizes over every locale and fails if their nested key sets diverge.
- Options strings live under `options.step.init.data`; flow strings under
  `config.step.<step_id>`; entity names under `entity.<platform>.<key>.name`; errors shown to the user
  under `exceptions.<key>.message`. Every form field has a `data_description`.

## HACS publishing requirements

[Home Assistant Autopilot](https://github.com/marketplace/actions/home-assistant-autopilot)
validates the repository shape on every push: `hassfest`, the catalog checks of
the [Home Assistant Marketplace](https://contributors.home-assistant.io/marketplace/),
`hacs.json` and the versions it declares. Every check must stay green:

- **One integration per repository**, located in `custom_components/<domain>/`.
- `manifest.json` must declare `domain`, `name`, `version`, `documentation`,
  `issue_tracker`, `codeowners`. The `version` key is **mandatory for custom
  integrations** (omit it in core integrations only) and must parse as
  `AwesomeVersion` — CalVer or SemVer.
- `integration_type` is `device`, because an entry is one physical sensor.
- `hacs.json` at the repo root pins the minimum HA core via the
  `homeassistant` key, always the latest release (see `CLAUDE.md`).
- Brand assets live under `custom_components/tuya_ble/brand/` — `icon.png`,
  `logo.png` (+ `@2x` variants) and `icon.svg`. The icon is square and the logo
  landscape. Home Assistant serves this directory directly.
- A `README.md` at the repo root is required; HACS and the Marketplace show it
  on the integration's page.

[Release Autopilot](https://github.com/marketplace/actions/release-autopilot) tags a release each time the
release pull request merges into `main`; HACS surfaces the five most recent
GitHub releases to users, so keep the changelog grep-able.

## README header

Every repository opens `README.md` with the same header: the title, then the
badges and the "open in Home Assistant" button inside the Home Assistant
Marketplace exclusion markers, so the Marketplace page leaves them out:

```markdown
# <Title>

<!-- ha-marketplace:exclude-start -->
[![CI](https://github.com/roquerodrigo/<repo>/actions/workflows/ci.yml/badge.svg)](https://github.com/roquerodrigo/<repo>/actions/workflows/ci.yml)
[![GitHub release](https://img.shields.io/github/v/release/roquerodrigo/<repo>)](https://github.com/roquerodrigo/<repo>/releases/latest)
[![Sponsor](https://img.shields.io/badge/Sponsor-%E2%9D%A4-db61a2?logo=githubsponsors&logoColor=white)](https://github.com/sponsors/roquerodrigo)

[![Open your Home Assistant instance and open a repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=roquerodrigo&repository=<repo>&category=integration)
<!-- ha-marketplace:exclude-end -->
```

- `owner=` is always `roquerodrigo`; `repository=` is the repository name.
- `category=integration` for an integration; `category=plugin` for a Lovelace
  card repository.
- The `hacs_repository` redirect opens HACS before Home Assistant 2026.11 and
  the Marketplace from 2026.11 on.
- No `---` separator after the header.
- Installation, Contributing and License also sit inside exclusion markers.
  Headings get no ids in the Marketplace, so visible text never relies on an
  in-page `#anchor` link.

**A private repository gets no "open in Home Assistant" button.**
`my.home-assistant.io` resolves the target through the public GitHub API, so
on a private repository the button lands on something HACS cannot install. It
is the same reason the catalog checks skip those repositories. Add the button
when, and only when, the repository is made public.

## Quality scale

- `quality_scale.yaml` is **optional** and this repository does not ship one. It
  is required only when `manifest.json` declares a `quality_scale` tier — and
  then every claim in it must be honest (`done` only when the rule is actually
  implemented; use `todo`/`exempt` otherwise).
- The goal is to apply the [Bronze/Silver/Gold rules](https://developers.home-assistant.io/docs/core/integration-quality-scale/)
  that are pertinent to the integration; Platinum is an aspiration, not a
  review gate.

## Pre-commit hooks

`pre-commit` is a dev dependency (`pyproject.toml`) and `.pre-commit-config.yaml`
runs ruff format, ruff check and mypy as **local hooks through `uv run`**, so
every commit uses the exact tool versions pinned in `pyproject.toml`/`uv.lock` —
the same ones CI resolves. Never switch these to mirrored hooks
(`ruff-pre-commit`, `mirrors-mypy`): a mirrored hook carries its own version
pin that silently drifts from the project's. Install once per clone:

```bash
pre-commit install
```

The hook runs the same lint gates as CI on every commit. Skip it only on
emergency `git commit --no-verify` and immediately re-run `scripts/lint` (or
the equivalent direct commands).

## Conventional commits

All commits follow [Conventional Commits](https://www.conventionalcommits.org/),
which Release Autopilot parses to bump the version and write the release notes
and `CHANGELOG.md`:

| Type | Meaning | Bump |
|---|---|---|
| `feat` | New feature | minor |
| `fix` | Bug fix | patch |
| `perf` | Performance improvement | patch |
| `deps` | Dependency bump | patch |
| `docs` | Documentation only | none |
| `refactor` | Refactor without behavior change | none |
| `test` | Test-only change | none |
| `ci` | CI / tooling change | none |
| `chore` | Anything else (rarely) | none |

- Subject line: imperative mood, lowercase, no trailing period.
- Use scopes when useful: `fix(sensor): map non-enum interface values to None`.
- A `BREAKING CHANGE:` footer (or `!` after type) bumps the major version.

## Linting and verification

- Ruff configuration lives in `pyproject.toml` (`[tool.ruff]`) with `select = ["ALL"]`.
- Mypy configuration lives in `pyproject.toml` (`[tool.mypy]`). Run both with
  `uv run ruff check .` and `uv run mypy`.
- After every change run `uv run ruff format --check .`, `uv run ruff check .`,
  `uv run mypy` and `uv run pytest`.
  Both gates mirror CI. `scripts/lint` is a thin wrapper that only chains
  these four commands — running it or running the commands directly is
  equivalent; the wrapper exists so CI, docs and local habits share one
  source of truth.
- Tests live in `tests/`, mirroring the production layout. The 90 % coverage
  gate (`pyproject.toml`, `[tool.pytest.ini_options]`) prevents untested code
  from sneaking in. When a test
  exercises a state that is impossible under the new types, update or remove
  it — never weaken the type to satisfy the test.
