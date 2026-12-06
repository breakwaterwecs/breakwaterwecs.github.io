#!/usr/bin/env python3
"""Validate data.csv, the single source of the breakwater-integrated WEC database.

Usage:
    python scripts/validate_data.py                 # structure and value checks
    python scripts/validate_data.py --check-links   # also check that every URL responds

Exit code is 1 if any error is found, so it can gate CI.

Conventions enforced (see README.md, "Data conventions"):
  * Delimiter ';'. Cells holding several values separate them with ';' and are quoted.
  * Unknown values are written 'Unknown'.
  * '-' means "not applicable" (e.g. year of decommissioning of a project still in place).
  * Capture width ratio is a percentage: a number (e.g. 26) or a range (e.g. 60-90).
  * Columns named 'Ref_<column>' hold the source for the value in <column>.
  * Every photo needs a 'Figure credit' (owner and licence, or 'Unknown' until
    found); 'Figure source' is an optional URL of the original.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data.csv"
IMAGES = ROOT / "images"

EXPECTED_COLUMNS = [
    "Year of installation/conception",
    "Year of decommissioning",
    "Name",
    "Technology",
    "PTO",
    "Country",
    "City",
    "Type of breakwater",
    "Phase",
    "Injecting(/ed) electricity in grid",
    "Installed capacity (kW)",
    "Capture width ratio (%)",
    "Comments",
    "Relevant papers",
    "Latitude",
    "Longitude",
    "Figure",
    "Figure credit",
    "Figure source",
]

# Controlled vocabularies. To add a new category, add it here AND give it a
# colour in styles/WECintegratedBreakwaters_2_style.js (Technology only).
TECHNOLOGIES = {
    "OWC",
    "OTD",
    "Single-reservoir OTD",
    "Multi-reservoir OTD",
    "Multiple oscillating bodies",
}
PHASES = {"Conceptual", "Existing", "Decommissioned", "Destroyed"}
BREAKWATER_TYPES = {"None", "Vertical", "Rubble-mound"}
GRID = {"Yes", "No", "Unknown"}

UNKNOWN = "Unknown"
NOT_APPLICABLE = "-"
NUMBER = r"\d+(?:\.\d+)?"


def split_list(value: str) -> list[str]:
    return [v.strip() for v in value.split(";") if v.strip()]


def _year(value: str, allow_na: bool) -> bool:
    if value == UNKNOWN or (allow_na and value == NOT_APPLICABLE):
        return True
    if re.fullmatch(r"\d{3}0s", value):  # decade, e.g. 1990s
        return 1800 <= int(value[:4]) <= 2100
    return bool(re.fullmatch(r"\d{4}", value)) and 1800 <= int(value) <= 2100


def _float(value: str, lo: float, hi: float) -> bool:
    try:
        return lo <= float(value) <= hi
    except ValueError:
        return False


def _cwr(value: str) -> bool:
    if value == UNKNOWN:
        return True
    m = re.fullmatch(rf"({NUMBER})(?:-({NUMBER}))?", value)
    if not m:
        return False
    lo = float(m.group(1))
    hi = float(m.group(2)) if m.group(2) else lo
    return 0 <= lo <= hi <= 100


def validate(path: Path = DATA, images: Path = IMAGES) -> list[str]:
    """Return a list of human-readable error messages (empty if valid)."""
    errors: list[str] = []
    raw = path.read_bytes()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        return [f"File is not UTF-8: {exc}"]
    if text.startswith("﻿"):
        text = text[1:]

    rows = list(csv.reader(text.splitlines(), delimiter=";"))
    if not rows:
        return ["File is empty"]
    header, body = rows[0], rows[1:]

    ref_cols = [h for h in header if h.startswith("Ref_")]
    data_cols = [h for h in header if not h.startswith("Ref_")]
    if data_cols != EXPECTED_COLUMNS:
        missing = [c for c in EXPECTED_COLUMNS if c not in data_cols]
        extra = [c for c in data_cols if c not in EXPECTED_COLUMNS]
        errors.append(
            f"Header mismatch. Missing: {missing or 'none'}; unexpected: {extra or 'none'}; "
            "or the columns are in a different order."
        )
        return errors
    for rc in ref_cols:
        if rc[4:] not in header:
            errors.append(f"Column '{rc}' refers to '{rc[4:]}', which does not exist")

    names: dict[str, int] = {}
    for n, row in enumerate(body, start=2):  # line 1 is the header
        if not any(c.strip() for c in row):
            errors.append(f"Line {n}: empty row")
            continue
        if len(row) != len(header):
            errors.append(
                f"Line {n}: {len(row)} fields, expected {len(header)} "
                "(check for a missing or extra ';')"
            )
            continue
        r = dict(zip(header, row))
        label = f"Line {n} ({r['Name'] or 'no name'})"

        def err(col: str, msg: str) -> None:
            errors.append(f"{label}, '{col}': {msg} (got {r[col]!r})")

        for col, val in r.items():
            if val != val.strip():
                err(col, "leading/trailing spaces")
            if "?" == val.strip():
                err(col, "use 'Unknown' instead of '?'")

        if not r["Name"]:
            err("Name", "required")
        elif r["Name"] in names:
            err("Name", f"duplicate of line {names[r['Name']]}")
        else:
            names[r["Name"]] = n

        for col in ("PTO", "Country", "City"):
            if not r[col]:
                err(col, "required (use 'Unknown')")

        if not _year(r["Year of installation/conception"], allow_na=False):
            err("Year of installation/conception", "expected a year like 2011, a decade like 1990s, or Unknown")
        if not _year(r["Year of decommissioning"], allow_na=True):
            err("Year of decommissioning", "expected a year, a decade like 1990s, Unknown, or '-'")

        checks = [
            ("Technology", TECHNOLOGIES),
            ("Type of breakwater", BREAKWATER_TYPES),
        ]
        for col, allowed in checks:
            items = split_list(r[col])
            if not items:
                err(col, "required")
            for item in items:
                if item not in allowed:
                    err(col, f"'{item}' is not one of {sorted(allowed)}")
        if r["Phase"] not in PHASES:
            err("Phase", f"not one of {sorted(PHASES)}")
        if r["Injecting(/ed) electricity in grid"] not in GRID:
            err("Injecting(/ed) electricity in grid", f"not one of {sorted(GRID)}")

        cap = r["Installed capacity (kW)"]
        if cap != UNKNOWN and not _float(cap, 0, 1e6):
            err("Installed capacity (kW)", "expected a number in kW or Unknown")
        if not _cwr(r["Capture width ratio (%)"]):
            err("Capture width ratio (%)", "expected a percentage 0-100, a range like 60-90, or Unknown")

        if not _float(r["Latitude"], -90, 90):
            err("Latitude", "expected decimal degrees between -90 and 90")
        if not _float(r["Longitude"], -180, 180):
            err("Longitude", "expected decimal degrees between -180 and 180")

        for url in split_list(r["Relevant papers"]):
            if not re.match(r"https?://\S+$", url):
                err("Relevant papers", f"'{url}' is not a full http(s) URL")

        fig = r["Figure"]
        if fig:
            if not (images / fig).is_file():
                err("Figure", f"images/{fig} does not exist (file names are case-sensitive)")
        if fig and not r["Figure credit"]:
            err("Figure credit", "required when there is a Figure (owner and licence, or Unknown)")
        if not fig and (r["Figure credit"] or r["Figure source"]):
            err("Figure credit", "credit/source given but no Figure")
        if r["Figure source"] and not re.match(r"https?://\S+$", r["Figure source"]):
            err("Figure source", "expected a full http(s) URL")
        for rc in ref_cols:
            if r[rc] and not r[rc[4:]]:
                err(rc, f"has a reference but '{rc[4:]}' is empty")

    return errors


def all_urls(path: Path = DATA) -> list[tuple[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f, delimiter=";"))
    out = []
    for r in rows:
        for url in split_list(r.get("Relevant papers", "")):
            out.append((r["Name"], url))
        if r.get("Figure source"):
            out.append((r["Name"] + " (photo)", r["Figure source"]))
    return out


DOI_URL = re.compile(r"https?://(?:dx\.)?doi\.org/(10\.\S+)$", re.I)


def _doi_registered(doi: str, timeout: float) -> bool | str:
    """Ask the DOI registry (not the publisher) whether a DOI exists.

    Publishers often answer 403 to scripts, so following the DOI link is not a
    reliable test; the handle API at doi.org is.
    """
    url = "https://doi.org/api/handles/" + urllib.parse.quote(doi, safe="/")
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            return json.load(resp).get("responseCode") == 1
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return False
        return f"HTTP {exc.code}"
    except Exception as exc:  # noqa: BLE001
        return f"{type(exc).__name__}: {exc}"


def check_links(path: Path = DATA, timeout: float = 20) -> list[str]:
    """Return problems with the URLs in 'Relevant papers'.

    DOI links are checked against the DOI registry. Other links are requested
    directly; a few sites refuse scripts even when the page works in a browser,
    so check reported links by hand before changing the data.
    """
    warnings = []
    headers = {"User-Agent": "Mozilla/5.0 (link checker for breakwaterwecs.github.io)"}
    for name, url in all_urls(path):
        m = DOI_URL.match(url)
        if m:
            ok = _doi_registered(m.group(1), timeout)
            if ok is not True:
                warnings.append(f"{name}: {url} -> " + ("DOI not found" if ok is False else str(ok)))
            continue
        req = urllib.request.Request(url, headers=headers, method="GET")
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                status = resp.status
        except urllib.error.HTTPError as exc:
            status = exc.code
        except Exception as exc:  # noqa: BLE001 - report any network failure
            warnings.append(f"{name}: {url} -> {type(exc).__name__}: {exc}")
            continue
        if status >= 400:
            warnings.append(f"{name}: {url} -> HTTP {status}")
    return warnings


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("csv", nargs="?", type=Path, default=DATA)
    parser.add_argument("--check-links", action="store_true", help="check every URL in 'Relevant papers'")
    parser.add_argument("--fail-on-links", action="store_true", help="with --check-links, exit 2 if a link has a problem")
    args = parser.parse_args()

    errors = validate(args.csv)
    for e in errors:
        print(f"ERROR  {e}")
    link_problems = check_links(args.csv) if args.check_links else []
    for w in link_problems:
        print(f"LINK   {w}")
    if errors:
        print(f"\n{len(errors)} error(s) in {args.csv}")
        return 1
    print(f"OK: {args.csv} is valid")
    if link_problems:
        print(f"{len(link_problems)} link(s) to check by hand")
        if args.fail_on_links:
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
