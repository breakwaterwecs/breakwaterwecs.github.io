"""Tests for data.csv and the validation script."""
from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import validate_data as vd  # noqa: E402


def read_rows(path: Path = vd.DATA):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))


def test_data_csv_is_valid():
    assert vd.validate() == []


def _write_variant(tmp_path: Path, column: str, value: str, row: int = 0) -> Path:
    with vd.DATA.open(encoding="utf-8", newline="") as f:
        rows = list(csv.reader(f, delimiter=";"))
    col = rows[0].index(column)
    rows[row + 1][col] = value
    out = tmp_path / "data.csv"
    with out.open("w", encoding="utf-8", newline="") as f:
        csv.writer(f, delimiter=";").writerows(rows)
    return out


@pytest.mark.parametrize(
    "column, value, expected",
    [
        ("Name", "", "required"),
        ("Year of installation/conception", "19x5", "expected a year"),
        ("Year of decommissioning", "?", "use 'Unknown'"),
        ("Technology", "Owc", "is not one of"),
        ("Phase", "Operational", "not one of"),
        ("Type of breakwater", "Rubble mound", "is not one of"),
        ("Injecting(/ed) electricity in grid", "yes", "not one of"),
        ("Installed capacity (kW)", "500kW", "expected a number"),
        ("Capture width ratio (%)", "120", "percentage 0-100"),
        ("Capture width ratio (%)", "90-60", "percentage 0-100"),
        ("Latitude", "95", "between -90 and 90"),
        ("Longitude", "", "between -180 and 180"),
        ("Relevant papers", "doi.org/10.1/abc", "not a full http(s) URL"),
        ("Figure", "missing.jpg", "does not exist"),
        ("City", " Pico", "leading/trailing spaces"),
        ("Figure credit", "", "required when there is a Figure"),
        ("Figure source", "geograph.org.uk/photo/1", "expected a full http(s) URL"),
    ],
)
def test_validator_catches(tmp_path, column, value, expected):
    errors = vd.validate(_write_variant(tmp_path, column, value))
    assert any(expected in e for e in errors), errors


def test_validator_catches_wrong_field_count(tmp_path):
    text = vd.DATA.read_text(encoding="utf-8").splitlines()
    text[1] += ";extra"
    bad = tmp_path / "data.csv"
    bad.write_text("\n".join(text), encoding="utf-8")
    assert any("fields, expected" in e for e in vd.validate(bad))


def test_validator_catches_duplicate_names(tmp_path):
    first = read_rows()[0]["Name"]
    errors = vd.validate(_write_variant(tmp_path, "Name", first, row=1))
    assert any("duplicate" in e for e in errors), errors


def test_validator_accepts_valid_variants(tmp_path):
    for column, value in [
        ("Capture width ratio (%)", "60-90"),
        ("Capture width ratio (%)", "Unknown"),
        ("Year of decommissioning", "1990s"),
        ("Year of decommissioning", "-"),
        ("Installed capacity (kW)", "Unknown"),
    ]:
        assert vd.validate(_write_variant(tmp_path, column, value)) == [], (column, value)


def _marker_colour_keys() -> set[str]:
    js = (ROOT / "styles" / "WECintegratedBreakwaters_2_style.js").read_text(encoding="utf-8")
    block = js[js.index("WEC_TECH_COLOURS"): js.index("};")]
    return set(re.findall(r"'([^']+)'\s*:", block))


def test_every_technology_has_a_marker_colour():
    keys = _marker_colour_keys()
    assert vd.TECHNOLOGIES <= keys, f"No colour for: {vd.TECHNOLOGIES - keys}"
    for row in read_rows():
        combo = ";".join(vd.split_list(row["Technology"]))
        assert combo in keys, f"{row['Name']}: no marker colour for '{combo}'"


def test_every_image_is_used():
    """Images not referenced anywhere are dead weight in the repository."""
    referenced = {r["Figure"] for r in read_rows() if r["Figure"]}
    sources = "".join(
        p.read_text(encoding="utf-8", errors="ignore")
        for p in list(ROOT.glob("*.html")) + list((ROOT / "resources").glob("*.js")) + list((ROOT / "resources").glob("*.css"))
    )
    unused = [
        p.name for p in (ROOT / "images").iterdir()
        if p.name not in referenced and p.name not in sources
    ]
    assert not unused, f"Unreferenced images: {unused}"
