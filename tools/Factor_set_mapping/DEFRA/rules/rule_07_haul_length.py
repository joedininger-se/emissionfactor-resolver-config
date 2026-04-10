"""
Rule 07: Haul Length
Applies to air travel and air freight rows only.
Inferred from Level 3.
"""

import pandas as pd


def _norm(val) -> str:
    s = str(val or "").strip()
    if s.lower().startswith("wtt-"):
        s = s[4:].strip()
    return s.lower()


def apply_haul_length(row: pd.Series) -> str:
    l1 = _norm(row.get("Level 1", ""))
    l2 = _norm(row.get("Level 2", ""))
    l3 = str(row.get("Level 3", "") or "").strip()
    l3_lower = l3.lower()

    is_air = (
        "business travel- air" in l1
        or "business travel - air" in l1
        or ("freighting goods" in l1 and ("air" in l2 or "flight" in l2))
        or ("delivery vehs" in l1 and ("air" in l2 or "flight" in l2))
    )

    if not is_air:
        return "N/A"

    if l3_lower.startswith("domestic"):
        return "Domestic"
    if "short-haul" in l3_lower:
        return "Short-haul"
    if "long-haul" in l3_lower:
        return "Long-haul"
    if "international" in l3_lower and "short" not in l3_lower and "long" not in l3_lower:
        return "International (non-UK)"

    return "N/A"
