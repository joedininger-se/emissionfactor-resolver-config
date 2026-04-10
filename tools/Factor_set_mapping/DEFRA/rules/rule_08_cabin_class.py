"""
Rule 08: Cabin Class
Applies to air passenger travel rows only (not air freight).
Inferred from Level 3 and Level 4.
"""

import pandas as pd


def _norm(val) -> str:
    s = str(val or "").strip()
    if s.lower().startswith("wtt-"):
        s = s[4:].strip()
    return s.lower()


def apply_cabin_class(row: pd.Series) -> str:
    l1 = _norm(row.get("Level 1", ""))
    l2 = _norm(row.get("Level 2", ""))
    l3 = str(row.get("Level 3", "") or "").strip()
    l4 = str(row.get("Level 4", "") or "").strip()
    l3_lower = l3.lower()
    l4_lower = l4.lower()

    # Only applies to passenger air travel (not air freight)
    is_air_passenger = (
        "business travel- air" in l1
        or "business travel - air" in l1
    )
    # Exclude air freight rows
    is_air_freight = "freighting goods" in l1 and ("air" in l2 or "flight" in l2)

    if not is_air_passenger or is_air_freight:
        return "N/A"

    # Domestic flights have no class breakdown in DEFRA
    if l3_lower == "domestic":
        return "Average passenger"

    # Check Level 4 first (most specific)
    if l4_lower:
        if "economy+" in l4_lower or "premium economy" in l4_lower:
            return "Economy+"
        if "economy" in l4_lower:
            return "Economy"
        if "business" in l4_lower:
            return "Business"
        if "first" in l4_lower:
            return "First"
        if "average passenger" in l4_lower or "average" in l4_lower:
            return "Average passenger"

    # Check Level 3 as fallback
    if l3_lower:
        if "economy+" in l3_lower or "premium economy" in l3_lower:
            return "Economy+"
        if "economy" in l3_lower:
            return "Economy"
        if "business" in l3_lower:
            return "Business"
        if "first" in l3_lower:
            return "First"
        if "average passenger" in l3_lower or "average" in l3_lower:
            return "Average passenger"

    return "Average passenger"
