#!/usr/bin/env python3
"""
RA Classic to RA+ EST Mapping Config Converter.

Reads the RA Classic EST Mapping Config CSV (row 1 = grouping, row 2 = header),
corrects Derived EST against platform taxonomy, renames/splits decision points,
and writes *_RAPlus.csv plus a validation summary to stdout.
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Optional

# Column indices (0-based) — duplicate headers require positional access
COL = {
    "datastream": 0,
    "category": 1,
    "activity_type": 2,
    "is_hazardous": 3,
    "da_ignore": 4,
    "data_asset_name": 5,
    "measure": 6,
    "scope": 7,
    "s3_category": 8,
    "subcategory": 9,
    "derived_est": 10,
    "lifecycle_stage": 11,
    "is_hazardous_2": 12,
    "calculation_source": 13,
    "haul_length": 14,
    "cabin_class": 15,
    "fuel_type_src": 16,
    "is_renewable": 17,
    "vehicle_type_src": 18,
    "energy_attr": 19,
}

NOT_IN_SCOPE = "Not in scope for now"

NO_ACTIVITY_CATEGORIES = {
    "Process Emissions",
    "Purchased Goods and Services",
    "Capital Goods",
    "Use of Sold Products",
    "Downstream Leased Assets",
    "Upstream Leased Assets",
    "Franchises",
    "Other",
}

OUT_OF_SCOPE_CATEGORIES = {"Biogenic", "Water Withdrawls"}

CATEGORY_TO_LEVEL0 = {
    "Stationary Fuel Combustion": "StationaryCombustion",
    "On-site Energy Generation": "OnSiteEnergyGeneration",
    "Mobile Fuel Combustion": "MobileCombustion",
    "OffSitePurchasedPower": "OffSitePurchasedPower",
    "Business Travel": "BusinessTravel",
    "Employee Commuting": "EmployeeCommuting",
    "Kyoto Protocol Gases": "RefrigerantsandFugitiveGases",
    "non-Kyoto Protocol Gases": "RefrigerantsandFugitiveGases",
    "Fugitive Emissions": "RefrigerantsandFugitiveGases",
    "Refrigerants": "RefrigerantsandFugitiveGases",
    "Upstream Transportation and Distribution": "FreightandTransportation",
    "Downstream Transportation and Distribution": "FreightandTransportation",
    "Waste Generated in Operations": "Waste",
    "Water Discharges": "Waste",
    "End-of-Life Treatment of Sold Products": "Waste",
    "Fuel- and Energy-Related Activities Not Included in Scope 1 or Scope 2": "FERA",
}

ENERGY_DATA_ASSETS = {
    "ElectricPower",
    "DistrictCooling",
    "DistrictHeating",
    "Steam",
    "ChilledWater",
}

CABIN_CLASSES = {
    "AveragePassenger",
    "Business",
    "Economy",
    "FirstClass",
    "PremiumEconomy",
}

VEHICLE_SUB_TYPES_RAW = {
    "Sedan",
    "Truck",
    "Motorcycle",
    "Taxi",
    "Subway",
    "National Rail",
    "International Rail",
    "Local Bus",
    "Pedestrian Ferry",
    "Minivan",
    "Moped",
    "Other",
    "Scooter",
    "Van",
    "IntercityBus",
}

BIOMASS_COMPOUNDS = {
    "BiomassWood": ("Biomass", "Wood"),
    "BiomassAgriculturalByproducts": ("Biomass", "AgriculturalByproducts"),
    "BiomassPaper": ("Biomass", "Paper"),
    "BiomassPeat": ("Biomass", "Peat"),
    "BiomassWastewaterResiduals": ("Biomass", "WastewaterResiduals"),
}

COAL_COMPOUNDS = {
    "CoalAnthracite": ("Coal", "Anthracite"),
    "CoalBituminous": ("Coal", "Bituminous"),
    "CoalLignite": ("Coal", "Lignite"),
    "CoalSubBituminous": ("Coal", "SubBituminous"),
}


def clean(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def compact_segment(s: str) -> str:
    """Remove internal spaces for EST segments (taxonomy / platform rule: no spaces in EST)."""
    return "".join(s.split())


def norm_key(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", s.lower())


# Paths accepted by RA+ but missing from some taxonomy exports
EXTRA_VALID_EST = frozenset({"OffSitePurchasedPower_OffsiteRenewables"})

# Manual norm_key -> full EST (gases where source naming does not match taxonomy tokens)
REFRIGERANT_MANUAL_BY_NORM: dict[str, str] = {
    "sf6": "RefrigerantsandFugitiveGases_Fullyfluorinatedspecies_Sulfurhexafluoride",
    "nf3": "RefrigerantsandFugitiveGases_Fullyfluorinatedspecies_Nitrogentrifluoride",
    "pfc318": "RefrigerantsandFugitiveGases_Fullyfluorinatedspecies_PFC-C-318",
    "pfcc318": "RefrigerantsandFugitiveGases_Fullyfluorinatedspecies_PFC-C-318",
    "hc290": "RefrigerantsandFugitiveGases_Miscellaneouscompounds_Propane",
    "hc290a": "RefrigerantsandFugitiveGases_Miscellaneouscompounds_Propane",
    "cfc502": "RefrigerantsandFugitiveGases_RefrigerantBlends_NARM-502",
    "hcfc502": "RefrigerantsandFugitiveGases_RefrigerantBlends_NARM-502",
    "hcfc502a": "RefrigerantsandFugitiveGases_RefrigerantBlends_NARM-502",
    "hcfc1234ze": "RefrigerantsandFugitiveGases_Hydrofluorocarbons_HFO-1234ze(E)",
    "hfo1233zd": "RefrigerantsandFugitiveGases_Hydrofluorochlorocarbons_HCFO-1233zd(E)",
    "hfo1233zde": "RefrigerantsandFugitiveGases_Hydrofluorochlorocarbons_HCFO-1233zd(E)",
    "hfo1234ze": "RefrigerantsandFugitiveGases_Hydrofluorocarbons_HFO-1234ze(E)",
    "hfc227": "RefrigerantsandFugitiveGases_Hydrofluorocarbons_HFC-227ea",
    "hfc122": "RefrigerantsandFugitiveGases_Hydrofluorochlorocarbons_HCFC-122",
    "hfc13b1": "RefrigerantsandFugitiveGases_Bromocarbons,hydrobromocarbonsandhalons_Halon-1301",
    "hfo1336mzz": "RefrigerantsandFugitiveGases_Hydrofluorocarbons_HFO-1336mzz(E)",
    "hfc453a": "RefrigerantsandFugitiveGases_RefrigerantBlends_OpteonXP-10_R-513A",
    "hfc514a": "RefrigerantsandFugitiveGases_RefrigerantBlends_SolsticeN-13_R-450A",
    "hfo514a": "RefrigerantsandFugitiveGases_RefrigerantBlends_SolsticeN-13_R-450A",
}


def load_taxonomy(taxonomy_path: Path) -> tuple[set[str], dict[str, str], dict[str, list[str]]]:
    """
    Returns:
      valid_est: set of canonical EST strings
      refrigerant_by_norm: normalized gas/blend name -> full EST
      level0_to_level1s: level0 -> sorted list of level1 names (for WTT lookup)
    """
    valid_est: set[str] = set()
    refrigerant_by_norm: dict[str, str] = {}
    level0_to_level1s: dict[str, set[str]] = defaultdict(set)

    with taxonomy_path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            l0 = clean(row.get("Level 0", ""))
            l1 = clean(row.get("Level 1", ""))
            l2 = clean(row.get("Level 2", ""))
            l3 = clean(row.get("Level 3", ""))
            if not l0:
                continue
            parts: list[str] = [compact_segment(l0)]
            if l1:
                parts.append(compact_segment(l1))
            if l2:
                parts.append(compact_segment(l2))
            if l3:
                parts.append(compact_segment(l3))
            est = "_".join(parts)
            valid_est.add(est)

            if l0 == "RefrigerantsandFugitiveGases":
                # Index terminal segment(s) for lookup
                for term in (l3, l2, l1):
                    if term and term != "Refrigerant Blends":
                        nk = norm_key(term)
                        if nk and nk not in refrigerant_by_norm:
                            refrigerant_by_norm[nk] = est
                        for piece in re.split(r"[/,;]", term):
                            pk = norm_key(piece)
                            if len(pk) >= 3 and pk not in refrigerant_by_norm:
                                refrigerant_by_norm[pk] = est
                        break

            if l1:
                level0_to_level1s[l0].add(compact_segment(l1))

    valid_est |= set(EXTRA_VALID_EST)
    for nk, est in REFRIGERANT_MANUAL_BY_NORM.items():
        refrigerant_by_norm[nk] = est
        valid_est.add(est)
    return valid_est, refrigerant_by_norm, {k: sorted(v) for k, v in level0_to_level1s.items()}


def row_has_not_in_scope(cells: list[str]) -> bool:
    return any(clean(c) == NOT_IN_SCOPE for c in cells)


def is_no_activity_row(category: str, activity: str, da: str) -> bool:
    cat = clean(category)
    if cat in NO_ACTIVITY_CATEGORIES:
        return True
    if cat == "Investments" or cat.strip() == "Investments":
        return True
    if clean(activity) == "No Activity Type - only emissions" and clean(da) == "CalculatedEmissions":
        return True
    return False


def split_lifecycle_decisions(
    category: str, lifecycle: str, data_asset: str
) -> tuple[str, str]:
    """Returns (fuel_combustion_lifecycle, lifecycle_coverage_profile)."""
    ls = clean(lifecycle)
    cat = clean(category)
    da = clean(data_asset)
    fer = "Fuel- and Energy-Related Activities Not Included in Scope 1 or Scope 2"

    fcl = ""
    lcp = ""

    if ls == NOT_IN_SCOPE:
        return "", ""

    if cat in {
        "Stationary Fuel Combustion",
        "Mobile Fuel Combustion",
        "On-site Energy Generation",
        "Upstream Transportation and Distribution",
        "Downstream Transportation and Distribution",
    }:
        if ls == "Standard":
            fcl = "TTW"
        elif ls == "WTT":
            fcl = "WTT"

    if cat == fer and ls == "WTT":
        if da in ENERGY_DATA_ASSETS:
            lcp = "WTT"
        else:
            fcl = "WTT"

    if cat == fer and ls == "T&D Loss":
        lcp = "TDLoss"

    if cat == "OffSitePurchasedPower":
        if ls == "Standard":
            lcp = "Standard"
        elif ls == "T&D Loss":
            lcp = "TDLoss"

    return fcl, lcp


def split_cabin_and_sub_type(cabin: str, subcategory: str, category: str) -> tuple[str, str]:
    c = clean(cabin)
    sc = clean(subcategory)
    cat = clean(category)
    travel_cats = {"Business Travel", "Employee Commuting"}

    def normalize_sub(s: str) -> str:
        m = {
            "National Rail": "NationalRail",
            "International Rail": "InternationalRail",
            "Local Bus": "LocalBus",
            "Pedestrian Ferry": "Pedestrian Passenger",
        }
        return m.get(s, s)

    d_cabin = ""
    d_sub = ""

    if c == NOT_IN_SCOPE:
        c = ""
    if c in CABIN_CLASSES:
        d_cabin = c
    elif c in VEHICLE_SUB_TYPES_RAW or c in {
        "National Rail",
        "International Rail",
        "Local Bus",
        "Pedestrian Ferry",
    }:
        d_sub = normalize_sub(c)

    if cat in travel_cats and not d_sub and sc:
        if sc in CABIN_CLASSES:
            if not d_cabin:
                d_cabin = sc
        elif sc in VEHICLE_SUB_TYPES_RAW or sc in {
            "National Rail",
            "International Rail",
            "Local Bus",
            "Pedestrian Ferry",
        }:
            d_sub = normalize_sub(sc)

    return d_cabin, d_sub


def map_fuel_type(src: str) -> str:
    m = {
        "Battery Electric Vehicle": "BEV",
        "BatteryElectricVehicle": "BEV",
        "CNG": "CNG",
        "Diesel": "Diesel",
        "Hybrid": "Hybrid",
        "Jet Fuel A1": "JetFuelA1",
        "LPG": "LPG",
        "Petrol": "Petrol",
        "Unknown": "Unknown",
    }
    s = clean(src)
    return m.get(s, "")


def map_energy_attr(src: str) -> str:
    m = {
        "Energy Attribute Credit": "EnergyAttributeCredit",
        "Guarantee of Origin": "GuaranteeOfOrigin",
        "Unknown": "Unknown",
    }
    return m.get(clean(src), "")


def map_haul_length(src: str) -> str:
    s = clean(src)
    if s == NOT_IN_SCOPE:
        return ""
    allowed = {"Domestic", "International", "LongHaul", "MediumHaul", "ShortHaul"}
    return s if s in allowed else ""


def map_scope2_methodology(measure: str) -> str:
    s = clean(measure)
    if s == "Emissions - Location-Based":
        return "Location-based"
    if s == "Emissions - Market-Based":
        return "Market-based"
    return ""


def disposal_route_from_measure(category: str, measure: str) -> str:
    cat = clean(category)
    if cat not in {
        "Waste Generated in Operations",
        "Water Discharges",
        "End-of-Life Treatment of Sold Products",
    }:
        return ""
    m = clean(measure)
    dr = {
        "Usage - Landfill": "Landfill",
        "Usage - Recycled": "Open-loop recycling",
        "Usage - Incinerated": "Incineration",
        "Usage - WasteToEnergy": "WasteToEnergy",
        "Usage - WastewaterTreatment": "WastewaterTreatment",
        "Usage - AnaerobicDigestion": "AnaerobicDigestion",
        "Usage - Composted": "Composting",
        "Usage - Reuse": "Reuse",
    }
    return dr.get(m, "")


def material_for_waste(category: str, da: str) -> str:
    cat = clean(category)
    if cat not in {
        "Waste Generated in Operations",
        "Water Discharges",
        "End-of-Life Treatment of Sold Products",
    }:
        return ""
    return clean(da)


def map_vehicle_type_col(src: str) -> str:
    s = clean(src)
    if s == "MobileCombustion":
        return ""
    return s


def wastewater_level2_from_activity(activity: str) -> Optional[str]:
    a = clean(activity)
    if a.startswith("Wastewater_"):
        suf = a.split("_", 1)[1]
        mapping = {
            "Municipal": "Municipal",
            "OnsiteTreatment": "OnsiteTreatment",
            "Untreated": "Untreated",
            "StationaryCombustion": "StationaryCombustion",
        }
        return mapping.get(suf)
    return None


def build_waste_est(da: str, activity: str, valid_est: set[str]) -> tuple[str, bool]:
    """Returns (est, needs_flag_if_guess)."""
    da_clean = clean(da)
    act = clean(activity)
    if act.endswith("_WastewaterTreatment"):
        mat = act[: -len("_WastewaterTreatment")]
        if mat:
            est_m = f"Waste_{mat}"
            if est_m in valid_est:
                return est_m, False
    w2 = wastewater_level2_from_activity(activity)
    if da_clean == "WasteWater" and w2:
        candidate = f"Waste_Wastewater_{w2}"
        if candidate in valid_est:
            return candidate, False
    est = f"Waste_{compact_segment(da_clean)}"
    if est in valid_est:
        return est, False
    # try direct material names without compact (already no spaces in DA)
    est2 = f"Waste_{da_clean}"
    if est2 in valid_est:
        return est2, False
    return "", True


FUEL_DA_ALIASES = {
    "LNG": "LiquefiedNaturalGas",
    "LPG": "LiquefiedPetroleumGas",
    "CNG": "CompressedNaturalGas",
}


def build_combustion_est(level0: str, da: str, valid_est: set[str]) -> tuple[str, bool]:
    da_clean = clean(da)
    da_clean = FUEL_DA_ALIASES.get(da_clean, da_clean)
    if da_clean in BIOMASS_COMPOUNDS:
        l1, l2 = BIOMASS_COMPOUNDS[da_clean]
        est = f"{level0}_{l1}_{l2}"
        return (est, False) if est in valid_est else ("", True)
    if da_clean in COAL_COMPOUNDS:
        l1, l2 = COAL_COMPOUNDS[da_clean]
        est = f"{level0}_{l1}_{l2}"
        return (est, False) if est in valid_est else ("", True)
    est = f"{level0}_{compact_segment(da_clean)}"
    if est in valid_est:
        return est, False
    return "", True


def build_offsite_est(da: str, valid_est: set[str]) -> tuple[str, bool]:
    da_clean = clean(da)
    est = f"OffSitePurchasedPower_{compact_segment(da_clean)}"
    if est in valid_est:
        return est, False
    return "", True


def parse_travel_est(
    prefix: str, activity: str, subcategory: str, valid_est: set[str]
) -> tuple[str, bool]:
    """prefix is BusinessTravel or EmployeeCommuting."""
    a = clean(activity).replace("Motorcylce", "Motorcycle")
    sc = clean(subcategory)
    parts = a.split("_") if a else []

    def map_haul(h: str) -> str:
        if h == "Domestic":
            return "ShortHaul"
        if h == "International":
            return "LongHaul"
        return h

    if not a:
        return "", True

    # RA Classic uses explicit mode_submode patterns
    if a.startswith("Automobile_"):
        sub = a.split("_", 1)[1]
        est = f"{prefix}_Automobile_{sub}"
        if est in valid_est:
            return est, False
    if a.startswith("Rail_"):
        sub = a.split("_", 1)[1]
        est = f"{prefix}_Rail_{sub}"
        if est in valid_est:
            return est, False
    if a.startswith("Bus_"):
        sub = a.split("_", 1)[1]
        est = f"{prefix}_Bus_{sub}"
        if est in valid_est:
            return est, False
    if a == "Hotel" or a.startswith("Hotel_"):
        est = f"{prefix}_Hotel"
        if est in valid_est:
            return est, False
    if a.startswith("Water_") or a == "Water_Foot":
        est = f"{prefix}_Ferry_PedestrianPassenger"
        if est in valid_est:
            return est, False

    if not parts:
        return "", True

    if parts[0] == "Automobile" and len(parts) >= 2:
        est = f"{prefix}_Automobile_{parts[1]}"
        if est in valid_est:
            return est, False
    if parts[0] == "Air":
        if len(parts) >= 3:
            haul = map_haul(parts[1])
            cabin = parts[2]
            est = f"{prefix}_Air_{haul}_{cabin}"
            if est in valid_est:
                return est, parts[1] in ("Domestic", "International")
        if len(parts) >= 2:
            haul = map_haul(parts[1])
            for cab in ("AveragePassenger", "Economy"):
                est = f"{prefix}_Air_{haul}_{cab}"
                if est in valid_est:
                    return est, parts[1] in ("Domestic", "International")
    if parts[0] == "Bus":
        if sc == "Local Bus":
            est = f"{prefix}_Bus_LocalBus"
        elif sc == "IntercityBus" or "Intercity" in sc:
            est = f"{prefix}_Bus_IntercityBus"
        else:
            est = f"{prefix}_Bus_LocalBus"
        if est in valid_est:
            return est, False
    if parts[0] == "Train":
        rail_map = {
            "National Rail": "NationalRail",
            "Subway": "Subway",
            "International Rail": "InternationalRail",
            "LightRailAndTram": "LightRailAndTram",
        }
        r2 = rail_map.get(sc, "NationalRail")
        est = f"{prefix}_Rail_{r2}"
        if est in valid_est:
            return est, False
    if parts[0] == "Vehicle":
        r2 = sc if sc in {"Sedan", "Truck", "Van", "Taxi", "Motorcycle"} else "Sedan"
        est = f"{prefix}_Automobile_{r2}"
        if est in valid_est:
            return est, False
    if parts[0] == "Ferry":
        r2 = "Pedestrian Passenger" if "Pedestrian" in sc else "Vehicle Passenger"
        est = f"{prefix}_Ferry_{compact_segment(r2)}"
        if est in valid_est:
            return est, False
    if parts[0] == "Hotel":
        est = f"{prefix}_Hotel"
        if est in valid_est:
            return est, False
    if parts[0] == "HumanPowered" and len(parts) >= 2:
        est = f"{prefix}_HumanPowered_{parts[1]}"
        if est in valid_est:
            return est, False
    if parts[0] == "Homeworking" and len(parts) >= 2:
        est = f"{prefix}_Homeworking_{parts[1]}"
        if est in valid_est:
            return est, False

    if a == "Motorcycle":
        est = f"{prefix}_Automobile_Motorcycle"
        if est in valid_est:
            return est, False
    if a == "Bike":
        est = f"{prefix}_HumanPowered_Bicycle"
        if est in valid_est:
            return est, False
    if a == "Foot":
        est = f"{prefix}_HumanPowered_Walking"
        if est in valid_est:
            return est, False
    if a == "Teleworking":
        est = f"{prefix}_Homeworking_Combined"
        if est in valid_est:
            return est, False

    return "", True


def parse_freight_est(activity: str, valid_est: set[str]) -> tuple[str, bool]:
    a = clean(activity)
    parts = a.split("_")
    if a == "AirTransport":
        est = "FreightandTransportation_AirTransport_ShortHaul"
        if est in valid_est:
            return est, True
    if a.startswith("AirTransport_"):
        haul = parts[1] if len(parts) > 1 else "ShortHaul"
        if haul == "Domestic":
            haul = "ShortHaul"
            corrected = True
        else:
            corrected = False
        est = f"FreightandTransportation_AirTransport_{haul}"
        if est in valid_est:
            return est, corrected
    if a == "RoadTransport" or parts[0] == "RoadTransport":
        est = "FreightandTransportation_RoadTransport"
        if est in valid_est:
            return est, False
    if a == "MarineTransport" or parts[0] == "MarineTransport":
        est = "FreightandTransportation_MarineTransport"
        if est in valid_est:
            return est, False
    if a == "RailTransport" or parts[0] == "RailTransport":
        est = "FreightandTransportation_RailTransport"
        if est in valid_est:
            return est, False
    return "", True


def refrigerant_est(da: str, refrigerant_by_norm: dict[str, str]) -> tuple[str, bool]:
    raw = clean(da)
    nk = norm_key(raw)
    if not nk:
        return "", True
    if nk in REFRIGERANT_MANUAL_BY_NORM:
        return REFRIGERANT_MANUAL_BY_NORM[nk], False
    # Strip common HFC/HCFC prefix variants: HFC404a -> match r404a in blends
    if nk.startswith("hfc") and len(nk) > 3:
        nk_alt = "r" + nk[3:]
        if nk_alt in refrigerant_by_norm:
            return refrigerant_by_norm[nk_alt], False
        m = re.match(r"^hfc(\d+)([a-z]?)$", nk)
        if m:
            num, suff = m.group(1), m.group(2) or "a"
            for suf in (suff, "a", "b", "c", "d", "e", "f"):
                key = f"r{num}{suf}"
                if key in refrigerant_by_norm:
                    return refrigerant_by_norm[key], False
    if nk.startswith("hcfc") and len(nk) > 4:
        nk_alt = "r" + nk[4:]
        if nk_alt in refrigerant_by_norm:
            return refrigerant_by_norm[nk_alt], False
    if nk.startswith("hfo") and len(nk) > 3:
        nk_alt = "r" + nk[3:]
        if nk_alt in refrigerant_by_norm:
            return refrigerant_by_norm[nk_alt], False
    if nk == "r744co2":
        nk = "co2"
    est = refrigerant_by_norm.get(nk)
    if est:
        return est, False
    return "", True


def wtt_underlying_est(
    activity: str, da: str, valid_est: set[str], level0_map: dict[str, list[str]]
) -> tuple[str, bool]:
    """Pick StationaryCombustion vs MobileCombustion for fuels."""
    da_clean = FUEL_DA_ALIASES.get(clean(da), clean(da))
    act = clean(activity)
    mobile_hint = any(
        x in act for x in ("Mobile", "Car", "Fleet", "Petrol", "Gasoline", "distance)")
    )
    if da_clean in ENERGY_DATA_ASSETS:
        est = f"OffSitePurchasedPower_{da_clean}"
        return (est, False) if est in valid_est else ("", True)

    level0_order = ["MobileCombustion", "StationaryCombustion"] if mobile_hint else ["StationaryCombustion", "MobileCombustion"]
    for l0 in level0_order:
        est, bad = build_combustion_est(l0, da_clean, valid_est)
        if est:
            return est, bad
    # try OnSiteEnergyGeneration
    est, bad = build_combustion_est("OnSiteEnergyGeneration", da_clean, valid_est)
    if est:
        return est, bad
    return "", True


def fera_est(
    lifecycle: str,
    da: str,
    activity: str,
    valid_est: set[str],
    level0_map: dict[str, list[str]],
) -> tuple[str, bool]:
    ls = clean(lifecycle)
    if clean(da) == "CalculatedEmissions":
        return "", True
    if ls == "T&D Loss":
        d = clean(da)
        if d == "ElectricPower":
            est = "OffSitePurchasedPower_ElectricPower"
            return (est, False) if est in valid_est else ("", True)
        est = f"OffSitePurchasedPower_{compact_segment(d)}"
        return (est, False) if est in valid_est else ("", True)
    if ls == "WTT":
        return wtt_underlying_est(activity, da, valid_est, level0_map)
    return "", True


def fix_derived_est_string(raw: str) -> str:
    s = clean(raw)
    if not s:
        return ""
    s = s.replace("Category 5_", "Waste_")
    s = s.replace(
        "RefrigerantsAndFugitiveGasesAndFugitiveGases_",
        "RefrigerantsandFugitiveGases_",
    )
    s = s.replace("RefrigerantsAndFugitiveGases_", "RefrigerantsandFugitiveGases_")
    s = s.replace("OnsiteEnergyGeneration_", "OnSiteEnergyGeneration_")
    # biomass one-segment typos in existing derived column
    for old, (l1, l2) in BIOMASS_COMPOUNDS.items():
        pat = f"StationaryCombustion_{old}"
        rep = f"StationaryCombustion_{l1}_{l2}"
        s = s.replace(pat, rep)
        pat2 = f"OnSiteEnergyGeneration_{old}"
        s = s.replace(pat2, f"OnSiteEnergyGeneration_{l1}_{l2}")
    for old, (l1, l2) in COAL_COMPOUNDS.items():
        s = s.replace(f"StationaryCombustion_{old}", f"StationaryCombustion_{l1}_{l2}")
    return s


def data_quality_notes(cells: list[str]) -> str:
    notes: list[str] = []
    ds = clean(cells[COL["datastream"]])
    cat = clean(cells[COL["category"]])
    da = clean(cells[COL["data_asset_name"]])
    act = clean(cells[COL["activity_type"]])

    if "Wind Turbine" in ds and act == "Hydro":
        notes.append("ActivityType should be Wind, not Hydro")
    if da == "MarnieFreight":
        notes.append("Typo: MarnieFreight should be MarineFreight")
    if "BatterieS" in ds:
        notes.append("Typo: BatterieS in DataStream name")
    if cat != cat.strip() or da != da.strip():
        notes.append("Trailing or leading space in Category/Data Asset Name")
    if cat == "Water Withdrawls":
        notes.append("Category typo: Water Withdrawls")
    if "Inert Waste" in ds and cat == "Water Withdrawls":
        notes.append("Inert waste rows miscategorized as Water Withdrawls")
    return "; ".join(notes)


def derive_est(
    cells: list[str],
    valid_est: set[str],
    refrigerant_by_norm: dict[str, str],
    level0_map: dict[str, list[str]],
) -> tuple[str, str, bool]:
    """
    Returns (est, validation_status_suffix, corrected_flag).
    validation_suffix: valid|corrected|unresolved|no_activity_type|out_of_scope
    """
    cat_raw = cells[COL["category"]]
    cat = clean(cat_raw)
    if cat == "Investments ":
        cat = "Investments"

    if row_has_not_in_scope(cells) or cat in OUT_OF_SCOPE_CATEGORIES:
        return "", "out_of_scope", False

    activity = clean(cells[COL["activity_type"]])
    da = clean(cells[COL["data_asset_name"]])
    measure = clean(cells[COL["measure"]])
    sub = clean(cells[COL["subcategory"]])
    lifecycle = clean(cells[COL["lifecycle_stage"]])
    derived_old = clean(cells[COL["derived_est"]])

    if is_no_activity_row(cat_raw, activity, da):
        return "", "no_activity_type", False

    l0 = CATEGORY_TO_LEVEL0.get(cat)
    est = ""
    corrected = False

    if cat in {
        "Waste Generated in Operations",
        "Water Discharges",
        "End-of-Life Treatment of Sold Products",
    }:
        est, bad = build_waste_est(da, activity, valid_est)
        corrected = bad
    elif l0 in ("StationaryCombustion", "OnSiteEnergyGeneration", "MobileCombustion"):
        est, bad = build_combustion_est(l0, da, valid_est)
        corrected = bad
        if not est and l0 == "MobileCombustion":
            est2, bad2 = build_combustion_est("StationaryCombustion", da, valid_est)
            if est2:
                est, corrected = est2, True
                bad = bad2
    elif cat == "OffSitePurchasedPower":
        est, bad = build_offsite_est(da, valid_est)
        corrected = bad
    elif cat in ("Business Travel", "Employee Commuting"):
        prefix = "BusinessTravel" if cat == "Business Travel" else "EmployeeCommuting"
        est, bad = parse_travel_est(prefix, activity, sub, valid_est)
        corrected = bad
    elif cat in (
        "Upstream Transportation and Distribution",
        "Downstream Transportation and Distribution",
    ):
        est, bad = parse_freight_est(activity, valid_est)
        corrected = bad
    elif cat in (
        "Kyoto Protocol Gases",
        "non-Kyoto Protocol Gases",
        "Fugitive Emissions",
        "Refrigerants",
    ):
        est, bad = refrigerant_est(da, refrigerant_by_norm)
        corrected = bad
    elif cat == "Fuel- and Energy-Related Activities Not Included in Scope 1 or Scope 2":
        est, bad = fera_est(lifecycle, da, activity, valid_est, level0_map)
        corrected = bad

    if not est:
        fixed = fix_derived_est_string(derived_old)
        if fixed and fixed in valid_est:
            return fixed, "corrected", True
        if derived_old:
            parts = derived_old.split("_")
            if parts:
                est2, _ = refrigerant_est(parts[-1], refrigerant_by_norm)
                if est2:
                    return est2, "corrected", True

    if est and est in valid_est:
        st = "valid" if clean(derived_old) == est else "corrected"
        return est, st, corrected

    if est:
        return est, "unresolved", True

    return "", "unresolved", True


OUTPUT_HEADER = [
    "DataStream in RA Classic",
    "Category",
    "ActivityType",
    "IsHazardous",
    "Data Asset Names (Ignore)",
    "Data Asset Name",
    "Measure",
    "Scope",
    "Scope3_Category",
    "SubCategory",
    'Derived EST (Col J+"_"+Col F)',
    "decision_point_fuel_combustion_lifecycle",
    "decision_point_lifecycle_coverage_profile",
    "IsHazardous",
    "CalculationSource",
    "decision_point_haul_length",
    "decision_point_cabin_class",
    "decision_point_vehicle_sub_type",
    "decision_point_fuel_type",
    "decision_point_vehicle_type",
    "decision_point_energy_attribute_type",
    "decision_point_scope_2_methodology",
    "decision_point_disposal_route",
    "decision_point_material",
    "est_validation_status",
    "out_of_scope",
    "data_quality_flag",
]


def process_row(
    cells: list[str],
    valid_est: set[str],
    refrigerant_by_norm: dict[str, str],
    level0_map: dict[str, list[str]],
) -> list[str]:
    if len(cells) < 20:
        cells = cells + [""] * (20 - len(cells))

    oos = row_has_not_in_scope(cells) or clean(cells[COL["category"]]) in OUT_OF_SCOPE_CATEGORIES
    dq = data_quality_notes(cells)

    est, est_status, _ = derive_est(cells, valid_est, refrigerant_by_norm, level0_map)
    if oos:
        est = ""
        if est_status != "out_of_scope":
            est_status = "out_of_scope"

    cat = clean(cells[COL["category"]])
    da = clean(cells[COL["data_asset_name"]])
    lifecycle = clean(cells[COL["lifecycle_stage"]])
    fcl, lcp = split_lifecycle_decisions(cat, lifecycle, da)
    if oos:
        fcl, lcp = "", ""

    cabin, vsub = split_cabin_and_sub_type(
        cells[COL["cabin_class"]], cells[COL["subcategory"]], cat
    )
    if oos:
        cabin, vsub = "", ""

    haul = map_haul_length(cells[COL["haul_length"]])
    fuel_t = map_fuel_type(cells[COL["fuel_type_src"]])
    veh_t = map_vehicle_type_col(cells[COL["vehicle_type_src"]])
    energy_t = map_energy_attr(cells[COL["energy_attr"]])
    s2 = map_scope2_methodology(cells[COL["measure"]])
    disp = disposal_route_from_measure(cat, cells[COL["measure"]])
    mat = material_for_waste(cat, da)
    if oos:
        haul, fuel_t, veh_t, energy_t, s2, disp, mat = ("",) * 7

    return [
        cells[0],
        cells[1],
        cells[2],
        cells[3],
        cells[4],
        cells[5],
        cells[6],
        cells[7],
        cells[8],
        cells[9],
        est,
        fcl,
        lcp,
        cells[12],
        cells[13],
        haul,
        cabin,
        vsub,
        fuel_t,
        veh_t,
        energy_t,
        s2,
        disp,
        mat,
        est_status,
        "Yes" if oos else "",
        dq,
    ]


def main() -> int:
    parser = argparse.ArgumentParser(description="Convert RA Classic EST mapping CSV to RA+ shape.")
    parser.add_argument("input_csv", type=Path, help="Path to RA Classic EST Mapping Config CSV")
    parser.add_argument(
        "--taxonomy",
        type=Path,
        default=None,
        help="Path to Copy of Data Asset list with levels.csv (default: alongside repo)",
    )
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parent.parent
    taxonomy_path = args.taxonomy or (
        repo_root / "reference_documentation" / "Copy of Data Asset list with levels.csv"
    )
    if not taxonomy_path.is_file():
        print(f"ERROR: Taxonomy not found: {taxonomy_path}", file=sys.stderr)
        return 1
    if not args.input_csv.is_file():
        print(f"ERROR: Input not found: {args.input_csv}", file=sys.stderr)
        return 1

    valid_est, refrigerant_by_norm, level0_map = load_taxonomy(taxonomy_path)

    out_path = args.input_csv.with_name(
        args.input_csv.stem + "_RAPlus" + args.input_csv.suffix
    )

    status_counts: dict[str, int] = defaultdict(int)
    unresolved_samples: list[tuple[int, str]] = []
    row_num = 0

    with args.input_csv.open(encoding="utf-8-sig", newline="") as fin, out_path.open(
        "w", encoding="utf-8", newline=""
    ) as fout:
        reader = csv.reader(fin)
        try:
            next(reader)  # skip grouping row
        except StopIteration:
            print("ERROR: Empty CSV", file=sys.stderr)
            return 1
        header = next(reader, None)
        if not header:
            print("ERROR: Missing header row", file=sys.stderr)
            return 1

        writer = csv.writer(fout, lineterminator="\n")
        writer.writerow(OUTPUT_HEADER)

        for cells in reader:
            row_num += 1
            if not any(clean(c) for c in cells):
                continue
            out_row = process_row(list(cells), valid_est, refrigerant_by_norm, level0_map)
            writer.writerow(out_row)
            st = out_row[OUTPUT_HEADER.index("est_validation_status")]
            status_counts[st] += 1
            if st == "unresolved":
                unresolved_samples.append((row_num + 2, out_row[0]))

    print("RA Classic -> RA+ conversion complete")
    print(f"  Input:  {args.input_csv}")
    print(f"  Output: {out_path}")
    print(f"  Rows:   {sum(status_counts.values())}")
    print("  est_validation_status counts:")
    for k in sorted(status_counts.keys()):
        print(f"    {k}: {status_counts[k]}")
    print(f"  out_of_scope rows: {status_counts.get('out_of_scope', 0)}")
    with out_path.open(encoding="utf-8", newline="") as f:
        r = csv.DictReader(f)
        dq_n = sum(1 for row in r if clean(row.get("data_quality_flag", "")))

    print(f"  data_quality_flag (non-empty): {dq_n}")
    print("  Sample unresolved rows (line#, Derived EST attempted):")
    for ln, est in unresolved_samples[:20]:
        print(f"    line ~{ln}: {est!r}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
