"""
Rule 13: Radiative Forcing
Applies to air travel rows only.

Key rule from DEFRA methodology:
  - The 1.7x RF multiplier is applied to the CO2 component of direct emissions only.
  - WTT rows NEVER carry the RF uplift.
  - Detection: Level 3, Level 4, or Column Text contains "with RF" or "including RF".
"""

import pandas as pd


def _norm(val) -> str:
    s = str(val or "").strip()
    if s.lower().startswith("wtt-"):
        s = s[4:].strip()
    return s.lower()


def apply_radiative_forcing(row: pd.Series, lifecycle: str) -> str:
    l1 = _norm(row.get("Level 1", ""))
    l2 = _norm(row.get("Level 2", ""))
    l3 = str(row.get("Level 3", "") or "").strip().lower()
    l4 = str(row.get("Level 4", "") or "").strip().lower()

    is_air = (
        "business travel- air" in l1
        or "business travel - air" in l1
        or ("freighting goods" in l1 and ("air" in l2 or "flight" in l2))
    )

    if not is_air:
        return "N/A"

    # WTT rows never carry the RF uplift per DEFRA methodology
    if lifecycle == "WTT":
        return "No"

    col_text = str(row.get("Column Text", "") or "").strip().lower()
    combined = f"{l3} {l4} {col_text}"
    if "with rf" in combined or "including rf" in combined:
        return "Yes"

    return "No"
