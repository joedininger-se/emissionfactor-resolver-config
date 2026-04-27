"""
add_data_asset_activity_hierarchy.py
===================================
Enrich DEFRA mapped output with platform Data Asset activity hierarchy columns.

Input (expected):
  - tools/Factor_set_mapping/DEFRA/output/defra_2025_mapped.csv

Output (written to ./output/ by default):
  - defra_2025_mapped_with_activities.csv
  - defra_2025_mapped_with_activities_report.json

Adds these columns (appended to the end):
  - da_level_0
  - da_level_1
  - da_level_2
  - da_level_3
  - decision_point__fuel_type     (populated ONLY for Freight and Person Travel rows)
  - country_normalized            (\"Global\" -> blank; normalized to Country_State.csv where possible)
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd


SCRIPT_DIR = Path(__file__).parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))
if str(SCRIPT_DIR.parent) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR.parent))

from rules.ef_name_normalization import normalize_emission_factor_name
from rules.uom_conversion import normalize_usage_uom_and_factor
from cleanup_csv_to_template import pass_person_travel

OUTPUT_DIR_DEFAULT = SCRIPT_DIR / "output"

DATA_ASSET_LIST = Path(r"c:\ef_set_mapping\reference_documentation\Copy of Data Asset list with levels.csv")
COUNTRY_STATE = Path(r"c:\ef_set_mapping\reference_documentation\Country_State.csv")
DEFRA_VEHICLE_MAPPING = Path(r"c:\ef_set_mapping\reference_documentation\DEFRA_vehicle_mapping.csv")
STATIONARY_CONDENSED = SCRIPT_DIR / "output" / "defra_2025_stationary_combustion_condensed.csv"


# ---------------------------------------------------------------------------
# Core routing
# ---------------------------------------------------------------------------

# NOTE:
# - Freight + Person Travel: hierarchy is broad; fuel is supplemental.
# - Other categories: keep detailed hierarchy; fuel supplemental left blank.
LEVEL1_TO_DA_LEVEL0: dict[str, str] = {
    # Stationary Combustion
    "Fuels": "Stationary Combustion",
    "Bioenergy": "Stationary Combustion",
    "WTT- fuels": "Stationary Combustion",
    "WTT- bioenergy": "Stationary Combustion",

    # OffSitePurchasedPower
    "UK electricity": "OffSitePurchasedPower",
    "UK electricity for EVs": "OffSitePurchasedPower",
    "UK electricity T&D for EVs": "OffSitePurchasedPower",
    "SECR kWh UK electricity for EVs": "OffSitePurchasedPower",
    "WTT- UK electricity": "OffSitePurchasedPower",
    "Managed assets- electricity": "OffSitePurchasedPower",
    # Heat/steam are purchased energy (Scope 2)
    "Heat and steam": "OffSitePurchasedPower",
    "WTT- heat and steam": "OffSitePurchasedPower",
    "Transmission and distribution": "OffSitePurchasedPower",

    # Person Travel
    "Business travel- air": "Person Travel",
    "WTT- business travel- air": "Person Travel",
    "Business travel- land": "Person Travel",
    "WTT- pass vehs & travel- land": "Person Travel",
    "Business travel- sea": "Person Travel",
    "WTT- business travel- sea": "Person Travel",
    "Passenger vehicles": "Person Travel",
    "Managed assets- vehicles": "Person Travel",
    "SECR kWh pass & delivery vehs": "Person Travel",
    "Hotel stay": "Person Travel",

    # Freight and Transportation
    "Freighting goods": "Freight and Transportation",
    "Delivery vehicles": "Freight and Transportation",
    "WTT- delivery vehs & freight": "Freight and Transportation",

    # Waste
    "Waste disposal": "Waste",

    # Refrigerants and Fugitive Gases
    "Refrigerant & other": "Refrigerants and Fugitive Gases",

    # Remapped / new roots
    "Material use": "Waste",
    "Water supply": "Water",
    "Water treatment": "Waste_Wastewater",
    "Outside of scopes": "Outside of scopes",

    # Remaining gaps
    "Homeworking": "EmployeeCommuting",
}


# ---------------------------------------------------------------------------
# Stationary Combustion mapping (DEFRA fuel name -> (da_level_1, da_level_2))
# ---------------------------------------------------------------------------

DEFRA_FUEL_TO_DA: dict[str, tuple[str, str]] = {
    # Gaseous fuels
    "Butane": ("Butane", ""),
    "CNG": ("CompressedNaturalGas", ""),
    "LNG": ("LiquefiedNaturalGas", ""),
    "LPG": ("LiquefiedPetroleumGas", ""),
    "Natural gas": ("NaturalGas", ""),
    "Natural gas (100% mineral blend)": ("NaturalGas", ""),
    "Other petroleum gas": ("RefineryGas", ""),
    "Propane": ("Propane", ""),

    # Liquid fuels
    "Aviation spirit": ("AviationGasoline", ""),
    "Aviation turbine fuel": ("Kerosene", ""),
    "Burning oil": ("Kerosene", ""),
    "Diesel (average biofuel blend)": ("Diesel", ""),
    "Diesel (100% mineral diesel)": ("Diesel", ""),
    "Fuel oil": ("FuelOil", ""),
    "Gas oil": ("GasOil", ""),
    "Lubricants": ("LubricantOil", ""),
    "Marine gas oil": ("GasOil", ""),
    "Marine fuel oil": ("FuelOil", ""),
    "Naphtha": ("Naphtha", ""),
    "Petrol (average biofuel blend)": ("Petrol", ""),
    "Petrol (100% mineral petrol)": ("Petrol", ""),
    "Processed fuel oils - residual oil": ("FuelOil", ""),
    "Processed fuel oils - distillate oil": ("GasOil", ""),
    "Refinery miscellaneous": ("RefineryGas", ""),
    "Waste oils": ("UsedOil", ""),

    # Solid fuels
    "Coal (industrial)": ("Coal", "Bituminous"),
    "Coal (electricity generation)": ("Coal", "Bituminous"),
    "Coal (domestic)": ("Coal", "Bituminous"),
    "Coal (electricity generation - home produced coal only)": ("Coal", "Bituminous"),
    "Coking coal": ("CokeMixedIndustrial", ""),
    "Petroleum coke": ("PetCoke", ""),

    # Bioenergy
    "Bioethanol": ("Biogasoline", ""),
    "Biodiesel ME": ("Biodiesel", ""),
    "Biodiesel ME (from used cooking oil)": ("Biodiesel", ""),
    "Biodiesel ME (from tallow)": ("Biodiesel", ""),
    "Biodiesel HVO": ("Biodiesel", ""),
    "Biomethane (compressed)": ("Biogas", ""),
    "Biomethane (liquified)": ("Biogas", ""),
    "Biopropane": ("BioLiquefiedPetroleumGas", ""),
    "Development diesel": ("Biodiesel", ""),
    "Development petrol": ("Biogasoline", ""),
    "Off road biodiesel": ("Biodiesel", ""),
    "Methanol (bio)": ("Biogasoline", ""),
    "Avtur (renewable)": ("Biodiesel", ""),
    "Wood logs": ("Biomass", "Wood"),
    "Wood chips": ("Biomass", "Wood"),
    "Wood pellets": ("Biomass", "Wood"),
    "Grass/straw": ("Biomass", "AgriculturalByproducts"),
    "Biogas": ("Biogas", ""),
    "Landfill gas": ("LandfillGas", ""),
}


# ---------------------------------------------------------------------------
# Person Travel mappings
# ---------------------------------------------------------------------------

HAUL_LENGTH_MAP: dict[str, str] = {
    "Domestic, to/from UK": "ShortHaul",
    "Short-haul, to/from UK": "ShortHaul",
    "Long-haul, to/from UK": "LongHaul",
    "International, to/from non-UK": "LongHaul",
}

CABIN_CLASS_MAP: dict[str, str] = {
    "Average passenger": "AveragePassenger",
    "Economy class": "Economy",
    "Premium economy class": "PremiumEconomy",
    "Business class": "Business",
    "First class": "FirstClass",
}

BUS_SUBTYPE_MAP: list[tuple[str, str]] = [
    ("coach", "IntercityBus"),
    ("intercity", "IntercityBus"),
    ("local", "LocalBus"),
]

RAIL_SUBTYPE_MAP: list[tuple[str, str]] = [
    ("national", "NationalRail"),
    ("international", "InternationalRail"),
    ("light rail", "LightRailAndTram"),
    ("tram", "LightRailAndTram"),
    ("underground", "Subway"),
    ("subway", "Subway"),
]

FERRY_PASSENGER_MAP: list[tuple[str, str]] = [
    ("foot", "Pedestrian Passenger"),
    ("pedestrian", "Pedestrian Passenger"),
    ("car", "Vehicle Passenger"),
    ("vehicle", "Vehicle Passenger"),
    ("passenger with vehicle", "Vehicle Passenger"),
]


# ---------------------------------------------------------------------------
# Waste mappings
# ---------------------------------------------------------------------------

WASTE_MATERIAL_TO_DA: dict[str, str] = {
    # Construction materials
    "Aggregates": "ConstructionMaterialInert",
    "Average construction": "ConstructionMaterialInert",
    "Asbestos": "IndustrialHazardousWaste",
    "Asphalt": "ConstructionMaterialInert",
    "Bricks": "ConstructionMaterialInert",
    "Concrete": "ConstructionMaterialInert",
    "Insulation": "ConstructionMaterialInert",
    "Metals": "Metals",
    "Mineral oil": "IndustrialHazardousWaste",
    "Plasterboard": "ConstructionMaterialInert",
    "Soils": "ConstructionMaterialInert",
    "Tyres": "MixedRecyclables",
    "Wood": "Wood",

    # Other materials
    "Books": "Paper",
    "Glass": "Glass",
    "Clothing": "MixedRecyclables",
    "Food and drink": "Organics",
    "Garden waste": "Organics",
    "Mixed MSW": "MixedMunicipalSolidWaste",
    "Electrical items - fridges and freezers": "ElectricalItems",
    "Electrical items - large": "ElectricalItems",
    "Electrical items - IT": "ElectricalItems",
    "Electrical items - small": "ElectricalItems",
    "Paper and board: board": "Cardboard",
    "Paper and board: mixed": "Paper",
    "Paper and board: paper": "Paper",
    "Plastics: average plastics": "Plastics",
    "Plastics: average plastic film": "Plastics",
    "Plastics: average plastic rigid": "Plastics",
    "Plastics: HDPE (incl. forming)": "Plastics",
    "Plastics: LDPE and LLDPE (incl. forming)": "Plastics",
    "Plastics: PET (incl. forming)": "Plastics",
    "Plastics: PP (incl. forming)": "Plastics",
    "Plastics: PS (incl. forming)": "Plastics",
    "Plastics: PVC (incl. forming)": "Plastics",
    "Metal: aluminium cans and foil (excl. forming)": "Metals",
    "Metal: mixed cans": "Metals",
    "Metal: scrap metal": "Metals",
    "Metal: steel cans": "Metals",

    # Additional DEFRA labels observed in output
    "Organic: food and drink waste": "Organics",
    "Organic: garden waste": "Organics",
    "Organic: mixed food and garden waste": "Organics",
    "WEEE - large": "ElectricalItems",
    "WEEE - mixed": "ElectricalItems",
    "WEEE - fridges and freezers": "ElectricalItems",
    "WEEE - small": "ElectricalItems",
    "Batteries": "IndustrialHazardousWaste",
    "Household residual waste": "MixedMunicipalSolidWaste",
    "Commercial and industrial waste": "MixedMunicipalSolidWaste",
}

DISPOSAL_ROUTE_CANONICAL: dict[str, str] = {
    # DEFRA Column Text -> canonical used in mapped file's Disposal Route column
    "Re-use": "Reuse",
    "Open-loop": "Open-loop recycling",
    "Closed-loop": "Closed-loop recycling",
    "Incineration with Energy Recovery": "Incineration",
    "Anaerobic digestion": "Anaerobic Digestion",
}

DISPOSAL_ROUTE_TO_DA: dict[str, str] = {
    "Landfill": "Landfill",
    "Open-loop recycling": "Recycled",
    "Closed-loop recycling": "Recycled",
    "Incineration": "Incinerated",
    "Composting": "Composted",
    "Anaerobic Digestion": "AnaerobicDigestion",
    "Reuse": "Recycled",
    "Recycling": "Recycled",
}


# ---------------------------------------------------------------------------
# Fuel supplemental column (transport only)
# ---------------------------------------------------------------------------

FUEL_TYPE_VALUES = {
    "Diesel",
    "Petrol",
    "CNG",
    "LPG",
    "Hybrid",
    "Plug-in Hybrid Electric Vehicle",
    "Battery Electric Vehicle",
    "Unknown",
}


def normalize_fuel_type(value: str) -> str:
    v = (value or "").strip()
    if not v or v == "N/A":
        return ""
    if v == "Plug-in Hybrid Electric Vehicle":
        return "PHEV"
    if v == "Battery Electric Vehicle":
        return "BEV"
    return v


# ---------------------------------------------------------------------------
# Refrigerants
# ---------------------------------------------------------------------------

def get_refrigerant_category(level2: str, gas_name: str) -> str:
    lvl2 = (level2 or "").strip()
    name = (gas_name or "").strip()
    if lvl2.lower() == "blends":
        return "Refrigerant Blends"

    if name in {"Carbon dioxide", "Methane", "Nitrous oxide"}:
        return "Major Greenhouse Gases"
    if name.startswith(("HFC-", "HFO-")):
        return "Hydrofluorocarbons"
    if name.startswith(("CFC-",)):
        return "Chlorofluorocarbons"
    if name.startswith(("HCFC-", "HCFO-")):
        return "Hydrofluorochlorocarbons"
    if name.startswith(("PFC-", "Perfluoro")):
        return "Fully fluorinated species"
    if name in {"Sulphur hexafluoride", "SF6", "Sulfur hexafluoride"}:
        return "Fully fluorinated species"

    # Many blend rows use manufacturer labels, underscores, etc.
    if "_R-" in name or name.startswith("R-") or "R-" in name:
        return "Refrigerant Blends"

    return "Miscellaneous compounds"


# ---------------------------------------------------------------------------
# Country normalization
# ---------------------------------------------------------------------------

COUNTRY_NORMALIZATION: dict[str, str] = {
    "Global": "",
    "UK": "United Kingdom",
    "UK (London)": "United Kingdom",
    "Hong Kong, China": "China",
    "Macau, China": "China",
    "Taiwan, China": "Taiwan (Chinese Taipei)",
    "Korea": "South Korea",
    "Russian Federation": "Russia",
    "United States": "USA",
    "Turkey": "Turkiye",
    "Fiji": "Fiji Islands",
}


def load_country_names(country_state_path: Path) -> set[str]:
    if not country_state_path.exists():
        return set()
    df = pd.read_csv(country_state_path, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    df.columns = [c.strip() for c in df.columns]
    if "Country_Name" not in df.columns:
        return set()
    return set(df["Country_Name"].astype(str).str.strip().tolist())


def normalize_country(raw_country: str, valid_country_names: set[str]) -> str:
    c = (raw_country or "").strip()
    if not c or c == "N/A":
        return ""
    if c in COUNTRY_NORMALIZATION:
        return COUNTRY_NORMALIZATION[c]
    # Only accept direct matches to canonical country list
    if c in valid_country_names:
        return c
    return c  # keep original; will be flagged in report if desired


# ---------------------------------------------------------------------------
# Vehicle mapping (Car/Motorcycle segmentation -> RA+ vehicle type)
# ---------------------------------------------------------------------------

def load_defra_vehicle_mapping(path: Path) -> dict[tuple[str, str], str]:
    """
    Reads reference_documentation/DEFRA_vehicle_mapping.csv
    Expected columns: Transportation Type, Vehicle type, RA+ vehicle type
    """
    if not path.exists():
        return {}
    df = pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    df.columns = [c.strip() for c in df.columns]
    # The file has a header with many empty columns; use positional columns
    # Column 1 = Transportation Type, Column 2 = Vehicle type, Column 0 = RA+ vehicle type
    mapping: dict[tuple[str, str], str] = {}
    for _, r in df.iterrows():
        ra_plus = str(r.iloc[0]).strip()
        transport = str(r.iloc[1]).strip()
        vehicle = str(r.iloc[2]).strip()
        if not transport:
            continue
        mapping[(transport, vehicle)] = ra_plus if ra_plus else "Other"
    return mapping


def _match_by_contains(value: str, mapping: list[tuple[str, str]]) -> str:
    v = (value or "").strip().lower()
    for needle, out in mapping:
        if needle in v:
            return out
    return ""


def map_person_travel(row: pd.Series, vehicle_map: dict[tuple[str, str], str]) -> tuple[str, str, str]:
    level1 = str(row.get("Level 1", "")).strip()
    level2 = str(row.get("Level 2", "")).strip()
    level3 = str(row.get("Level 3", "")).strip()
    level4 = str(row.get("Level 4", "")).strip()
    vehicle_type = str(row.get("Vehicle Type", "")).strip()
    vehicle_subtype = str(row.get("Vehicle Sub-type", "")).strip()

    # Hotel stay
    if level1 == "Hotel stay":
        return "Hotel", "", ""

    # Air travel
    if "air" in level1.lower() or vehicle_type == "Aircraft" or level2 == "Flights":
        da2 = HAUL_LENGTH_MAP.get(level3, "")
        da3 = CABIN_CLASS_MAP.get(level4, "")
        return "Air", da2, da3

    # Sea (ferry passenger travel)
    if "sea" in level1.lower() or vehicle_type == "Ferry" or level2 == "Ferry":
        passenger_raw = level3 or vehicle_subtype
        da2 = _match_by_contains(passenger_raw, FERRY_PASSENGER_MAP) or ""
        return "Ferry", da2, ""

    # Land travel (cars/buses/rail/ferry/etc)
    if vehicle_type in {"Bus"} or level2 in {"Bus", "Coach"}:
        da2 = _match_by_contains(level3, BUS_SUBTYPE_MAP) or "LocalBus"
        return "Bus", da2, ""

    if vehicle_type in {"Rail"} or level2 in {"Rail"}:
        da2 = _match_by_contains(level3, RAIL_SUBTYPE_MAP)
        return "Rail", da2 or "", ""

    if vehicle_type in {"Ferry"} or level2 in {"Ferry"}:
        da2 = _match_by_contains(level3 or vehicle_subtype, FERRY_PASSENGER_MAP) or ""
        return "Ferry", da2, ""

    # Automobile
    # Use Vehicle Type + DEFRA Level 3 (segment) to map to RA+ vehicle type.
    transport = vehicle_type
    segment = level3
    ra_plus = vehicle_map.get((transport, segment), "")
    if not ra_plus:
        # Simple fallbacks
        if transport == "Van / LGV":
            ra_plus = "Van"
        elif transport == "HGV":
            ra_plus = "Truck"
        elif transport.lower().startswith("motor"):
            ra_plus = "Motorcycle"
        elif transport == "Taxi":
            ra_plus = "Taxi"
        elif transport == "Car":
            ra_plus = "Sedan"
        else:
            ra_plus = "Other"
    return "Automobile", ra_plus, ""


def map_freight(row: pd.Series) -> tuple[str, str, str]:
    level2 = str(row.get("Level 2", "")).strip()
    level3 = str(row.get("Level 3", "")).strip()
    vehicle_type = str(row.get("Vehicle Type", "")).strip()

    # Air freight
    if "flight" in level2.lower() or vehicle_type == "Aircraft":
        da2 = HAUL_LENGTH_MAP.get(level3, "")
        return "AirTransport", da2, ""

    # Rail freight
    if level2.lower() in {"rail", "freight rail"} or vehicle_type == "Rail":
        return "RailTransport", "", ""

    # Marine freight
    if level2.lower() in {"ship", "cargo ship", "sea tanker"} or vehicle_type in {"Ship"}:
        return "MarineTransport", "", ""

    # Default road freight (vans/HGV)
    return "RoadTransport", "", ""


def map_stationary_combustion(row: pd.Series) -> tuple[str, str, str]:
    fuel = str(row.get("Level 3", "")).strip()
    da1, da2 = DEFRA_FUEL_TO_DA.get(fuel, ("UNMATCHED_FUEL", fuel))
    return da1, da2, ""


def map_waste(row: pd.Series) -> tuple[str, str, str]:
    material = str(row.get("Level 3", "")).strip()
    da1 = WASTE_MATERIAL_TO_DA.get(material, f"UNMATCHED_MATERIAL:{material}")
    # Disposal route is decision_point_disposal_route, not EST / da_level_2
    return da1, "", ""


def map_refrigerant(row: pd.Series) -> tuple[str, str, str]:
    level2 = str(row.get("Level 2", "")).strip()
    gas = str(row.get("Level 3", "")).strip()
    category = get_refrigerant_category(level2, gas)
    return category, gas, ""


def map_offsite_purchased_power(row: pd.Series) -> tuple[str, str, str]:
    # Electricity and purchased heat/steam are modeled under OffSitePurchasedPower.
    level1 = str(row.get("Level 1", "")).strip()
    if level1 in {"Heat and steam", "WTT- heat and steam"}:
        return "DistrictHeating", "", ""
    # Default: electricity
    return "ElectricPower", "", ""


def map_water_supply(row: pd.Series) -> tuple[str, str, str]:
    return "WaterSupply", "", ""


def map_outside_of_scopes(row: pd.Series) -> tuple[str, str, str]:
    fuel = str(row.get("Level 3", "")).strip()
    da1, da2 = DEFRA_FUEL_TO_DA.get(fuel, (f"UNMATCHED_OUTSIDE_SCOPE_FUEL:{fuel}", ""))
    return da1, da2, ""


def map_material_use_as_waste(row: pd.Series) -> tuple[str, str, str]:
    material = str(row.get("Level 3", "")).strip()
    da1 = WASTE_MATERIAL_TO_DA.get(material, f"UNMATCHED_MATERIAL_USE:{material}")
    return da1, "", ""


def map_homeworking(row: pd.Series) -> tuple[str, str, str]:
    level2 = str(row.get("Level 2", "")).strip()
    subtype_map = {
        "Office Equipment": "OfficeEquipment",
        "Heating": "Heating",
        "Homeworking (office equipment + heating)": "Combined",
    }
    return "Homeworking", subtype_map.get(level2, "Combined"), ""


def enrich(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    valid_countries = load_country_names(COUNTRY_STATE)
    vehicle_map = load_defra_vehicle_mapping(DEFRA_VEHICLE_MAPPING)

    # Coverage report
    report: dict = {
        "row_count": int(len(df)),
        "unmatched": {
            "level1": {},
            "stationary_fuel": {},
            "waste_material": {},
            "waste_route": {},
            "countries_unrecognized": {},
        },
        "counts": {},
    }

    est_list: list[str] = []
    da0_list: list[str] = []
    da1_list: list[str] = []
    da2_list: list[str] = []
    da3_list: list[str] = []
    fuel_list: list[str] = []
    country_norm_list: list[str] = []

    for _, row in df.iterrows():
        level1 = str(row.get("Level 1", "")).strip()
        da0 = LEVEL1_TO_DA_LEVEL0.get(level1, f"UNMATCHED:{level1}")

        da1 = ""
        da2 = ""
        da3 = ""

        # Country normalization for all rows
        raw_country = str(row.get("Country", "")).strip()
        country_norm = normalize_country(raw_country, valid_countries)
        if raw_country and raw_country not in {"N/A", "Global"} and country_norm == raw_country and raw_country not in valid_countries:
            report["unmatched"]["countries_unrecognized"][raw_country] = (
                report["unmatched"]["countries_unrecognized"].get(raw_country, 0) + 1
            )

        # Fuel supplemental only for Freight and Person Travel.
        # In DEFRA mapped output, fuel is typically in Column Text (Diesel/Petrol/etc) with Level 4 blank.
        fuel_type = ""
        level4_raw = str(row.get("Level 4", "")).strip()
        col_text_raw = str(row.get("Column Text", "")).strip()
        fuel_candidate = ""
        # Only accept known DEFRA fuel labels (avoid treating cabin class etc. as fuel)
        if level4_raw in FUEL_TYPE_VALUES:
            fuel_candidate = normalize_fuel_type(level4_raw)
        elif col_text_raw in FUEL_TYPE_VALUES:
            fuel_candidate = normalize_fuel_type(col_text_raw)

        if da0 == "Stationary Combustion":
            da1, da2, da3 = map_stationary_combustion(row)
            if da1 == "UNMATCHED_FUEL":
                report["unmatched"]["stationary_fuel"][da2] = report["unmatched"]["stationary_fuel"].get(da2, 0) + 1

        elif da0 == "OffSitePurchasedPower":
            da1, da2, da3 = map_offsite_purchased_power(row)

        elif da0 == "Water":
            da1, da2, da3 = map_water_supply(row)

        elif da0 == "Waste_Wastewater":
            da1, da2, da3 = "", "", ""

        elif da0 == "Person Travel":
            da1, da2, da3 = map_person_travel(row, vehicle_map)
            fuel_type = fuel_candidate

        elif da0 == "Freight and Transportation":
            da1, da2, da3 = map_freight(row)
            fuel_type = fuel_candidate

        elif da0 == "Waste":
            if str(row.get("Level 1", "")).strip() == "Material use":
                da1, da2, da3 = map_material_use_as_waste(row)
            else:
                da1, da2, da3 = map_waste(row)
            if da1.startswith("UNMATCHED_MATERIAL:"):
                report["unmatched"]["waste_material"][da1] = report["unmatched"]["waste_material"].get(da1, 0) + 1

        elif da0 == "EmployeeCommuting":
            da1, da2, da3 = map_homeworking(row)

        elif da0 == "Refrigerants and Fugitive Gases":
            da1, da2, da3 = map_refrigerant(row)

        elif da0 == "Outside of scopes":
            da1, da2, da3 = map_outside_of_scopes(row)

        else:
            # Gap or unmatched
            if da0.startswith("UNMATCHED:"):
                report["unmatched"]["level1"][level1] = report["unmatched"]["level1"].get(level1, 0) + 1

        da0_list.append(da0)
        da1_list.append(da1)
        da2_list.append(da2)
        da3_list.append(da3)
        fuel_list.append(fuel_type)
        country_norm_list.append(country_norm)

        # EST uses underscore delimiter and no spaces (e.g. PersonTravel_Air_LongHaul_Economy)
        if not da0 or da0.startswith("N/A") or da0.startswith("UNMATCHED"):
            est = ""
        else:
            parts = [p.replace(" ", "") for p in [da0, da1, da2, da3] if str(p).strip()]
            est = "_".join(parts) if parts else ""
        est_list.append(est)

    out = df.copy()
    out["EST"] = est_list
    out["da_level_0"] = da0_list
    out["da_level_1"] = da1_list
    out["da_level_2"] = da2_list
    out["da_level_3"] = da3_list
    out["decision_point__fuel_type"] = fuel_list
    out["country_normalized"] = country_norm_list
    out["Emission Factor Name"] = out.apply(
        lambda row: normalize_emission_factor_name(row, str(row.get("Platform Name", "")).strip()),
        axis=1,
    )

    converted_uoms: list[str] = []
    converted_factors: list[str] = []
    for _, row in out.iterrows():
        usage_uom, factor = normalize_usage_uom_and_factor(
            str(row.get("Usage UOM", "")).strip(),
            str(row.get("GHG Conversion Factor 2025", "")).strip(),
            fuel_name=str(row.get("Level 3", "")).strip(),
            level_1=str(row.get("Level 1", "")).strip(),
        )
        converted_uoms.append(usage_uom)
        converted_factors.append(factor)

    out["Usage UOM API"] = converted_uoms
    out["GHG Conversion Factor 2025 API"] = converted_factors

    # Counts
    report["counts"]["da_level_0"] = out["da_level_0"].value_counts().to_dict()
    report["counts"]["da_level_0__da_level_1_top"] = {
        f"{da0} | {da1}": count
        for (da0, da1), count in (
            out.groupby(["da_level_0", "da_level_1"]).size().sort_values(ascending=False).head(50).to_dict().items()
        )
    }

    return out, report


def _load_csv_with_fallbacks(path: Path) -> pd.DataFrame:
    for encoding in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            df = pd.read_csv(path, dtype=str, keep_default_na=False, encoding=encoding)
            df.columns = [c.strip() for c in df.columns]
            return df
        except UnicodeDecodeError:
            continue
    raise ValueError(f"Could not decode {path} with utf-8-sig, cp1252, or latin-1")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Enrich DEFRA mapped CSV with Data Asset activity hierarchy columns."
    )
    parser.add_argument(
        "--input",
        default=str(SCRIPT_DIR / "output" / "defra_2025_mapped.csv"),
        help="Path to defra_2025_mapped.csv (default: tools/Factor_set_mapping/DEFRA/output/defra_2025_mapped.csv)",
    )
    parser.add_argument(
        "--output-dir",
        default=str(OUTPUT_DIR_DEFAULT),
        help="Output directory (default: tools/Factor_set_mapping/DEFRA/output/)",
    )
    args = parser.parse_args()

    input_path = Path(args.input)
    if not input_path.exists():
        print(f"ERROR: Input file not found: {input_path}", file=sys.stderr)
        sys.exit(1)

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    print("\n=== DEFRA Activity Hierarchy Enricher ===")
    print(f"Input : {input_path}")
    print(f"Output: {output_dir}")

    df = _load_csv_with_fallbacks(input_path)
    print(f"Loaded {len(df):,} rows")

    enriched, report = enrich(df)

    out_csv = output_dir / "defra_2025_mapped_with_activities.csv"
    enriched.to_csv(out_csv, index=False, encoding="utf-8-sig")
    pass_person_travel(out_csv, dry_run=False, no_backup=True)
    print(f"Written: {out_csv} ({len(enriched):,} rows)")

    report_path = output_dir / "defra_2025_mapped_with_activities_report.json"
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    print(f"Written: {report_path}")

    # Quick validation output
    blank_da0 = int((enriched["da_level_0"].astype(str).str.strip() == "").sum())
    if blank_da0:
        print(f"WARNING: {blank_da0} rows have blank da_level_0")
    else:
        print("OK: da_level_0 populated for all rows.")

    print("Done.")


if __name__ == "__main__":
    main()

