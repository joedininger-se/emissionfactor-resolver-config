from __future__ import annotations

import csv
import re
import sys
from pathlib import Path
from typing import Iterable


SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parents[2]
SOURCE_CSV = Path(r"c:\Users\jdininger\Downloads\ghg-emission-factors-hub-2025.csv")
OUTPUT_CSV = SCRIPT_DIR / "output" / "EPAEFHUB_2025.csv"
STATIONARY_REFERENCE_CSV = SCRIPT_DIR / "output" / "epa_efhub_2025_stationary_combustion.csv"
DATA_ASSET_CSV = REPO_ROOT / "reference_documentation" / "Copy of Data Asset list with levels.csv"

sys.path.insert(0, str(SCRIPT_DIR.parent))
from shared.uom_lookup import get_uom_code
from cleanup_csv_to_template import (
    apply_lifecycle_mutex,
    canonical_est_root,
    derive_scope,
    route_person_travel_row,
)


OUTPUT_COLUMNS = [
    "ID",
    "Scope",
    "Level 1",
    "Level 2",
    "Level 3",
    "Level 4",
    "Column Text",
    "UOM (Simple)",
    "GHG/Unit",
    "GHG Conversion Factor 2025",
    "fuel_combustion_lifecycle",
    "Activity Name",
    "decision_point_vehicle_type",
    "decision_point_heating_value_type",
    "decision_point_material",
    "decision_point_disposal_route",
    "decision_point_haul_length",
    "decision_point_cabin_class",
    "Country",
    "decision_point_homeworking",
    "decision_point_radiative_forcing",
    "Emission Factor Name",
    "Usage UOM",
    "decision_point_vehicle_sub_type",
    "platform_ef_source",
    "platform_ef_year",
    "scope",
    "scope_3_category",
    "EST",
    "da_level_0",
    "da_level_1",
    "da_level_2",
    "da_level_3",
    "decision_point_fuel_type",
    "business_entity_location_country",
    "lifecycle_coverage_profile",
]

GWP_CH4 = 28
GWP_N2O = 265
LB_TO_KG = 0.453592
PLATFORM_SOURCE = "EPAEFHUB"
PLATFORM_YEAR = "2025"
COUNTRY = "USA"

UOM_CODE_OVERRIDES = {
    "mmBtu": "MMBtu",
    "short ton": "st",
    "gallon": "gal",
    "scf": "ft^3",
    "vehicle-mile": "mi",
    "passenger-mile": "mi",
    "short ton-mile": "st-mi",
    "MWh": "MWh",
    "kg": "kg",
}

MOBILE_FUEL_MAP = {
    "aviation gasoline": ("MobileCombustion_AviationGasoline", "Mobile Combustion", "AviationGasoline", "", ""),
    "biodiesel": ("MobileCombustion_Biodiesel", "Mobile Combustion", "Biodiesel", "", ""),
    "biodiesel (100%)": ("MobileCombustion_Biodiesel", "Mobile Combustion", "Biodiesel", "", ""),
    "compressed natural gas (cng)": ("MobileCombustion_CompressedNaturalGas", "Mobile Combustion", "CompressedNaturalGas", "", ""),
    "cng": ("MobileCombustion_CompressedNaturalGas", "Mobile Combustion", "CompressedNaturalGas", "", ""),
    "diesel": ("MobileCombustion_Diesel", "Mobile Combustion", "Diesel", "", ""),
    "diesel fuel": ("MobileCombustion_Diesel", "Mobile Combustion", "Diesel", "", ""),
    "diesel equipment": ("MobileCombustion_Diesel", "Mobile Combustion", "Diesel", "", ""),
    "diesel off-road trucks": ("MobileCombustion_Diesel", "Mobile Combustion", "Diesel", "", ""),
    "ethanol": ("MobileCombustion_Biogasoline", "Mobile Combustion", "Biogasoline", "", ""),
    "ethanol (100%)": ("MobileCombustion_Biogasoline", "Mobile Combustion", "Biogasoline", "", ""),
    "gasoline": ("MobileCombustion_Petrol", "Mobile Combustion", "Petrol", "", ""),
    "gasoline (2 stroke)": ("MobileCombustion_Petrol", "Mobile Combustion", "Petrol", "", ""),
    "gasoline (4 stroke)": ("MobileCombustion_Petrol", "Mobile Combustion", "Petrol", "", ""),
    "gasoline off-road trucks": ("MobileCombustion_Petrol", "Mobile Combustion", "Petrol", "", ""),
    "jet fuel": ("MobileCombustion_JetFuelA1", "Mobile Combustion", "JetFuelA1", "", ""),
    "kerosene-type jet fuel": ("MobileCombustion_JetFuelA1", "Mobile Combustion", "JetFuelA1", "", ""),
    "liquefied natural gas (lng)": ("MobileCombustion_NaturalGas", "Mobile Combustion", "NaturalGas", "", ""),
    "lng": ("MobileCombustion_NaturalGas", "Mobile Combustion", "NaturalGas", "", ""),
    "liquefied petroleum gases (lpg)": ("MobileCombustion_LiquidPetroleumGas", "Mobile Combustion", "LiquidPetroleumGas", "", ""),
    "lpg": ("MobileCombustion_LiquidPetroleumGas", "Mobile Combustion", "LiquidPetroleumGas", "", ""),
    "methanol": ("MobileCombustion_Biogasoline", "Mobile Combustion", "Biogasoline", "", ""),
    "motor gasoline": ("MobileCombustion_Petrol", "Mobile Combustion", "Petrol", "", ""),
    "residual fuel oil": ("MobileCombustion_GasOil", "Mobile Combustion", "GasOil", "", ""),
}

MOBILE_VEHICLE_TYPE_MAP = {
    "gasoline passenger cars": "PassengerCar",
    "passenger cars": "PassengerCar",
    "passenger car a": "PassengerCar",
    "gasoline light-duty trucks": "LightDutyTruck",
    "gasoline light-duty trucks (vans, pickup trucks, suvs)": "LightDutyTruck",
    "light-duty trucks": "LightDutyTruck",
    "light-duty truck b": "LightDutyTruck",
    "light-duty cars": "PassengerCar",
    "gasoline heavy-duty vehicles": "HeavyDutyTruck",
    "medium- and heavy-duty vehicles": "HeavyDutyTruck",
    "medium- and heavy-duty truck": "HeavyDutyTruck",
    "medium- and heavy-duty truckc": "HeavyDutyTruck",
    "medium-duty trucks": "HeavyDutyTruck",
    "heavy-duty trucks": "HeavyDutyTruck",
    "gasoline motorcycles": "Motorcycle",
    "motorcycle": "Motorcycle",
    "buses": "Bus",
    "bus": "Bus",
    "ships and boats": "Ship",
    "waterborne craft": "Ship",
    "locomotives": "Rail",
    "rail": "Rail",
    "railroad equipment": "Rail",
    "intercity rail - northeast corridor c": "Rail",
    "intercity rail - other routes c": "Rail",
    "intercity rail - national average c": "Rail",
    "commuter rail d": "Rail",
    "transit rail (i.e. subway, tram) e": "Rail",
    "aircraft": "Aircraft",
    "air travel - short haul (< 300 miles)": "Aircraft",
    "air travel - medium haul (>= 300 miles, < 2300 miles)": "Aircraft",
    "air travel - long haul (>= 2300 miles)": "Aircraft",
}

TABLE8_MODE_MAP = {
    "medium- and heavy-duty truck": ("FreightAndTransportation_RoadTransport", "Freight and Transportation", "RoadTransport", "", "", "HeavyDutyTruck"),
    "medium- and heavy-duty truckc": ("FreightAndTransportation_RoadTransport", "Freight and Transportation", "RoadTransport", "", "", "HeavyDutyTruck"),
    "passenger car a": ("FreightAndTransportation_RoadTransport", "Freight and Transportation", "RoadTransport", "", "", "PassengerCar"),
    "light-duty truck b": ("FreightAndTransportation_RoadTransport", "Freight and Transportation", "RoadTransport", "", "", "LightDutyTruck"),
    "rail": ("FreightAndTransportation_RailTransport", "Freight and Transportation", "RailTransport", "", "", "Rail"),
    "waterborne craft": ("FreightAndTransportation_MarineTransport", "Freight and Transportation", "MarineTransport", "", "", "Ship"),
    "aircraft": ("FreightAndTransportation_AirTransport", "Freight and Transportation", "AirTransport", "", "", "Aircraft"),
}

TABLE10_MODE_MAP = {
    "passenger car a": {
        "est": "PersonTravel_Automobile_Sedan",
        "da": ("Person Travel", "Automobile", "Sedan", ""),
        "vehicle_type": "PassengerCar",
        "vehicle_sub_type": "",
        "haul_length": "",
        "cabin_class": "",
        "level2": "Passenger Car",
        "level3": "",
        "level4": "",
        "activity_name": "Passenger Car",
    },
    "light-duty truck b": {
        "est": "PersonTravel_Automobile_Truck",
        "da": ("Person Travel", "Automobile", "Truck", ""),
        "vehicle_type": "LightDutyTruck",
        "vehicle_sub_type": "",
        "haul_length": "",
        "cabin_class": "",
        "level2": "Light-Duty Truck",
        "level3": "",
        "level4": "",
        "activity_name": "Light-Duty Truck",
    },
    "motorcycle": {
        "est": "PersonTravel_Automobile_Motorcycle",
        "da": ("Person Travel", "Automobile", "Motorcycle", ""),
        "vehicle_type": "Motorcycle",
        "vehicle_sub_type": "",
        "haul_length": "",
        "cabin_class": "",
        "level2": "Motorcycle",
        "level3": "",
        "level4": "",
        "activity_name": "Motorcycle",
    },
    "intercity rail - northeast corridor c": {
        "est": "PersonTravel_Rail_NationalRail",
        "da": ("Person Travel", "Rail", "NationalRail", ""),
        "vehicle_type": "Rail",
        "vehicle_sub_type": "National Rail",
        "haul_length": "",
        "cabin_class": "",
        "level2": "Intercity Rail",
        "level3": "Northeast Corridor",
        "level4": "",
        "activity_name": "Intercity Rail - Northeast Corridor",
    },
    "intercity rail - other routes c": {
        "est": "PersonTravel_Rail_NationalRail",
        "da": ("Person Travel", "Rail", "NationalRail", ""),
        "vehicle_type": "Rail",
        "vehicle_sub_type": "National Rail",
        "haul_length": "",
        "cabin_class": "",
        "level2": "Intercity Rail",
        "level3": "Other Routes",
        "level4": "",
        "activity_name": "Intercity Rail - Other Routes",
    },
    "intercity rail - national average c": {
        "est": "PersonTravel_Rail_NationalRail",
        "da": ("Person Travel", "Rail", "NationalRail", ""),
        "vehicle_type": "Rail",
        "vehicle_sub_type": "National Rail",
        "haul_length": "",
        "cabin_class": "",
        "level2": "Intercity Rail",
        "level3": "National Average",
        "level4": "",
        "activity_name": "Intercity Rail - National Average",
    },
    "commuter rail d": {
        "est": "PersonTravel_Rail_NationalRail",
        "da": ("Person Travel", "Rail", "NationalRail", ""),
        "vehicle_type": "Rail",
        "vehicle_sub_type": "National Rail",
        "haul_length": "",
        "cabin_class": "",
        "level2": "Commuter Rail",
        "level3": "",
        "level4": "",
        "activity_name": "Commuter Rail",
    },
    "transit rail (i.e. subway, tram) e": {
        "est": "PersonTravel_Rail_LightRailAndTram",
        "da": ("Person Travel", "Rail", "LightRailAndTram", ""),
        "vehicle_type": "Rail",
        "vehicle_sub_type": "Light Rail",
        "haul_length": "",
        "cabin_class": "",
        "level2": "Transit Rail (i.e. Subway, Tram)",
        "level3": "",
        "level4": "",
        "activity_name": "Transit Rail",
    },
    "bus": {
        "est": "PersonTravel_Bus_LocalBus",
        "da": ("Person Travel", "Bus", "LocalBus", ""),
        "vehicle_type": "Bus",
        "vehicle_sub_type": "Local bus",
        "haul_length": "",
        "cabin_class": "",
        "level2": "Bus",
        "level3": "",
        "level4": "",
        "activity_name": "Bus",
    },
    "air travel - short haul (< 300 miles)": {
        "est": "PersonTravel_Air_ShortHaul_AveragePassenger",
        "da": ("Person Travel", "Air", "ShortHaul", "AveragePassenger"),
        "vehicle_type": "Aircraft",
        "vehicle_sub_type": "",
        "haul_length": "Short-haul",
        "cabin_class": "Average passenger",
        "level2": "Air Travel",
        "level3": "Short Haul (< 300 miles)",
        "level4": "",
        "activity_name": "Air Travel",
    },
    "air travel - medium haul (>= 300 miles, < 2300 miles)": {
        "est": "PersonTravel_Air_MediumHaul_AveragePassenger",
        "da": ("Person Travel", "Air", "MediumHaul", "AveragePassenger"),
        "vehicle_type": "Aircraft",
        "vehicle_sub_type": "",
        "haul_length": "Medium-haul",
        "cabin_class": "Average passenger",
        "level2": "Air Travel",
        "level3": "Medium Haul (>= 300 miles, < 2300 miles)",
        "level4": "",
        "activity_name": "Air Travel",
    },
    "air travel - long haul (>= 2300 miles)": {
        "est": "PersonTravel_Air_LongHaul_AveragePassenger",
        "da": ("Person Travel", "Air", "LongHaul", "AveragePassenger"),
        "vehicle_type": "Aircraft",
        "vehicle_sub_type": "",
        "haul_length": "Long-haul",
        "cabin_class": "Average passenger",
        "level2": "Air Travel",
        "level3": "Long Haul (>= 2300 miles)",
        "level4": "",
        "activity_name": "Air Travel",
    },
}

WASTE_CATEGORY_MAP = {
    "aluminum cans": "Metals",
    "aluminum ingot": "Metals",
    "steel cans": "Metals",
    "copper wire": "Metals",
    "mixed metals": "Metals",
    "structural steel": "Metals",
    "glass": "Glass",
    "hdpe": "Plastics",
    "ldpe": "Plastics",
    "pet": "Plastics",
    "lldpe": "Plastics",
    "pp": "Plastics",
    "ps": "Plastics",
    "pvc": "Plastics",
    "pla": "Plastics",
    "mixed plastics": "Plastics",
    "carpet": "Plastics",
    "vinyl flooring": "Plastics",
    "tires": "Plastics",
    "corrugated containers": "Cardboard",
    "magazines/third-class mail": "Paper",
    "newspaper": "Paper",
    "office paper": "Paper",
    "phonebooks": "Paper",
    "textbooks": "Paper",
    "mixed paper (general)": "Paper",
    "mixed paper (primarily residential)": "Paper",
    "mixed paper (primarily from offices)": "Paper",
    "dimensional lumber": "Wood",
    "medium-density fiberboard": "Wood",
    "wood flooring": "Wood",
    "food waste (non-meat)": "Organics",
    "food waste (meat only)": "Organics",
    "beef": "Organics",
    "poultry": "Organics",
    "grains": "Organics",
    "bread": "Organics",
    "fruits and vegetables": "Organics",
    "dairy products": "Organics",
    "yard trimmings": "Organics",
    "grass": "Organics",
    "leaves": "Organics",
    "branches": "Organics",
    "food waste": "Organics",
    "mixed organics": "Organics",
    "mixed msw": "MixedMunicipalSolidWaste",
    "mixed recyclables": "MixedRecyclables",
    "desktop cpus": "ElectricalItems",
    "portable electronic devices": "ElectricalItems",
    "flat-panel displays": "ElectricalItems",
    "crt displays": "ElectricalItems",
    "electronic peripherals": "ElectricalItems",
    "hard-copy devices": "ElectricalItems",
    "mixed electronics": "ElectricalItems",
    "clay bricks": "ConstructionMaterialInert",
    "concrete": "ConstructionMaterialInert",
    "fly ash": "ConstructionMaterialInert",
    "asphalt concrete": "ConstructionMaterialInert",
    "asphalt shingles": "ConstructionMaterialInert",
    "drywall": "ConstructionMaterialInert",
    "fiberglass insulation": "ConstructionMaterialInert",
}

WASTE_ROUTE_MAP = {
    "RecycledA": ("Recycled", "Recycled"),
    "LandfilledB": ("Landfilled", "Landfill"),
    "CombustedC": ("Combusted", "WasteToEnergy"),
    "CompostedD": ("Composted", "Composted"),
    "Anaerobically Digested (Dry Digestate with Curing)": (
        "Anaerobically Digested (Dry Digestate with Curing)",
        "AnaerobicDigestion",
    ),
    "Anaerobically Digested (Wet Digestate with Curing)": (
        "Anaerobically Digested (Wet  Digestate with Curing)",
        "AnaerobicDigestion",
    ),
}

TABLE11_SPECIAL_REFRIGERANT_MAP = {
    "carbon dioxide": ("Major Greenhouse Gases", "CO2"),
    "methane": ("Major Greenhouse Gases", "CH4"),
    "nitrous oxide": ("Major Greenhouse Gases", "N2O"),
    "sulfur hexafluoride": ("Fully fluorinated species", "Sulfur hexafluoride"),
    "nitrogen trifluoride": ("Fully fluorinated species", "Nitrogen trifluoride"),
    "pfc-318": ("Fully fluorinated species", "PFC-C-318"),
    "pfc-91-18": ("Fully fluorinated species", "PFC-9-1-18"),
}

VERTEX_TABLE5_VEHICLES = {
    "agricultural equipment",
    "aircraft",
    "airport equipment",
    "construction/mining equipment",
    "industrial/commercial equipment",
    "lawn and garden equipment",
    "locomotives",
    "logging equipment",
    "railroad equipment",
    "recreational equipment",
    "ships and boats",
}


def clean_text(value: str) -> str:
    if value is None:
        return ""
    text = str(value).replace("\u00a0", " ").replace("\n", " ").replace("\r", " ")
    text = re.sub(r"\s+", " ", text).strip()
    return text.strip('"')


def clean_number(value: str) -> float | None:
    text = clean_text(value)
    if not text:
        return None
    upper = text.upper()
    if upper in {"NA", "N/A"}:
        return None
    text = text.replace(",", "").replace("%", "")
    try:
        return float(text)
    except ValueError:
        return None


def format_factor(value: float) -> str:
    return f"{value:.5f}"


def row_contains(row: list[str], *needles: str) -> bool:
    haystack = " ".join(clean_text(cell) for cell in row).lower()
    return all(needle.lower() in haystack for needle in needles)


def safe_cell(row: list[str], index: int) -> str:
    if index < len(row):
        return row[index]
    return ""


def normalize_id_part(value: str) -> str:
    text = clean_text(value)
    text = re.sub(r"[^A-Za-z0-9]+", "_", text)
    return text.strip("_") or "row"


def strip_trailing_footnote(value: str) -> str:
    text = clean_text(value)
    text = re.sub(r"\s+[A-E]$", "", text)
    return re.sub(r"([A-Za-z])[A-E]$", r"\1", text)


def build_id(scope_num: int, table_num: int, identifier: str, uom: str, seq: int = 1) -> str:
    return f"{scope_num}_T{table_num}_{normalize_id_part(identifier)}_{normalize_id_part(uom)}_{seq}"


def build_emission_factor_name(level1: str, level2: str, level3: str, level4: str = "") -> str:
    """Build EF name in API format: EPAEFHub - 2025 - [Category] - [Item] - [Detail]"""
    parts = ["EPAEFHub", "2025"]
    
    if level1 == "Fuels":
        if level2 == "Biomass Fuels - Kraft Pulping Liquor, by Wood Furnish":
            parts.append("Biomass Fuels -   Kraft Pulping Liquor, by Wood Furnish")
        else:
            parts.append(level2)
        if level3:
            parts.append(level3)
    elif level1 == "Mobile Combustion":
        parts.append("Mobile Combustion")
        if level2:
            parts.append(level2)
        if level3:
            parts.append(level3)
    elif level1 == "Waste":
        parts.append("Waste Disposal")
        if level3:
            parts.append(level3)
        if level4:
            parts.append(level4)
    elif level1 == "Freight and Transportation":
        parts.append("Freight Transport")
        if level3:
            parts.append(level3)
    elif level1 == "Person Travel":
        parts.append("Personal Transport")
        if level2 == "Air Travel":
            parts.append(level2)
            if level3:
                parts.append(level3)
        elif level2 == "Intercity Rail":
            parts.append(level2)
            if level3:
                parts.append(level3)
        elif level2:
            parts.append(level2)
        elif level3:
            parts.append(level3)
    elif level1 == "Refrigerants and Fugitive Gases":
        if level2 == "Refrigerant Blends":
            parts.append("Blended Refrigerants")
            if level3:
                parts.append(level3)
        else:
            parts.append("Refrigerants and Fugitive Gases")
            if level2:
                parts.append(level2)
            if level3:
                parts.append(level3)
    elif level1 == "Electricity":
        parts.append("Electricity")
        if level2:
            parts.append(level2)
        if level3:
            parts.append(level3)
    elif level1 == "Steam and Heat":
        parts.append("Steam & Heat")
        if level2:
            parts.append(level2)
    else:
        if level1:
            parts.append(level1)
        if level2:
            parts.append(level2)
        if level3:
            parts.append(level3)
        if level4:
            parts.append(level4)
    
    return " - ".join(part for part in parts if clean_text(part))


def resolve_uom_code(uom_label: str) -> str:
    if uom_label in UOM_CODE_OVERRIDES:
        return UOM_CODE_OVERRIDES[uom_label]
    code = get_uom_code(uom_label)
    if code:
        return code
    return ""


def load_rows(path: Path) -> list[list[str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.reader(handle))


def find_table_starts(rows: list[list[str]]) -> dict[int, int]:
    starts: dict[int, int] = {}
    table_pattern = re.compile(r"^Table\s+(\d+)$", re.IGNORECASE)
    for index, row in enumerate(rows):
        marker = clean_text(safe_cell(row, 1))
        match = table_pattern.match(marker)
        if not match:
            continue
        table_num = int(match.group(1))
        starts.setdefault(table_num, index)
    return starts


def slice_table(rows: list[list[str]], starts: dict[int, int], table_num: int) -> list[list[str]]:
    start = starts[table_num]
    later_starts = [index for num, index in starts.items() if num > table_num]
    end = min(later_starts) if later_starts else len(rows)
    return rows[start:end]


def load_stationary_mapping(path: Path) -> dict[str, tuple[str, str, str, str, str]]:
    lookup: dict[str, tuple[str, str, str, str, str]] = {}
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        for record in reader:
            fuel = clean_text(record.get("Fuel Type", ""))
            est = clean_text(record.get("EST", ""))
            if not fuel or not est:
                continue
            est_parts = est.split("_")
            da0 = "Stationary Combustion"
            da1 = ""
            da2 = ""
            da3 = ""
            if len(est_parts) >= 2:
                if est_parts[1] in {"Coal", "Biomass"}:
                    da1 = est_parts[1]
                    da2 = "_".join(est_parts[2:])
                else:
                    da1 = "_".join(est_parts[1:])
            lookup[fuel.lower()] = (est, da0, da1, da2, da3)
    return lookup


def load_refrigerant_blend_lookup(path: Path) -> dict[str, str]:
    lookup: dict[str, str] = {}
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        for record in reader:
            if clean_text(record.get("Level 0", "")) != "Refrigerants and Fugitive Gases":
                continue
            if clean_text(record.get("Level 1", "")) != "Refrigerant Blends":
                continue
            level2 = clean_text(record.get("Level 2", ""))
            if "_" in level2:
                suffix = level2.split("_")[-1]
                taxonomy_name = level2.lstrip("_")
                if taxonomy_name == "R-407D":
                    taxonomy_name = "R407D"
                lookup[suffix.lower()] = taxonomy_name
    return lookup


def co2e_from_kg_g(co2_kg: float | None, ch4_g: float | None, n2o_g: float | None) -> float:
    total = 0.0
    if co2_kg is not None:
        total += co2_kg
    if ch4_g is not None:
        total += (ch4_g / 1000.0) * GWP_CH4
    if n2o_g is not None:
        total += (n2o_g / 1000.0) * GWP_N2O
    return total


def co2e_from_lb(co2_lb: float | None, ch4_lb: float | None, n2o_lb: float | None) -> float:
    co2_kg = co2_lb * LB_TO_KG if co2_lb is not None else None
    ch4_kg = ch4_lb * LB_TO_KG if ch4_lb is not None else None
    n2o_kg = n2o_lb * LB_TO_KG if n2o_lb is not None else None
    total = 0.0
    if co2_kg is not None:
        total += co2_kg
    if ch4_kg is not None:
        total += ch4_kg * GWP_CH4
    if n2o_kg is not None:
        total += n2o_kg * GWP_N2O
    return total


def make_row(
    *,
    row_id: str,
    scope: str,
    level1: str,
    level2: str,
    level3: str,
    level4: str,
    column_text: str,
    uom_simple: str,
    factor: float,
    activity_name: str,
    est: str,
    da_levels: tuple[str, str, str, str],
    fuel_combustion_lifecycle: str = "",
    vehicle_type: str = "",
    heating_value_type: str = "",
    material: str = "",
    disposal_route: str = "",
    haul_length: str = "",
    cabin_class: str = "",
    vehicle_sub_type: str = "",
    lifecycle_coverage_profile: str = "",
) -> dict[str, str]:
    ef_name = build_emission_factor_name(level1, level2, level3, level4)
    row = {
        "ID": row_id,
        "Scope": scope,
        "Level 1": level1,
        "Level 2": level2,
        "Level 3": level3,
        "Level 4": level4,
        "Column Text": column_text,
        "UOM (Simple)": uom_simple,
        "GHG/Unit": "kg CO2e",
        "GHG Conversion Factor 2025": format_factor(factor),
        "fuel_combustion_lifecycle": fuel_combustion_lifecycle,
        "Activity Name": activity_name,
        "decision_point_vehicle_type": vehicle_type,
        "decision_point_heating_value_type": heating_value_type,
        "decision_point_material": material,
        "decision_point_disposal_route": disposal_route,
        "decision_point_haul_length": haul_length,
        "decision_point_cabin_class": cabin_class,
        "Country": COUNTRY,
        "decision_point_homeworking": "",
        "decision_point_radiative_forcing": "",
        "Emission Factor Name": ef_name,
        "Usage UOM": resolve_uom_code(uom_simple),
        "decision_point_vehicle_sub_type": vehicle_sub_type,
        "platform_ef_source": PLATFORM_SOURCE,
        "platform_ef_year": PLATFORM_YEAR,
        "scope": "",
        "scope_3_category": "",
        "EST": est,
        "da_level_0": da_levels[0],
        "da_level_1": da_levels[1],
        "da_level_2": da_levels[2],
        "da_level_3": da_levels[3],
        "decision_point_fuel_type": "",
        "business_entity_location_country": COUNTRY,
        "lifecycle_coverage_profile": lifecycle_coverage_profile,
    }
    return finalize_generated_row(row)


def finalize_generated_row(row: dict[str, str]) -> dict[str, str]:
    row["scope"], row["scope_3_category"] = derive_scope(canonical_est_root(row.get("EST", "")))
    finalized, _ = apply_lifecycle_mutex(row)
    return finalized


def expand_person_travel_row(base_row: dict[str, str]) -> list[dict[str, str]]:
    routed_rows, trace = route_person_travel_row(
        base_row.get("EST", ""),
        base_row.get("Emission Factor Name", ""),
        base_row,
        list(base_row.keys()),
    )
    if not routed_rows:
        raise ValueError(
            f"Failed to route EPAEFHUB person-travel row: {base_row.get('Emission Factor Name', '')} "
            f"({trace.get('reason', 'unmatched')})"
        )
    return [finalize_generated_row(row) for row in routed_rows]


def parse_stationary_rows(
    table_rows: list[list[str]],
    mapping: dict[str, tuple[str, str, str, str, str]],
) -> list[dict[str, str]]:
    rows_out: list[dict[str, str]] = []
    current_category = ""
    current_unit = ""
    for row in table_rows:
        fuel = clean_text(safe_cell(row, 2))
        header = clean_text(safe_cell(row, 3))
        if fuel == "Source:" or fuel == "Notes:":
            break
        if not fuel and not header:
            continue
        header_lower = header.lower()
        if not fuel and "per mmbtu" in header_lower:
            if "short ton" in header_lower:
                current_unit = "short ton"
            elif "scf" in header_lower:
                current_unit = "scf"
            elif "gallon" in header_lower:
                current_unit = "gallon"
            else:
                current_unit = ""
            continue
        numeric_cells = [clean_number(safe_cell(row, idx)) for idx in range(3, 10)]
        if fuel and all(value is None for value in numeric_cells):
            current_category = fuel
            continue
        if fuel.lower() == "fuel type" or not fuel or not current_category:
            continue

        stationary = mapping.get(fuel.lower())
        if not stationary:
            raise KeyError(f"Missing stationary mapping for fuel: {fuel}")
        est, da0, da1, da2, da3 = stationary

        co2_mmbtu = clean_number(safe_cell(row, 4))
        ch4_mmbtu = clean_number(safe_cell(row, 5))
        n2o_mmbtu = clean_number(safe_cell(row, 6))
        co2_unit = clean_number(safe_cell(row, 7))
        ch4_unit = clean_number(safe_cell(row, 8))
        n2o_unit = clean_number(safe_cell(row, 9))

        rows_out.append(
            make_row(
                row_id=build_id(1, 1, fuel, "mmBtu"),
                scope="Scope 1",
                level1="Fuels",
                level2=current_category,
                level3=fuel,
                level4="",
                column_text="",
                uom_simple="mmBtu",
                factor=co2e_from_kg_g(co2_mmbtu, ch4_mmbtu, n2o_mmbtu),
                activity_name=fuel,
                est=est,
                da_levels=(da0, da1, da2, da3),
                fuel_combustion_lifecycle="TTW",
                heating_value_type="HHV",
            )
        )

        if co2_unit is not None and current_unit:
            rows_out.append(
                make_row(
                    row_id=build_id(1, 1, fuel, current_unit),
                    scope="Scope 1",
                    level1="Fuels",
                    level2=current_category,
                    level3=fuel,
                    level4="",
                    column_text="",
                    uom_simple=current_unit,
                    factor=co2e_from_kg_g(co2_unit, ch4_unit, n2o_unit),
                    activity_name=fuel,
                    est=est,
                    da_levels=(da0, da1, da2, da3),
                    fuel_combustion_lifecycle="TTW",
                    heating_value_type="HHV",
                )
            )
    return rows_out


def parse_table2_rows(table_rows: list[list[str]]) -> list[dict[str, str]]:
    rows_out: list[dict[str, str]] = []
    for row in table_rows:
        fuel = clean_text(safe_cell(row, 2))
        if fuel in {"Source:", "Notes:"}:
            break
        if fuel.lower() == "fuel type" or not fuel:
            continue
        co2 = clean_number(safe_cell(row, 3))
        unit = clean_text(safe_cell(row, 4))
        if co2 is None or not unit:
            continue
        est, da0, da1, da2, da3 = MOBILE_FUEL_MAP[fuel.lower()]
        rows_out.append(
            make_row(
                row_id=build_id(1, 2, fuel, unit),
                scope="Scope 1",
                level1="Mobile Combustion",
                level2=fuel,
                level3="",
                level4="",
                column_text="",
                uom_simple=unit,
                factor=co2,
                activity_name=fuel,
                est=est,
                da_levels=(da0, da1, da2, da3),
                fuel_combustion_lifecycle="TTW",
                heating_value_type="HHV",
            )
        )
    return rows_out


def parse_table3_rows(table_rows: list[list[str]]) -> list[dict[str, str]]:
    rows_out: list[dict[str, str]] = []
    current_vehicle = ""
    current_vehicle_base = ""
    for row in table_rows:
        vehicle = clean_text(safe_cell(row, 2))
        year = clean_text(safe_cell(row, 3))
        if vehicle in {"Source:", "Notes:"}:
            break
        if vehicle.lower() == "vehicle type":
            continue
        if vehicle:
            if vehicle.startswith("(") and current_vehicle_base:
                current_vehicle = f"{current_vehicle_base} {vehicle}"
            else:
                current_vehicle = vehicle
                current_vehicle_base = vehicle
        if not current_vehicle or not year:
            continue
        ch4 = clean_number(safe_cell(row, 4))
        n2o = clean_number(safe_cell(row, 5))
        if ch4 is None and n2o is None:
            continue
        est, da0, da1, da2, da3 = MOBILE_FUEL_MAP["motor gasoline"]
        rows_out.append(
            make_row(
                row_id=build_id(1, 3, f"{current_vehicle}_{year}", "vehicle-mile"),
                scope="Scope 1",
                level1="Mobile Combustion",
                level2=current_vehicle,
                level3=year,
                level4="",
                column_text="",
                uom_simple="vehicle-mile",
                factor=co2e_from_kg_g(None, ch4, n2o),
                activity_name=current_vehicle,
                est=est,
                da_levels=(da0, da1, da2, da3),
                fuel_combustion_lifecycle="TTW",
                vehicle_type=MOBILE_VEHICLE_TYPE_MAP.get(current_vehicle.lower(), ""),
                heating_value_type="HHV",
            )
        )
    return rows_out


def parse_table4_rows(table_rows: list[list[str]]) -> list[dict[str, str]]:
    rows_out: list[dict[str, str]] = []
    current_vehicle = ""
    current_fuel = ""
    for row in table_rows:
        vehicle = clean_text(safe_cell(row, 2))
        fuel = clean_text(safe_cell(row, 3))
        year = clean_text(safe_cell(row, 4))
        if vehicle in {"Source:", "Notes:"}:
            break
        if vehicle.lower() == "vehicle type":
            continue
        if vehicle:
            current_vehicle = strip_trailing_footnote(vehicle)
        if fuel:
            current_fuel = fuel
        if not current_vehicle or not current_fuel:
            continue
        ch4 = clean_number(safe_cell(row, 5))
        n2o = clean_number(safe_cell(row, 6))
        if ch4 is None and n2o is None:
            continue
        est, da0, da1, da2, da3 = MOBILE_FUEL_MAP[current_fuel.lower()]
        level3 = current_fuel if not year else f"{current_fuel} - {year}"
        identifier = f"{current_vehicle}_{current_fuel}_{year or 'all'}"
        rows_out.append(
            make_row(
                row_id=build_id(1, 4, identifier, "vehicle-mile"),
                scope="Scope 1",
                level1="Mobile Combustion",
                level2=current_vehicle,
                level3=level3,
                level4="",
                column_text="",
                uom_simple="vehicle-mile",
                factor=co2e_from_kg_g(None, ch4, n2o),
                activity_name=current_vehicle,
                est=est,
                da_levels=(da0, da1, da2, da3),
                fuel_combustion_lifecycle="TTW",
                vehicle_type=MOBILE_VEHICLE_TYPE_MAP.get(current_vehicle.lower(), ""),
                heating_value_type="HHV",
            )
        )
    return rows_out


def parse_table5_rows(table_rows: list[list[str]]) -> list[dict[str, str]]:
    rows_out: list[dict[str, str]] = []
    current_vehicle = ""
    for row in table_rows:
        vehicle = clean_text(safe_cell(row, 2))
        fuel = clean_text(safe_cell(row, 3))
        if vehicle in {"Source:", "Notes:"}:
            break
        if vehicle.lower() == "vehicle type":
            continue
        if vehicle:
            current_vehicle = strip_trailing_footnote(vehicle)
        if not current_vehicle or not fuel:
            continue
        if current_vehicle.lower() not in VERTEX_TABLE5_VEHICLES:
            continue
        ch4 = clean_number(safe_cell(row, 4))
        n2o = clean_number(safe_cell(row, 5))
        if ch4 is None and n2o is None:
            continue
        est, da0, da1, da2, da3 = MOBILE_FUEL_MAP[fuel.lower()]
        rows_out.append(
            make_row(
                row_id=build_id(1, 5, f"{current_vehicle}_{fuel}", "gallon"),
                scope="Scope 1",
                level1="Mobile Combustion",
                level2=current_vehicle,
                level3=fuel,
                level4="",
                column_text="",
                uom_simple="gallon",
                factor=co2e_from_kg_g(None, ch4, n2o),
                activity_name=current_vehicle,
                est=est,
                da_levels=(da0, da1, da2, da3),
                fuel_combustion_lifecycle="TTW",
                vehicle_type=MOBILE_VEHICLE_TYPE_MAP.get(current_vehicle.lower(), ""),
                heating_value_type="HHV",
            )
        )
    return rows_out


def parse_table6_rows(table_rows: list[list[str]]) -> list[dict[str, str]]:
    rows_out: list[dict[str, str]] = []
    for row in table_rows:
        acronym = clean_text(safe_cell(row, 2))
        name = clean_text(safe_cell(row, 3))
        if acronym in {"Source:", "Notes:"}:
            break
        if acronym.lower() == "egrid subregion acronym" or not acronym or not name:
            continue
        co2 = clean_number(safe_cell(row, 4))
        ch4 = clean_number(safe_cell(row, 5))
        n2o = clean_number(safe_cell(row, 6))
        if co2 is None and ch4 is None and n2o is None:
            continue
        label = f"{acronym} - {name}"
        rows_out.append(
            make_row(
                row_id=build_id(2, 6, acronym, "MWh"),
                scope="Scope 2",
                level1="Electricity",
                level2="eGRID Subregion",
                level3=label,
                level4="",
                column_text="",
                uom_simple="MWh",
                factor=co2e_from_lb(co2, ch4, n2o),
                activity_name=f"Electricity - {acronym}",
                est="OffSitePurchasedPower_ElectricPower",
                da_levels=("OffSitePurchasedPower", "ElectricPower", "", ""),
                lifecycle_coverage_profile="StandardOnly",
            )
        )
    return rows_out


def parse_table7_rows(table_rows: list[list[str]]) -> list[dict[str, str]]:
    rows_out: list[dict[str, str]] = []
    for row in table_rows:
        label = clean_text(safe_cell(row, 2))
        if label == "Notes:":
            break
        if not label or label.lower() == "steam and heat":
            co2 = clean_number(safe_cell(row, 3))
            ch4 = clean_number(safe_cell(row, 4))
            n2o = clean_number(safe_cell(row, 5))
            if label.lower() != "steam and heat" or co2 is None:
                continue
            factor = co2e_from_kg_g(co2, ch4, n2o)
            rows_out.append(
                make_row(
                    row_id=build_id(2, 7, "steam", "mmBtu"),
                    scope="Scope 2",
                    level1="Steam and Heat",
                    level2="Steam",
                    level3="",
                    level4="",
                    column_text="",
                    uom_simple="mmBtu",
                    factor=factor,
                    activity_name="Steam",
                    est="OffSitePurchasedPower_Steam",
                    da_levels=("OffSitePurchasedPower", "Steam", "", ""),
                    lifecycle_coverage_profile="StandardOnly",
                )
            )
            rows_out.append(
                make_row(
                    row_id=build_id(2, 7, "district_heating", "mmBtu"),
                    scope="Scope 2",
                    level1="Steam and Heat",
                    level2="District heating",
                    level3="",
                    level4="",
                    column_text="",
                    uom_simple="mmBtu",
                    factor=factor,
                    activity_name="District heating",
                    est="OffSitePurchasedPower_DistrictHeating",
                    da_levels=("OffSitePurchasedPower", "DistrictHeating", "", ""),
                    lifecycle_coverage_profile="StandardOnly",
                )
            )
    return rows_out


def parse_table8_rows(table_rows: list[list[str]]) -> list[dict[str, str]]:
    rows_out: list[dict[str, str]] = []
    for row in table_rows:
        vehicle = clean_text(safe_cell(row, 2))
        if vehicle in {"Source:", "Notes:"}:
            break
        if vehicle.lower() == "vehicle type" or not vehicle:
            continue
        co2 = clean_number(safe_cell(row, 3))
        ch4 = clean_number(safe_cell(row, 4))
        n2o = clean_number(safe_cell(row, 5))
        unit = clean_text(safe_cell(row, 6))
        if not unit or (co2 is None and ch4 is None and n2o is None):
            continue
        if vehicle.lower() == "medium- and heavy-duty truck" and unit == "vehicle-mile":
            continue
        est, da0, da1, da2, da3, vehicle_type = TABLE8_MODE_MAP[vehicle.lower()]
        level2 = {
            "RoadTransport": "Road Transport",
            "RailTransport": "Rail Transport",
            "MarineTransport": "Marine Transport",
            "AirTransport": "Air Transport",
        }.get(da1, da1)
        vehicle_label = strip_trailing_footnote(vehicle)
        rows_out.append(
            make_row(
                row_id=build_id(3, 8, vehicle, unit),
                scope="Scope 3",
                level1="Freight and Transportation",
                level2=level2,
                level3=vehicle_label,
                level4="",
                column_text="",
                uom_simple=unit,
                factor=co2e_from_kg_g(co2, ch4, n2o),
                activity_name=vehicle_label,
                est=est,
                da_levels=(da0, da1, da2, da3),
                fuel_combustion_lifecycle="TTW",
                vehicle_type=vehicle_type,
            )
        )
    return rows_out


def parse_table9_rows(table_rows: list[list[str]]) -> list[dict[str, str]]:
    rows_out: list[dict[str, str]] = []
    headers: list[str] = []
    for row in table_rows:
        material = clean_text(safe_cell(row, 2))
        if material == "Source:":
            break
        if material.lower() == "material":
            headers = [clean_text(safe_cell(row, idx)) for idx in range(3, 9)]
            continue
        if not material or not headers:
            continue
        material_category = WASTE_CATEGORY_MAP.get(material.lower(), "MixedMunicipalSolidWaste")
        for column_index, header in enumerate(headers, start=3):
            value = clean_number(safe_cell(row, column_index))
            if value is None:
                continue
            level4, disposal_route = WASTE_ROUTE_MAP[header]
            est = f"Waste_{material_category}"
            rows_out.append(
                make_row(
                    row_id=build_id(3, 9, f"{material}_{disposal_route}", "short_ton"),
                    scope="Scope 3",
                    level1="Waste",
                    level2=material_category.replace("MixedMunicipalSolidWaste", "Mixed MSW").replace("MixedRecyclables", "Mixed Recyclables").replace("ConstructionMaterialInert", "Construction Materials").replace("ElectricalItems", "Electrical Items"),
                    level3=material,
                    level4=level4,
                    column_text="",
                    uom_simple="short ton",
                    factor=value * 1000.0,
                    activity_name=material,
                    est=est,
                    da_levels=("Waste", material_category, "", ""),
                    material=material,
                    disposal_route=disposal_route,
                )
            )
    return rows_out


def parse_table10_rows(table_rows: list[list[str]]) -> list[dict[str, str]]:
    rows_out: list[dict[str, str]] = []
    for row in table_rows:
        vehicle = clean_text(safe_cell(row, 2))
        if vehicle in {"Source:", "Notes:"}:
            break
        if vehicle.lower() == "vehicle type" or not vehicle:
            continue
        co2 = clean_number(safe_cell(row, 3))
        ch4 = clean_number(safe_cell(row, 4))
        n2o = clean_number(safe_cell(row, 5))
        unit = clean_text(safe_cell(row, 6))
        if not unit or (co2 is None and ch4 is None and n2o is None):
            continue
        meta = TABLE10_MODE_MAP[vehicle.lower()]
        base_row = make_row(
            row_id=build_id(3, 10, vehicle, unit),
            scope="Scope 3",
            level1="Person Travel",
            level2=meta["level2"],
            level3=meta["level3"],
            level4=meta["level4"],
            column_text="",
            uom_simple=unit,
            factor=co2e_from_kg_g(co2, ch4, n2o),
            activity_name=meta["activity_name"],
            est=meta["est"],
            da_levels=meta["da"],
            fuel_combustion_lifecycle="TTW",
            vehicle_type=meta["vehicle_type"],
            haul_length=meta["haul_length"],
            cabin_class=meta["cabin_class"],
            vehicle_sub_type=meta["vehicle_sub_type"],
        )
        rows_out.extend(expand_person_travel_row(base_row))
    return rows_out


def parse_table11_rows(table_rows: list[list[str]]) -> list[dict[str, str]]:
    rows_out: list[dict[str, str]] = []
    for row in table_rows:
        designation = clean_text(safe_cell(row, 2))
        if designation == "Source:":
            break
        if not designation or designation.lower().startswith("industrial designation"):
            continue
        gwp = clean_number(safe_cell(row, 4))
        if gwp is None:
            continue
        key = designation.lower()
        if key in TABLE11_SPECIAL_REFRIGERANT_MAP:
            category, taxonomy_name = TABLE11_SPECIAL_REFRIGERANT_MAP[key]
        elif designation.startswith("HFC-"):
            category, taxonomy_name = "Hydrofluorocarbons", designation
        elif designation.startswith("PFC-"):
            category, taxonomy_name = "Fully fluorinated species", designation
        else:
            category, taxonomy_name = "Hydrofluorocarbons", designation
        est = f"RefrigerantsAndFugitiveGases_{category.replace(' ', '')}_{taxonomy_name}"
        rows_out.append(
            make_row(
                row_id=build_id(1, 11, designation, "kg"),
                scope="Scope 1",
                level1="Refrigerants and Fugitive Gases",
                level2=category,
                level3=designation,
                level4="",
                column_text="",
                uom_simple="kg",
                factor=gwp,
                activity_name=designation,
                est=est,
                da_levels=("Refrigerants and Fugitive Gases", category, taxonomy_name, ""),
            )
        )
    return rows_out


def parse_table12_rows(table_rows: list[list[str]], blend_lookup: dict[str, str]) -> list[dict[str, str]]:
    rows_out: list[dict[str, str]] = []
    for row in table_rows:
        ashrae = clean_text(safe_cell(row, 2))
        if ashrae == "Source:":
            break
        if not ashrae or ashrae.lower() == "ashrae #":
            continue
        gwp = clean_number(safe_cell(row, 3))
        if gwp is None:
            continue
        taxonomy_name = blend_lookup.get(ashrae.lower(), ashrae)
        est = f"RefrigerantsAndFugitiveGases_RefrigerantBlends_{taxonomy_name}"
        rows_out.append(
            make_row(
                row_id=build_id(1, 12, ashrae, "kg"),
                scope="Scope 1",
                level1="Refrigerants and Fugitive Gases",
                level2="Refrigerant Blends",
                level3=ashrae,
                level4="",
                column_text="",
                uom_simple="kg",
                factor=gwp,
                activity_name=ashrae,
                est=est,
                da_levels=("Refrigerants and Fugitive Gases", "Refrigerant Blends", taxonomy_name, ""),
            )
        )
    return rows_out


def validate_rows(rows: Iterable[dict[str, str]]) -> None:
    missing_columns = []
    for record in rows:
        for column in OUTPUT_COLUMNS:
            if column not in record:
                missing_columns.append(column)
        if missing_columns:
            break
    if missing_columns:
        raise ValueError(f"Output rows are missing columns: {missing_columns}")


def write_rows(path: Path, rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=OUTPUT_COLUMNS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    rows = load_rows(SOURCE_CSV)
    table_starts = find_table_starts(rows)
    stationary_mapping = load_stationary_mapping(STATIONARY_REFERENCE_CSV)
    blend_lookup = load_refrigerant_blend_lookup(DATA_ASSET_CSV)

    output_rows: list[dict[str, str]] = []
    output_rows.extend(parse_stationary_rows(slice_table(rows, table_starts, 1), stationary_mapping))
    output_rows.extend(parse_table5_rows(slice_table(rows, table_starts, 5)))
    output_rows.extend(parse_table7_rows(slice_table(rows, table_starts, 7)))
    output_rows.extend(parse_table8_rows(slice_table(rows, table_starts, 8)))
    output_rows.extend(parse_table9_rows(slice_table(rows, table_starts, 9)))
    output_rows.extend(parse_table10_rows(slice_table(rows, table_starts, 10)))
    output_rows.extend(parse_table12_rows(slice_table(rows, table_starts, 12), blend_lookup))

    validate_rows(output_rows)
    write_rows(OUTPUT_CSV, output_rows)
    print(f"Wrote {len(output_rows)} rows to {OUTPUT_CSV}")


if __name__ == "__main__":
    main()
