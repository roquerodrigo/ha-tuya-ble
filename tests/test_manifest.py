import json
import tomllib
from pathlib import Path

ROOT = Path(__file__).parent.parent
MANIFEST = json.loads(
    (ROOT / "custom_components" / "tuya_ble" / "manifest.json").read_text(
        encoding="utf-8"
    )
)


def test_the_suite_runs_on_the_sdk_home_assistant_installs():
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    [requirement] = MANIFEST["requirements"]
    assert requirement.startswith("tuya-ble-sdk==")
    assert requirement in pyproject["dependency-groups"]["dev"]
