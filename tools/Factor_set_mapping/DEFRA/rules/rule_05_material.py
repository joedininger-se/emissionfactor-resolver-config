"""
Rule 05: Material
Applies only to "Material use" rows. Returns the material type from Level 2 (or Level 3
if Level 2 is a broad category).
"""

import pandas as pd


def apply_material(row: pd.Series) -> str:
    l1 = str(row.get("Level 1", "") or "").strip().lower()
    l2 = str(row.get("Level 2", "") or "").strip()
    l3 = str(row.get("Level 3", "") or "").strip()

    if "material use" not in l1:
        return "N/A"

    # If Level 2 is a broad category, use Level 3 for specificity
    broad_categories = {"construction", "electrical items", "it equipment", "other"}
    if l2.lower() in broad_categories and l3:
        return l3

    return l2 if l2 else "N/A"
