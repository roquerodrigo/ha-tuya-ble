import json
import tomllib
from importlib.metadata import version
from pathlib import Path

import pytest
from homeassistant.components import bluetooth, usb

ROOT = Path(__file__).parent.parent


def _development_group() -> list[str]:
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    return pyproject["dependency-groups"]["dev"]


def _core_requirements() -> list[str]:
    """Return what Home Assistant installs for Bluetooth, and the USB it needs."""
    return [
        requirement
        for component in (bluetooth, usb)
        for requirement in json.loads(
            (Path(component.__file__).parent / "manifest.json").read_text(
                encoding="utf-8"
            )
        )["requirements"]
    ]


def test_home_assistant_version_is_the_same_everywhere():
    minimum = json.loads((ROOT / "hacs.json").read_text(encoding="utf-8"))[
        "homeassistant"
    ]
    development = _development_group()
    assert f"homeassistant=={minimum}" in development
    assert f"pytest-homeassistant[bluetooth]=={minimum}" in development


@pytest.mark.parametrize("name", ["bleak", "dbus-fast"])
def test_the_libraries_the_harness_does_not_pin_follow_home_assistant(name):
    [requirement] = [
        item for item in _core_requirements() if item.partition("==")[0] == name
    ]
    assert requirement in _development_group()


@pytest.mark.parametrize("requirement", _core_requirements())
def test_the_suite_runs_on_the_libraries_home_assistant_installs(requirement):
    name, _, pinned = requirement.partition("==")
    assert version(name) == pinned
