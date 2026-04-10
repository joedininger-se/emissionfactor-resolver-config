"""
Rule 03: Vehicle Type
Identifies the vehicle type from Level 1 and Level 2.

The WTT- prefix in Level 1 is stripped before matching.
"""

import pandas as pd


DEFRA_TO_API_VEHICLE_TYPE = {
    "Car": "PassengerCar",
    "HGV": "HeavyDutyTruck",
    "Van / LGV": "LightDutyTruck",
    "Taxi": "PassengerCar",
    "Ferry": "MarineVessel",
    "Ship": "MarineVessel",
    "Motorcycle": "Motorcycle",
    "Bus": "Bus",
    "Rail": "Rail",
    "Aircraft": "Aircraft",
    "N/A": "N/A",
}


def _norm(val) -> str:
    s = str(val or "").strip()
    if s.lower().startswith("wtt-"):
        s = s[4:].strip()
    return s.lower()


def apply_vehicle_type(row: pd.Series) -> str:
    l1 = _norm(row.get("Level 1", ""))
    l2 = _norm(row.get("Level 2", ""))  # WTT- prefix stripped by _norm

    # Aircraft — air travel or air freight (including WTT variants)
    if "business travel- air" in l1 or "business travel - air" in l1:
        return "Aircraft"
    if ("freighting goods" in l1 or "delivery vehs" in l1) and ("air" in l2 or "flight" in l2):
        return "Aircraft"

    # Ferry (passenger sea travel)
    if "business travel- sea" in l1 or "business travel - sea" in l1:
        return "Ferry"

    # Ship (sea freight) — Level 2 WTT prefix stripped so "wtt- sea tanker" → "sea tanker"
    if "tanker" in l2 or "cargo ship" in l2 or "container ship" in l2:
        return "Ship"
    if ("freighting goods" in l1 or "delivery vehs" in l1) and ("sea" in l2 or "container" in l2):
        return "Ship"

    # WTT passenger vehicles & travel land (e.g. "WTT- pass vehs & travel- land")
    if "pass vehs & travel- land" in l1 or "pass vehs & travel - land" in l1:
        if "cars" in l2 or " car" in l2 or l2 == "car":
            return "Car"
        if "taxi" in l2:
            return "Taxi"
        if "motorbike" in l2 or "motorcycle" in l2:
            return "Motorcycle"
        if "van" in l2 or "lgv" in l2:
            return "Van / LGV"
        if "bus" in l2:
            return "Bus"
        if "rail" in l2:
            return "Rail"

    # Road vehicles — check Level 2 first (most specific)
    if "cars" in l2 or " car" in l2 or l2 == "car":
        return "Car"
    if "taxi" in l2:
        return "Taxi"
    if "motorbike" in l2 or "motorcycle" in l2:
        return "Motorcycle"
    if "van" in l2 or "lgv" in l2:
        return "Van / LGV"
    if "hgv" in l2:
        return "HGV"
    if "bus" in l2 or "coach" in l2:
        return "Bus"
    if "rail" in l2:
        return "Rail"

    # Passenger vehicles (own fleet)
    if "passenger vehicles" in l1:
        if "cars" in l2 or "car" in l2:
            return "Car"
        if "van" in l2 or "lgv" in l2:
            return "Van / LGV"
        if "motorcycle" in l2 or "motorbike" in l2:
            return "Motorcycle"
        if "taxi" in l2:
            return "Taxi"
        if "bus" in l2:
            return "Bus"

    # Delivery vehicles (own fleet) and WTT delivery vehs & freight
    if "delivery vehicles" in l1 or "delivery vehs" in l1 or "delivery veh" in l1:
        if "hgv" in l2:
            return "HGV"
        if "van" in l2 or "lgv" in l2:
            return "Van / LGV"

    # Non-vehicle categories
    non_vehicle_l1 = [
        "fuel", "uk electricity", "overseas electricity", "heat and steam",
        "refrigerant", "waste disposal", "material use", "hotel stay",
        "homeworking", "water supply", "water treatment", "secr kwh",
    ]
    for nv in non_vehicle_l1:
        if nv in l1:
            return "N/A"

    return "N/A"


def normalize_vehicle_type(vehicle_type: str) -> str:
    """Map DEFRA-native vehicle labels to the API enum values."""
    normalized = str(vehicle_type or "").strip()
    if not normalized:
        return "N/A"
    return DEFRA_TO_API_VEHICLE_TYPE.get(normalized, normalized)


def apply_vehicle_type_api(row: pd.Series) -> str:
    """Return the API-normalized vehicle type while preserving DEFRA matching logic."""
    return normalize_vehicle_type(apply_vehicle_type(row))
