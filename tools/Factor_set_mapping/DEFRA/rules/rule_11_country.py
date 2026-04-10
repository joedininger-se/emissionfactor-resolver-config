"""
Rule 11: Country
Geographic applicability of the emission factor.

- UK: UK electricity factors
- Country name: Overseas electricity (Level 2 = country name)
- Global: Most transport, fuel, waste, material factors
- N/A: Refrigerants (GWP values are not geographically specific)
"""

import pandas as pd


def _norm(val) -> str:
    s = str(val or "").strip()
    if s.lower().startswith("wtt-"):
        s = s[4:].strip()
    return s.lower()


def apply_country(row: pd.Series) -> str:
    l1 = _norm(row.get("Level 1", ""))
    l2 = str(row.get("Level 2", "") or "").strip()
    l3 = str(row.get("Level 3", "") or "").strip()
    l3_lower = l3.lower()

    # UK electricity (including SECR kWh UK electricity variants)
    if "uk electricity" in l1 or "secr kwh uk electricity" in l1:
        return "UK"

    # All SECR factors are UK-specific
    if "secr" in l1:
        return "UK"

    if "overseas electricity" in l1:
        return l2 if l2 else "Global"

    if "refrigerant" in l1:
        return "N/A"

    # Hotel stay: country is in Level 3
    if "hotel stay" in l1 or "hotel" in l1:
        return l3 if l3 else "UK"

    # London-specific transport factors (but NOT "not London" rows)
    if "london" in l3_lower and "not london" not in l3_lower:
        return "UK"

    # Electricity: UK in Level 3 signals UK-specific factor
    if "electricity" in l1 and "uk" in l3_lower:
        return "UK"

    # Most DEFRA factors are UK-derived but globally applicable
    global_l1 = [
        "fuel", "business travel- air", "business travel - air",
        "business travel- land", "business travel - land",
        "business travel- sea", "business travel - sea",
        "freighting goods", "waste disposal", "material use",
        "homeworking", "water supply", "water treatment",
        "heat and steam", "passenger vehicles", "delivery vehicles",
        "pass vehs & travel",  # WTT variant: "WTT- pass vehs & travel- land"
        "delivery vehs",       # WTT variant: "WTT- delivery vehs & freight"
    ]
    for g in global_l1:
        if g in l1:
            return "Global"

    return "Global"
