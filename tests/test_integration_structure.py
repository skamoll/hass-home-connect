import json
import py_compile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMP = ROOT / "custom_components" / "hass_home_connect"


def test_manifest_and_translations_parity():
    manifest = json.loads((COMP / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["domain"] == "hass_home_connect"
    assert manifest["config_flow"] is True

    strings = json.loads((COMP / "strings.json").read_text(encoding="utf-8"))
    en = json.loads((COMP / "translations" / "en.json").read_text(encoding="utf-8"))
    es = json.loads((COMP / "translations" / "es.json").read_text(encoding="utf-8"))

    assert strings == en
    assert set(es["entity"]["sensor"]["operation_state"]["state"]) == set(
        en["entity"]["sensor"]["operation_state"]["state"]
    )
    assert set(es["entity"]["sensor"]["power_state"]["state"]) == set(
        en["entity"]["sensor"]["power_state"]["state"]
    )


def test_all_python_files_compile():
    for py_file in COMP.glob("*.py"):
        py_compile.compile(str(py_file), doraise=True)


def test_brand_assets_exist():
    brand = COMP / "brand"
    for name in ("icon.png", "icon@2x.png", "logo.png", "logo@2x.png"):
        assert (brand / name).is_file(), f"Missing {name}"
