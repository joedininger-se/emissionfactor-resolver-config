"""
uom_lookup.py
=============
Shared utility for resolving a UOM label to its canonical Uom_Code
as defined in reference_documentation/UOMs 1.csv.

Usage
-----
    from shared.uom_lookup import get_uom_code

    code = get_uom_code("tonnes")        # -> "t"
    code = get_uom_code("mmBtu")         # -> "MMBtu"
    code = get_uom_code("unknown_uom")   # -> "" (empty string, with warning)
"""

from __future__ import annotations

import csv
import warnings
from pathlib import Path

# ---------------------------------------------------------------------------
# Path to the reference file
# ---------------------------------------------------------------------------
_REPO_ROOT = Path(__file__).parent.parent.parent.parent  # c:/ef_set_mapping
_UOM_CSV = _REPO_ROOT / "reference_documentation" / "UOMs 1.csv"

# ---------------------------------------------------------------------------
# Manual alias table
# Maps the UOM labels used in our output CSVs -> Uom_Code in UOMs 1.csv.
# Entries here take priority over the auto-lookup from the CSV.
# ---------------------------------------------------------------------------
_ALIASES: dict[str, str] = {
    # DEFRA labels
    "tonnes":           "t",
    "litres":           "L",
    "kWh (Net CV)":     "kWh",
    "kWh (Gross CV)":   "kWh",
    "cubic metres":     "m^3",
    "GJ":               "GJ",
    "kg":               "kg",
    "kWh":              "kWh",
    "miles":            "mi",
    "Room per night":   "room_night",
    "per FTE Working Hour": "hour",
    "million litres":   "megaliter",
    "tonne.km":         "ton-km",
    "passenger.km":     "km",
    # EPA labels
    "mmBtu":            "MMBtu",
    "short ton":        "st",
    "scf":              "ft^3",   # standard cubic foot -> Cubic Feet
    "gallon":           "gal",
}


def _load_uom_csv() -> dict[str, str]:
    """
    Load UOMs 1.csv and return a dict mapping Uom_Name (lower) -> Uom_Code
    and Uom_Code (lower) -> Uom_Code for direct-code lookups.
    """
    lookup: dict[str, str] = {}
    if not _UOM_CSV.exists():
        warnings.warn(f"UOM reference file not found: {_UOM_CSV}")
        return lookup

    with open(_UOM_CSV, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            name = (row.get("Uom_Name") or "").strip()
            code = (row.get("Uom_Code") or "").strip()
            if name and code:
                lookup[name.lower()] = code
            if code:
                lookup[code.lower()] = code  # allow exact-code lookup too

    return lookup


# Lazy-loaded cache
_csv_lookup: dict[str, str] | None = None


def _get_csv_lookup() -> dict[str, str]:
    global _csv_lookup
    if _csv_lookup is None:
        _csv_lookup = _load_uom_csv()
    return _csv_lookup


def get_uom_code(uom_label: str) -> str:
    """
    Resolve a UOM label string to its Uom_Code.

    Resolution order:
      1. Manual alias table (_ALIASES) — handles label variants used in our CSVs
      2. Case-insensitive lookup against Uom_Name in UOMs 1.csv
      3. Case-insensitive lookup against Uom_Code in UOMs 1.csv (exact code pass-through)
      4. Returns empty string and emits a warning if no match found.
    """
    if not uom_label:
        return ""

    # 1. Alias table (exact match first, then case-insensitive)
    if uom_label in _ALIASES:
        return _ALIASES[uom_label]
    alias_lower = uom_label.lower()
    for alias_key, alias_code in _ALIASES.items():
        if alias_key.lower() == alias_lower:
            return alias_code

    # 2 & 3. CSV lookup
    csv_lkp = _get_csv_lookup()
    if alias_lower in csv_lkp:
        return csv_lkp[alias_lower]

    warnings.warn(f"UOM code not found for label: '{uom_label}'")
    return ""
