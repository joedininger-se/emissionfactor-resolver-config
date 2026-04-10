"""
Rule 02: Activity Name
Canonical human-readable label for the activity, assembled from Level 1 + Level 2.

The WTT- prefix in Level 1 is stripped before matching (e.g. "WTT- business travel- air"
is treated the same as "Business travel- air").
"""

import pandas as pd


def _norm(val) -> str:
    """Normalize a field value: strip whitespace, lowercase, remove WTT- prefix."""
    s = str(val or "").strip()
    if s.lower().startswith("wtt-"):
        s = s[4:].strip()
    return s.lower()


def apply_activity_name(row: pd.Series) -> str:
    l1 = _norm(row.get("Level 1", ""))
    l2 = _norm(row.get("Level 2", ""))
    l2_raw = str(row.get("Level 2", "") or "").strip()

    # Air travel (passenger)
    if "business travel- air" in l1 or "business travel - air" in l1:
        return "Air Travel"

    # Air freight
    if "freighting goods" in l1 and ("air" in l2 or "flight" in l2):
        return "Air Freight"

    # Land transport (passenger)
    # Handles both "Business travel- land" and WTT variant "pass vehs & travel- land"
    if "business travel- land" in l1 or "business travel - land" in l1 or "pass vehs & travel- land" in l1:
        if "cars" in l2 or "car" in l2:
            return "Passenger Car"
        if "taxi" in l2:
            return "Taxi"
        if "motorbike" in l2 or "motorcycle" in l2:
            return "Motorcycle"
        if "bus" in l2:
            return "Bus"
        if "rail" in l2:
            return "Rail"
        if "van" in l2 or "lgv" in l2:
            return "Van / LGV"
        return f"Land Travel - {l2_raw}" if l2_raw else "Land Travel"

    # Sea travel (passenger)
    if "business travel- sea" in l1 or "business travel - sea" in l1:
        return "Ferry"

    # Passenger vehicles (own fleet / Scope 1)
    if "passenger vehicles" in l1:
        if "cars" in l2 or "car" in l2:
            return "Passenger Car"
        if "van" in l2 or "lgv" in l2:
            return "Van / LGV"
        if "motorcycle" in l2 or "motorbike" in l2:
            return "Motorcycle"
        if "taxi" in l2:
            return "Taxi"
        if "bus" in l2:
            return "Bus"
        return f"Passenger Vehicle - {l2_raw}" if l2_raw else "Passenger Vehicle"

    # Delivery vehicles (own fleet / Scope 1) and WTT delivery vehs & freight
    if "delivery vehicles" in l1 or "delivery vehs" in l1 or "delivery veh" in l1:
        if "hgv" in l2:
            return "Road Freight (HGV)"
        if "van" in l2 or "lgv" in l2:
            return "Road Freight (Van)"
        return f"Delivery Vehicle - {l2_raw}" if l2_raw else "Delivery Vehicle"

    # Freight
    if "freighting goods" in l1:
        if "hgv" in l2:
            return "Road Freight (HGV)"
        if "van" in l2 or "lgv" in l2:
            return "Road Freight (Van)"
        if "rail" in l2:
            return "Rail Freight"
        if "sea" in l2 or "tanker" in l2 or "cargo ship" in l2 or "container" in l2:
            return "Sea Freight"
        if "air" in l2 or "flight" in l2:
            return "Air Freight"
        return f"Freight - {l2_raw}" if l2_raw else "Freight"

    # Fuel combustion — use Column Text fuel type if available, else Level 2
    if l1 == "fuel":
        col_text = str(row.get("Column Text", "") or "").strip()
        # Try to extract fuel type from Column Text (e.g. "Diesel", "Natural gas")
        # Fall back to Level 2
        fuel = l2_raw if l2_raw else "Unknown fuel"
        return f"{fuel} Combustion"

    # Electricity
    if "uk electricity" in l1 or "secr kwh uk electricity" in l1:
        return "UK Grid Electricity"
    if "overseas electricity" in l1:
        return "Overseas Grid Electricity"

    # Heat & Steam
    if "heat and steam" in l1:
        return "Purchased Heat / Steam"

    # Refrigerants
    if "refrigerant" in l1:
        return f"Refrigerant - {l2_raw}" if l2_raw else "Refrigerant"

    # Waste
    if "waste disposal" in l1:
        return f"Waste - {l2_raw}" if l2_raw else "Waste Disposal"

    # Materials
    if "material use" in l1:
        return f"Material Use - {l2_raw}" if l2_raw else "Material Use"

    # Hotel
    if "hotel stay" in l1 or "hotel" in l1:
        return "Hotel Stay"

    # Homeworking
    if "homeworking" in l1:
        return "Homeworking"

    # Water
    if "water supply" in l1 or "water" in l1:
        return "Water Supply"

    # Fallback: use Level 1 + Level 2 + Level 3
    l1_raw = str(row.get("Level 1", "") or "").strip()
    l3_raw = str(row.get("Level 3", "") or "").strip()
    parts = [p for p in [l1_raw, l2_raw, l3_raw] if p]
    return " - ".join(parts) if parts else "Unknown"
