"""
Rule 12: Homeworking
Applies only to rows where Level 1 == "Homeworking".
"""

import pandas as pd


def apply_homeworking(row: pd.Series) -> str:
    l1 = str(row.get("Level 1", "") or "").strip().lower()
    return "Yes" if "homeworking" in l1 else "N/A"
