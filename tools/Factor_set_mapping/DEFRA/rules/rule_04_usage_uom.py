"""
Rule 04: Usage UOM
Direct copy from the UOM (Simple) column. No inference needed.
"""

import pandas as pd


def apply_usage_uom(row: pd.Series) -> str:
    val = row.get("UOM (Simple)", row.get("UOM", ""))
    if val is None or (isinstance(val, float) and str(val) == "nan"):
        return "N/A"
    return str(val).strip() or "N/A"
