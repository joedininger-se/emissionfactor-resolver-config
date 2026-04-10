"""
Rule 06: Disposal Route
Applies only to "Waste disposal" rows.

Detection priority:
  1. Level 2 — used when Level 2 itself names the disposal method
     (e.g. "Landfill", "Incineration", "Composting")
  2. Column Text — used when Level 2 is a material category (e.g. "Construction")
     and the disposal method is carried in Column Text instead
     (e.g. "Landfill", "Incineration with Energy Recovery", "Closed-loop", etc.)
"""

import pandas as pd


def _match_disposal(text: str) -> str | None:
    """Return a canonical disposal route label if text matches, else None."""
    t = text.lower()
    if "landfill" in t:
        return "Landfill"
    if "incineration" in t or "combustion" in t:
        return "Incineration"
    if "closed-loop" in t or "closed loop" in t:
        return "Closed-loop recycling"
    if "open-loop" in t or "open loop" in t:
        return "Open-loop recycling"
    if "recycling" in t or "recycle" in t:
        return "Recycling"
    if "compost" in t:
        return "Composting"
    if "anaerobic" in t:
        return "Anaerobic Digestion"
    if "reuse" in t or "re-use" in t:
        return "Reuse"
    return None


def apply_disposal_route(row: pd.Series) -> str:
    l1 = str(row.get("Level 1", "") or "").strip().lower()

    if "waste disposal" not in l1:
        return "N/A"

    l2 = str(row.get("Level 2", "") or "").strip()

    # Primary: try Level 2 first
    match = _match_disposal(l2)
    if match:
        return match

    # Secondary: Level 2 is a material category (e.g. "Construction") —
    # check Column Text for the actual disposal method
    col_text = str(row.get("Column Text", "") or "").strip()
    match = _match_disposal(col_text)
    if match:
        return match

    # Fallback: return raw Level 2
    return l2 if l2 else "N/A"
