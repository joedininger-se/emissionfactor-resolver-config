"""
Rule 10: Car Type or Rail Type or Bus Type
Multi-purpose sub-type field. Meaning depends on Vehicle Type.

Sources checked (in priority order):
  - Level 3: market segment / weight band / size
  - Level 2: rail/bus service type
  - Column Text: fuel/engine type for cars & vans (Diesel, Petrol, BEV, PHEV,
    Hybrid, CNG, LPG) and loading state for HGVs (0% Laden, 50% Laden, etc.)

For cars and vans the result combines size + fuel type where both are present,
e.g. "Lower medium - Battery Electric Vehicle".
For HGVs the result combines weight band + loading state,
e.g. "Rigid (>3.5 - 7.5 tonnes) - 0% Laden".
"""

import pandas as pd


# Canonical fuel/engine type labels keyed by lowercase Column Text value
_FUEL_TYPE_MAP = {
    "diesel": "Diesel",
    "petrol": "Petrol",
    "cng": "CNG",
    "lpg": "LPG",
    "hybrid": "Hybrid",
    "battery electric vehicle": "Battery Electric Vehicle",
    "plug-in hybrid electric vehicle": "Plug-in Hybrid Electric Vehicle",
    "unknown": "Unknown fuel",
}

# Loading state labels keyed by lowercase Column Text value
_LOADING_MAP = {
    "0% laden": "0% Laden",
    "50% laden": "50% Laden",
    "100% laden": "100% Laden",
    "average laden": "Average Laden",
    "average ladened": "Average Laden",
}


def _fuel_type(col_text: str) -> str | None:
    return _FUEL_TYPE_MAP.get(col_text.strip().lower())


def _loading_state(col_text: str) -> str | None:
    return _LOADING_MAP.get(col_text.strip().lower())


def apply_sub_type(row: pd.Series, vehicle_type: str) -> str:
    l2 = str(row.get("Level 2", "") or "").strip()
    l3 = str(row.get("Level 3", "") or "").strip()
    l2_lower = l2.lower()
    l3_lower = l3.lower()
    col_text = str(row.get("Column Text", "") or "").strip()

    if vehicle_type == "Car":
        # Market segment / engine size from Level 3
        segments = [
            ("supermini", "Supermini"),
            ("lower medium", "Lower medium"),
            ("upper medium", "Upper medium"),
            ("executive", "Executive"),
            ("luxury", "Luxury"),
            ("sports", "Sports"),
            ("dual purpose", "Dual purpose 4x4"),
            ("4x4", "Dual purpose 4x4"),
            ("mpv", "MPV"),
            ("mini", "Mini"),
            ("small", "Small"),
            ("medium", "Medium"),
            ("large", "Large"),
            ("average", "Average"),
        ]
        size = "Average"
        for keyword, label in segments:
            if keyword in l3_lower:
                size = label
                break
        fuel = _fuel_type(col_text)
        return f"{size} - {fuel}" if fuel else size

    if vehicle_type == "Rail":
        combined = f"{l2_lower} {l3_lower}"
        # Check international before national (national is a substring of international)
        if "international" in combined or "eurostar" in combined:
            return "International Rail"
        if "national rail" in combined:
            return "National Rail"
        if "light rail" in combined or "tram" in combined:
            return "Light Rail"
        if "underground" in combined or "tube" in combined or "metro" in combined:
            return "London Underground"
        return "Average rail"

    if vehicle_type == "Bus":
        combined = f"{l2_lower} {l3_lower}"
        if "coach" in combined:
            return "Coach"
        if "local" in combined:
            return "Local bus"
        return "Average bus"

    if vehicle_type == "Van / LGV":
        if "small" in l3_lower:
            size = "Small van"
        elif "medium" in l3_lower:
            size = "Medium van"
        elif "large" in l3_lower:
            size = "Large van"
        else:
            size = "Average van"
        fuel = _fuel_type(col_text)
        return f"{size} - {fuel}" if fuel else size

    if vehicle_type == "HGV":
        # Weight band from Level 3, loading state from Column Text
        weight_band = l3 if l3 else "All HGVs"
        loading = _loading_state(col_text)
        return f"{weight_band} - {loading}" if loading else weight_band

    if vehicle_type == "Motorcycle":
        if "small" in l3_lower:
            return "Small"
        if "medium" in l3_lower:
            return "Medium"
        if "large" in l3_lower:
            return "Large"
        if "average" in l3_lower:
            return "Average"
        return l3 if l3 else "N/A"

    return "N/A"
