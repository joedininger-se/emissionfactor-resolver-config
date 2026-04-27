from __future__ import annotations

import csv
import re
import sys
import warnings
from collections import Counter
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parents[2]
REFERENCE_DIR = REPO_ROOT / "reference_documentation"
RULES_DIR = SCRIPT_DIR / "rules"
OUTPUT_DIR = SCRIPT_DIR / "output"
VALIDATION_DIR = OUTPUT_DIR / "Validation"

SOURCE_CSV = SCRIPT_DIR / "Base_Carbone_V23.9 with translations.csv"
UOM_MAPPING_CSV = RULES_DIR / "base_carbone_uom_mapping.csv"
EST_MAPPING_CSV = RULES_DIR / "base_carbone_est_mapping.csv"
COUNTRY_STATE_CSV = REFERENCE_DIR / "Country_State.csv"
EMISSION_FACTORS_CSV = REFERENCE_DIR / "EmissionFactors.csv"
TAXONOMY_CSV = REFERENCE_DIR / "Data_Asset_list_with_levels.csv"
UOM_CSV = REFERENCE_DIR / "UOMs 1.csv"

MAIN_OUTPUT = OUTPUT_DIR / "BaseCarbone_2023_Full.csv"
GAP_REPORT = VALIDATION_DIR / "BaseCarbone_gap_report.md"

PLATFORM_VERSION = "2023"

sys.path.insert(0, str(SCRIPT_DIR.parent))
from shared.uom_lookup import get_uom_code  # noqa: E402
from cleanup_csv_to_template import apply_lifecycle_mutex, canonical_est_root, derive_scope  # noqa: E402

MAIN_COLUMNS = [
    "Emission Factor Name",
    "EST",
    "Usage UOM",
    "platform_ef_year",
    "scope",
    "scope_3_category",
    "decision_point_heating_value_type",
    "decision_point_biogenic_treatment",
    "decision_point_disposal_route",
    "decision_point_waste_impact_type",
    "decision_point_electricity_accounting_method",
    "data_asset_Business Entity_Location_Country",
]

# Exact English base name -> EST for Fuels (Level_1_EN == Fuels)
FUEL_BASE_TO_EST: dict[str, str] = {
    # Fossils — Liquids — mobile
    "Gasoline": "MobileCombustion_Petrol",
    "Road diesel": "MobileCombustion_Diesel",
    "Off-road diesel": "MobileCombustion_Diesel",
    "Diesel oil": "MobileCombustion_Diesel",
    "Jet fuel A1 or A": "MobileCombustion_JetFuelA1",
    "Jet fuel B": "MobileCombustion_JetFuelA1",
    "Aviation gasoline (AvGas)": "MobileCombustion_AviationGasoline",
    "CNG, Compressed Natural Gas for road vehicles": "MobileCombustion_CompressedNaturalGas",
    "LNG, Liquefied Natural Gas": "MobileCombustion_NaturalGas",
    "LPG Liquefied Petroleum Gas for Vehicles": "MobileCombustion_LiquidPetroleumGas",
    "HFO (Heavy Fuel Oil)": "MobileCombustion_GasOil",
    "LFO (Light Fuel Oil)": "MobileCombustion_GasOil",
    "MDO (Marine Diesel Oil)": "MobileCombustion_Diesel",
    # Fossils — Liquids — fixed / special
    "Domestic fuel oil": "StationaryCombustion_HeatingOil",
    "Heavy fuel oil": "StationaryCombustion_FuelOil",
    "High viscosity fuel (CHV)": "StationaryCombustion_FuelOil",
    "Bitumens": "StationaryCombustion_AsphaltOil",
    "Naphtha": "StationaryCombustion_Naphtha",
    "Other petroleum products": "StationaryCombustion_PetrochemicalFeedstocks",
    "Shale oils": "StationaryCombustion_ShaleOil",
    "Crude Oil": "StationaryCombustion_CrudeOil",
    # Fossils — Gaseous
    "Natural gas": "StationaryCombustion_NaturalGas",
    "Natural gas - 2015": "StationaryCombustion_NaturalGas",
    "Natural gas - 2022": "StationaryCombustion_NaturalGas",
    "Propane": "StationaryCombustion_Propane",
    "Butane": "StationaryCombustion_Butane",
    "Coke oven gas": "StationaryCombustion_CokeOvenGas",
    "Blast furnace gas": "StationaryCombustion_BlastFurnaceGas",
    "Steel furnace gas": "StationaryCombustion_BlastFurnaceGas",
    # Fossils — Solids
    "Coal": "StationaryCombustion_Coal_Bituminous",
    "Coking coal": "StationaryCombustion_Coal_Bituminous",
    "Steam coal": "StationaryCombustion_Coal_SubBituminous",
    "Subbituminous coal": "StationaryCombustion_Coal_SubBituminous",
    "Concentrated coal": "StationaryCombustion_Coal_Bituminous",
    "Lignite": "StationaryCombustion_Coal_Lignite",
    "Lignite briquette": "StationaryCombustion_Coal_Lignite",
    "Petroleum coke": "StationaryCombustion_PetCoke",
    "Peat": "StationaryCombustion_Biomass_Peat",
    "Charcoal": "StationaryCombustion_Biomass_Wood",
    "Coke from hard coal": "StationaryCombustion_CokeMixedIndustrial",
    "Coke from lignite": "StationaryCombustion_CokeMixedIndustrial",
    "Non-reusable used tires": "StationaryCombustion_Tire_DerivedFuel",
    # Organic
    "Biodiesel": "StationaryCombustion_Biodiesel",
    "Bioethanol": "StationaryCombustion_Biogasoline",
    "HVO 100": "StationaryCombustion_Biodiesel",
    "BioLNG": "StationaryCombustion_LiquefiedNaturalGas",
    "Biomethane": "StationaryCombustion_Biogas",
    "Biopropane": "StationaryCombustion_Biogas",
    "Combustion of one kWh of biopropane": "StationaryCombustion_Biogas",
    "Forest chips": "StationaryCombustion_Biomass_Wood",
    "Pellets": "StationaryCombustion_Biomass_Wood",
    "Wood waste": "StationaryCombustion_Biomass_Wood",
    "Related wood processing (bark or offcuts from sawmills or paper mills)": "StationaryCombustion_Biomass_Wood",
}


def load_source() -> list[dict[str, str]]:
    with open(SOURCE_CSV, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def filter_rows(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    out: list[dict[str, str]] = []
    for row in rows:
        if (
            row.get("Line Type") == "Element"
            and row.get("Item type") == "Emission factor"
            and row.get("Item Status") == "Valid Generic"
            and (row.get("English Unit") or "").strip()
        ):
            out.append(row)
    return out


def load_uom_mapping() -> dict[str, str]:
    out: dict[str, str] = {}
    with open(UOM_MAPPING_CSV, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            su = (row.get("source_unit") or "").strip()
            code = (row.get("platform_uom_code") or "").strip()
            out[su] = code
    return out


def load_est_mapping() -> list[dict[str, str]]:
    with open(EST_MAPPING_CSV, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def load_country_names() -> set[str]:
    names: set[str] = set()
    with open(COUNTRY_STATE_CSV, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            n = (row.get("Country_Name") or "").strip()
            if n:
                names.add(n)
    return names


def load_valid_uom_codes() -> set[str]:
    codes: set[str] = set()
    with open(UOM_CSV, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            c = (row.get("Uom_Code") or "").strip()
            if c:
                codes.add(c)
    return codes


def load_platform_ef_names() -> set[str]:
    names: set[str] = set()
    with open(EMISSION_FACTORS_CSV, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            n = (row.get("Name") or "").strip()
            if n:
                names.add(n)
    return names


def load_valid_est_strings() -> set[str]:
    ests: set[str] = set()
    with open(TAXONOMY_CSV, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            parts: list[str] = []
            for k in ("Level 0", "Level 1", "Level 2", "Level 3"):
                v = (row.get(k) or "").strip()
                if v:
                    parts.append(v)
            if parts:
                ests.add("_".join(parts))
    return ests


def load_refrigerant_taxonomy_rows() -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    with open(TAXONOMY_CSV, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            if (row.get("Level 0") or "").strip() == "RefrigerantsandFugitiveGases":
                rows.append(row)
    return rows


def taxonomy_leaf_name(t: dict[str, str]) -> str:
    l3 = (t.get("Level 3") or "").strip()
    if l3:
        return l3
    return (t.get("Level 2") or "").strip()


def build_est_from_taxonomy_row(t: dict[str, str]) -> str:
    parts: list[str] = []
    for k in ("Level 0", "Level 1", "Level 2", "Level 3"):
        v = (t.get(k) or "").strip()
        if v:
            parts.append(v)
    return "_".join(parts)


def resolve_uom(english_unit: str, uom_mapping: dict[str, str]) -> str:
    key = english_unit.strip()
    if key in uom_mapping:
        return uom_mapping[key]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return get_uom_code(key) or ""


def derive_heating_value_type(english_unit: str) -> str:
    u = english_unit
    if any(x in u for x in ("ICV", "PCI", "LHV", "IVC")):
        return "LHV"
    if any(x in u for x in ("SCV", "HHV")):
        return "HHV"
    return ""


def derive_biogenic_treatment(row: dict[str, str]) -> str:
    raw = (row.get("CO2b") or "").strip()
    if not raw:
        return ""
    try:
        if float(raw.replace(",", ".")) == 0.0:
            return ""
    except ValueError:
        pass
    return "ReportedSeparately"


def derive_waste_decision_points(row: dict[str, str]) -> tuple[str, str]:
    border = (row.get("English border name") or "").strip()
    if not border:
        return "", ""
    disposal = ""
    if border.startswith("Incineration"):
        disposal = "Incineration"
    elif border.startswith("Landfill"):
        disposal = "Landfill"
    elif border.startswith("Recycling"):
        disposal = "Open-loop recycling"
    elif "composting" in border.lower():
        disposal = "Composting"
    elif border.startswith("Methanization"):
        disposal = "AnaerobicDigestion"

    impact = ""
    if "Avoided" in border:
        impact = "AvoidedImpacts"
    elif "Impacts" in border:
        impact = "Impacts"

    return disposal, impact


def derive_electricity_method(row: dict[str, str]) -> str:
    border = (row.get("English border name") or "").strip()
    if not border:
        return ""
    if "Average method" in border:
        return "Average"
    if "seasonalized" in border.lower():
        return "Seasonalized"
    if border.lower().startswith("production"):
        return "Production"
    return ""


def resolve_country(row: dict[str, str], country_names: set[str]) -> str:
    subloc = (row.get("English geographic sublocalization") or "").strip()
    geo = (row.get("Geographic location") or "").strip()
    if geo in ("Mainland France", "Overseas and Corsica"):
        return "France"
    if geo == "Other countries in the world" and subloc:
        if subloc in country_names:
            return subloc
        return ""
    return ""


def resolve_fuel_est(row: dict[str, str]) -> str:
    base = (row.get("English base name") or "").strip()
    attr = ((row.get("English attribute name") or "") + " " + (row.get("English border name") or "")).lower()
    if base == "BioCNG - Compressed natural gas" and "road" in attr:
        return "MobileCombustion_CompressedNaturalGas"
    if base in FUEL_BASE_TO_EST:
        return FUEL_BASE_TO_EST[base]
    return ""


def resolve_waste_est(row: dict[str, str]) -> str:
    base = (row.get("English base name") or "").strip()
    attr = (row.get("English attribute name") or "").strip()
    al = attr.lower()

    if base == "Packaging":
        if any(x in al for x in ("steel", "aluminum", "aluminium")):
            return "Waste_Metals"
        if "cardboard" in al or base.lower() == "cardboard":
            return "Waste_Cardboard"
        if "glass" in al:
            return "Waste_Glass"
        if "wood" in al and "plastic" not in al:
            return "Waste_Wood"
        if any(x in al for x in ("pe", "pet", "pp", "ps", "pvc", "plastic")):
            return "Waste_Plastics"
        if "ceramic" in al or "inert" in al:
            return "Waste_ConstructionMaterialInert"
        return "Waste_MixedRecyclables"
    if "construction" in base.lower() or "demolition" in base.lower():
        return "Waste_ConstructionMaterialInert"
    if base == "WEEE" or "electronic" in base.lower():
        return "Waste_ElectricalItems"
    if "wastewater" in base.lower():
        return "Waste_Wastewater_Municipal"
    if any(
        x in base.lower()
        for x in ("kitchen", "green waste", "organic", "putrescible", "compost")
    ):
        return "Waste_Organics"
    if "residual" in base.lower() or "household waste" in base.lower():
        return "Waste_MixedMunicipalSolidWaste"
    if "battery" in base.lower() or "cells" in base.lower():
        return "Waste_ElectricalItems"
    if "textile" in base.lower():
        return "Waste_MixedRecyclables"
    if "furniture" in base.lower():
        return "Waste_Wood"
    if "hazardous" in base.lower() or "health care" in base.lower():
        return "Waste_IndustrialHazardousWaste"
    return "Waste_MixedMunicipalSolidWaste"


def resolve_refrigerant_est(
    base_name: str, ref_rows: list[dict[str, str]]
) -> str:
    def norm(s: str) -> str:
        return re.sub(r"\s+", "", s.lower())

    bn = norm(base_name)
    best_est = ""
    best_len = 0
    for t in ref_rows:
        leaf = norm(taxonomy_leaf_name(t))
        if len(leaf) < 8:
            continue
        if leaf in bn:
            if len(leaf) > best_len:
                best_len = len(leaf)
                best_est = build_est_from_taxonomy_row(t)
    return best_est


def match_est_mapping_row(row: dict[str, str], m: dict[str, str]) -> bool:
    for src, key in (
        ("Level_1_EN", "level_1_en"),
        ("Level_2_EN", "level_2_en"),
        ("Level_3_EN", "level_3_en"),
        ("Level_4_EN", "level_4_en"),
    ):
        mv = (m.get(key) or "").strip()
        if mv and (row.get(src) or "").strip() != mv:
            return False
    pat = (m.get("base_name_pattern") or "").strip()
    if pat:
        if not re.search(pat, (row.get("English base name") or ""), re.IGNORECASE):
            return False
    return True


def resolve_est(
    row: dict[str, str],
    est_mapping: list[dict[str, str]],
    ref_rows: list[dict[str, str]],
) -> str:
    l1 = (row.get("Level_1_EN") or "").strip()
    if l1 in ("Purchases of goods", "Purchases of services", "UTCF", "Territorial statistics"):
        return ""
    if l1 == "Fuels":
        fe = resolve_fuel_est(row)
        if fe:
            return fe
    if l1 == "Waste treatment":
        return resolve_waste_est(row)
    l2 = (row.get("Level_2_EN") or "").strip()
    if l1 == "Process and fugitive emissions" and "GWP" in l2:
        return resolve_refrigerant_est((row.get("English base name") or "").strip(), ref_rows)
    if l1 == "Process and fugitive emissions":
        return ""

    blank_l1 = {
        "Purchases of goods",
        "Purchases of services",
        "UTCF",
        "Territorial statistics",
    }
    for m in est_mapping:
        est = (m.get("est") or "").strip()
        ml1 = (m.get("level_1_en") or "").strip()
        if not est and ml1 not in blank_l1:
            continue
        if match_est_mapping_row(row, m):
            return est
    return ""


def build_ef_name(row: dict[str, str]) -> str:
    base = (row.get("English base name") or "").strip()
    attr = (row.get("English attribute name") or "").strip()
    border = (row.get("English border name") or "").strip()
    parts: list[str] = ["Base Carbone"]
    for p in (base, attr, border):
        if p:
            parts.append(p)
    return " - ".join(parts)


def unique_key_tuple(d: dict[str, str]) -> tuple[str, str, str]:
    """Platform uniqueness is (Emission Factor Name, EST, Usage UOM) — not full row."""
    return (
        (d.get("Emission Factor Name") or "").strip(),
        (d.get("EST") or "").strip(),
        (d.get("Usage UOM") or "").strip(),
    )


def resolve_collisions(
    output_rows: list[dict[str, str]], source_rows: list[dict[str, str]]
) -> tuple[list[dict[str, str]], list[tuple[str, str]]]:
    groups: dict[tuple[str, str, str], list[int]] = {}
    for i, out in enumerate(output_rows):
        key = unique_key_tuple(out)
        groups.setdefault(key, []).append(i)
    collisions: list[tuple[str, str]] = []
    for key, idxs in groups.items():
        if len(idxs) <= 1:
            continue
        for i in idxs:
            item_id = (source_rows[i].get("Item ID") or "").strip() or str(i)
            suffix = f" (ID:{item_id})"
            output_rows[i]["Emission Factor Name"] = output_rows[i]["Emission Factor Name"] + suffix
            collisions.append((item_id, output_rows[i]["Emission Factor Name"]))
    return output_rows, collisions


def transform_row(
    row: dict[str, str],
    uom_mapping: dict[str, str],
    est_mapping: list[dict[str, str]],
    country_names: set[str],
    ref_rows: list[dict[str, str]],
) -> dict[str, str]:
    english_unit = (row.get("English Unit") or "").strip()
    waste_dp = ("", "")
    if (row.get("Level_1_EN") or "").strip() == "Waste treatment":
        waste_dp = derive_waste_decision_points(row)
    output = {
        "Emission Factor Name": build_ef_name(row),
        "EST": resolve_est(row, est_mapping, ref_rows),
        "Usage UOM": resolve_uom(english_unit, uom_mapping),
        "platform_ef_year": PLATFORM_VERSION,
        "decision_point_heating_value_type": derive_heating_value_type(english_unit),
        "decision_point_biogenic_treatment": derive_biogenic_treatment(row),
        "decision_point_disposal_route": waste_dp[0],
        "decision_point_waste_impact_type": waste_dp[1],
        "decision_point_electricity_accounting_method": (
            derive_electricity_method(row)
            if (row.get("Level_1_EN") or "").strip() == "Electricity"
            else ""
        ),
        "data_asset_Business Entity_Location_Country": resolve_country(row, country_names),
    }
    output["scope"], output["scope_3_category"] = derive_scope(
        canonical_est_root(output.get("EST", ""))
    )
    output, _ = apply_lifecycle_mutex(output)
    return output


def main() -> None:
    rows = load_source()
    total = len(rows)
    filtered = filter_rows(rows)
    uom_mapping = load_uom_mapping()
    est_mapping = load_est_mapping()
    country_names = load_country_names()
    ref_rows = load_refrigerant_taxonomy_rows()
    valid_uoms = load_valid_uom_codes()
    valid_ests = load_valid_est_strings()
    platform_names = load_platform_ef_names()

    output_rows: list[dict[str, str]] = []
    for row in filtered:
        output_rows.append(transform_row(row, uom_mapping, est_mapping, country_names, ref_rows))

    output_rows, collision_info = resolve_collisions(output_rows, filtered)

    uom_gaps: Counter[str] = Counter()
    invalid_est: list[str] = []
    new_names = 0
    country_gaps: Counter[str] = Counter()

    for i, out in enumerate(output_rows):
        u = (out.get("Usage UOM") or "").strip()
        eu = (filtered[i].get("English Unit") or "").strip()
        if not u and eu:
            uom_gaps[eu] += 1
        est = (out.get("EST") or "").strip()
        if est and est not in valid_ests:
            invalid_est.append(est)
        name = (out.get("Emission Factor Name") or "").strip()
        if name and name not in platform_names:
            new_names += 1
        geo = (filtered[i].get("Geographic location") or "").strip()
        sub = (filtered[i].get("English geographic sublocalization") or "").strip()
        if geo == "Other countries in the world" and sub and sub not in country_names:
            country_gaps[sub] += 1

    est_blank = Counter()
    for i, out in enumerate(output_rows):
        if not (out.get("EST") or "").strip():
            est_blank[(filtered[i].get("Level_1_EN") or "").strip()] += 1

    hvt_lhv = sum(
        1
        for r in output_rows
        if (r.get("decision_point_heating_value_type") or "") == "LHV"
    )
    hvt_hhv = sum(
        1
        for r in output_rows
        if (r.get("decision_point_heating_value_type") or "") == "HHV"
    )
    bio_rep = sum(
        1
        for r in output_rows
        if (r.get("decision_point_biogenic_treatment") or "") == "ReportedSeparately"
    )
    waste_imp = Counter(
        (r.get("decision_point_waste_impact_type") or "") for r in output_rows
    )
    disp = Counter((r.get("decision_point_disposal_route") or "") for r in output_rows)
    elec_m = Counter(
        (r.get("decision_point_electricity_accounting_method") or "")
        for r in output_rows
    )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    VALIDATION_DIR.mkdir(parents=True, exist_ok=True)
    with open(MAIN_OUTPUT, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=MAIN_COLUMNS)
        w.writeheader()
        for r in output_rows:
            w.writerow({k: r.get(k, "") for k in MAIN_COLUMNS})

    lines = [
        "# Base Carbone V23.9 Gap Report",
        "",
        "## Row Counts",
        f"- Source rows read: {total}",
        f"- Rows after filtering: {len(filtered)}",
        f"- Output rows written: {len(output_rows)}",
        "",
        "## Decision Point Coverage",
        f"- decision_point_heating_value_type: {hvt_lhv} LHV, {hvt_hhv} HHV",
        f"- decision_point_biogenic_treatment: {bio_rep} ReportedSeparately",
        f"- decision_point_disposal_route: {dict(disp)}",
        f"- decision_point_waste_impact_type: {dict(waste_imp)}",
        f"- decision_point_electricity_accounting_method: {dict(elec_m)}",
        "",
        "## UOM Mapping Gaps",
        *[f"- `{k}`: {v} rows" for k, v in sorted(uom_gaps.items(), key=lambda x: -x[1])],
        "",
        "## EST Coverage (blank EST by Level_1_EN)",
        *[f"- {k or '(empty)'}: {v}" for k, v in sorted(est_blank.items(), key=lambda x: -x[1])],
        "",
        "## New Emission Factor Names",
        f"- {new_names} names not found in EmissionFactors.csv",
        "",
        "## Invalid EST values (not in taxonomy file)",
        *(sorted(set(invalid_est)) or ["- (none)"]),
        "",
        "## Collision Groups (Item ID suffix)",
        f"- {len(collision_info)} rows modified",
        "",
        "## Country Mapping Gaps",
        *[f"- `{k}`: {v} rows" for k, v in sorted(country_gaps.items(), key=lambda x: -x[1])],
        "",
    ]
    GAP_REPORT.write_text("\n".join(lines), encoding="utf-8")

    print(f"Wrote {MAIN_OUTPUT} ({len(output_rows)} rows)")
    print(f"Wrote {GAP_REPORT}")


if __name__ == "__main__":
    main()
