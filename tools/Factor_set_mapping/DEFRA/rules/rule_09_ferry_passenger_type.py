"""
Rule 09: Ferry Passenger Type
Applies to sea travel (Business travel- sea) rows only.
Inferred from Level 3 and Level 4.
"""

import pandas as pd


def _norm(val) -> str:
    s = str(val or "").strip()
    if s.lower().startswith("wtt-"):
        s = s[4:].strip()
    return s.lower()


def apply_ferry_passenger_type(row: pd.Series) -> str:
    l1 = _norm(row.get("Level 1", ""))
    l3 = str(row.get("Level 3", "") or "").strip().lower()
    l4 = str(row.get("Level 4", "") or "").strip().lower()

    is_sea = "business travel- sea" in l1 or "business travel - sea" in l1

    if not is_sea:
        return "N/A"

    combined = f"{l3} {l4}"

    if "foot" in combined:
        return "Foot passenger"
    # "car passenger", "car" alone, or "vehicle" all indicate passenger with vehicle
    if "car" in combined or "vehicle" in combined:
        return "Passenger with vehicle"

    return "Average passenger"
