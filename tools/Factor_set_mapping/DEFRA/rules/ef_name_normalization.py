"""
Helpers for targeted DEFRA emission factor name normalization.

These fixes are intentionally surgical. They only add qualifiers for the
categories that are known to fail against the platform EF library.
"""

from __future__ import annotations

import pandas as pd


TRANSPORT_QUALIFIER_LEVEL1 = {
    "Passenger vehicles",
    "Managed assets- vehicles",
    "Freighting goods",
    "Delivery vehicles",
    "Business travel- land",
    "WTT- business travel- land",
    "WTT- delivery vehs & freight",
    "WTT- pass vehs & travel- land",
    "UK electricity for EVs",
    "UK electricity T&D for EVs",
    "SECR kWh UK electricity for EVs",
    "SECR kWh pass & delivery vehs",
}

TRANSPORT_QUALIFIER_VALUES = {
    "Diesel",
    "Petrol",
    "CNG",
    "LPG",
    "Hybrid",
    "Unknown",
    "Battery Electric Vehicle",
    "Plug-in Hybrid Electric Vehicle",
    "0% Laden",
    "50% Laden",
    "100% Laden",
    "Average laden",
    "Average ladened",
}

WASTE_ROUTE_SUFFIXES = {
    "Landfill",
    "Open-loop",
    "Closed-loop",
    "Re-use",
    "Composting",
    "Anaerobic digestion",
    "Incineration with Energy Recovery",
}


def _clean(value: object) -> str:
    return str(value or "").strip()


def _append_suffix(base_name: str, suffix: str) -> str:
    if not suffix:
        return base_name
    if base_name.endswith(f" - {suffix}") or base_name == suffix:
        return base_name
    return f"{base_name} - {suffix}"


def _air_travel_rf_suffix(row: pd.Series) -> str:
    column_text = _clean(row.get("Column Text"))
    if column_text in {"With RF", "Without RF"}:
        return column_text
    return ""


def _material_use_suffix(row: pd.Series) -> str:
    return _clean(row.get("Column Text"))


def _refrigerant_suffix(row: pd.Series) -> str:
    return _clean(row.get("Column Text"))


def _waste_suffix(row: pd.Series) -> str:
    column_text = _clean(row.get("Column Text"))
    if column_text in WASTE_ROUTE_SUFFIXES:
        return column_text

    disposal_route = _clean(row.get("Disposal Route"))
    fallback_map = {
        "Reuse": "Re-use",
        "Open-loop recycling": "Open-loop",
        "Closed-loop recycling": "Closed-loop",
        "Incineration": "Incineration with Energy Recovery",
        "Anaerobic Digestion": "Anaerobic digestion",
    }
    return fallback_map.get(disposal_route, disposal_route)


def _transport_suffix(row: pd.Series) -> str:
    for candidate in (_clean(row.get("Column Text")), _clean(row.get("Level 4"))):
        if candidate in TRANSPORT_QUALIFIER_VALUES:
            return "Average laden" if candidate == "Average ladened" else candidate
    return ""


def normalize_emission_factor_name(row: pd.Series, base_name: str) -> str:
    """
    Normalize only the DEFRA categories known to fail EF lookup.

    The input `base_name` is usually the existing Platform/Emission Factor Name.
    """
    name = _clean(base_name)
    if not name:
        return ""

    level1 = _clean(row.get("Level 1"))

    if level1 == "Waste disposal":
        return _append_suffix(name, _waste_suffix(row))

    if level1 == "Material use":
        return _append_suffix(name, _material_use_suffix(row))

    if level1 == "Refrigerant & other":
        return _append_suffix(name, _refrigerant_suffix(row))

    if level1 in {"Business travel- air", "WTT- business travel- air"} or (
        level1 in {"Freighting goods", "WTT- delivery vehs & freight"}
        and "flight" in _clean(row.get("Level 2")).lower()
    ):
        return _append_suffix(name, _air_travel_rf_suffix(row))

    if level1 in TRANSPORT_QUALIFIER_LEVEL1:
        if level1 == "UK electricity for EVs" and name.startswith("UK electricity for EVs"):
            name = name.replace("UK electricity for EVs", "SECR kWh UK electricity for EVs", 1)
        return _append_suffix(name, _transport_suffix(row))

    return name
