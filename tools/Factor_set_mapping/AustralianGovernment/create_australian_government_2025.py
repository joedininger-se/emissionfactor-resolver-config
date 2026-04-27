from __future__ import annotations

import csv
import sys
from collections import Counter
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parents[2]
REFERENCE_DIR = REPO_ROOT / "reference_documentation"
RULES_DIR = SCRIPT_DIR / "rules"
OUTPUT_DIR = SCRIPT_DIR / "output"
VALIDATION_DIR = OUTPUT_DIR / "Validation"

MAPPING_CSV = (
    REFERENCE_DIR
    / "Australia"
    / "Australian governemnt unified table 2025(Mapping).csv"
)
EST_MAPPING_CSV = RULES_DIR / "australian_est_mapping.csv"
EMISSION_FACTORS_CSV = REFERENCE_DIR / "EmissionFactors.csv"
COUNTRY_STATE_CSV = REFERENCE_DIR / "Country_State.csv"
TAXONOMY_CSV = REFERENCE_DIR / "Data_Asset_list_with_levels.csv"
UOM_CSV = REFERENCE_DIR / "UOMs 1.csv"

MAIN_OUTPUT = OUTPUT_DIR / "AustralianGovernment_2025_Full.csv"
REFRIGERANTS_OUTPUT = OUTPUT_DIR / "AustralianGovernment_2025_RefrigerantsAndFugitive.csv"
GAP_REPORT = VALIDATION_DIR / "AustralianGovernment_gap_report.md"

PLATFORM_SET_NAME = "Australian Government Greenhouse Account Factors (NGA)"
PLATFORM_VERSION = "2025"

sys.path.insert(0, str(SCRIPT_DIR.parent))
from shared.uom_lookup import get_uom_code
from cleanup_csv_to_template import apply_lifecycle_mutex, canonical_est_root, derive_scope

MAIN_COLUMNS = [
    "Emission Factor Name",
    "EST",
    "Usage UOM",
    "platform_ef_year",
    "scope",
    "scope_3_category",
    "decision_point_fuel_combustion_lifecycle",
    "decision_point_lifecycle_coverage_profile",
    "decision_point_heating_value_type",
    "decision_point_vehicle_sub_type",
    "decision_point_vehicle_type",
    "decision_point_disposal_route",
    "decision_point_scope_2_methodology",
    "data_asset_Business Entity_Location_Country",
    "data_asset_Business Entity_Location_State",
]

REFRIGERANT_COLUMNS = [
    "Emission Factor Name",
    "EST",
    "Usage UOM",
    "platform_ef_year",
    "scope",
    "scope_3_category",
    "decision_point_fuel_combustion_lifecycle",
    "decision_point_refrigerant_type",
    "data_asset_Business Entity_Location_Country",
]

TABLE9_EST_OVERRIDES = {
    "AviationGasoline": "MobileCombustion_AviationGasoline",
    "Biodiesel": "MobileCombustion_Biodiesel",
    "Biogasoline": "MobileCombustion_Biogasoline",
    "CompressedNaturalGas": "MobileCombustion_CompressedNaturalGas",
    "Diesel": "MobileCombustion_Diesel",
    "Ethanol": "MobileCombustion_Biogasoline",
    "FuelOil": "MobileCombustion_GasOil",
    "JetFuelA1": "MobileCombustion_JetFuelA1",
    "LiquefiedNaturalGas": "MobileCombustion_NaturalGas",
    "LiquefiedPetroleumGas": "MobileCombustion_LiquidPetroleumGas",
    "Petrol": "MobileCombustion_Petrol",
    "Renewable aviation kerosene": "MobileCombustion_JetFuelA1",
    "Renewable diesel": "MobileCombustion_Diesel",
}

def clean(value: object) -> str:
    text = str(value or "").strip()
    replacements = {
        "\u00a0": " ",
        "\u2013": "-",
        "\u2014": "-",
        "\u2212": "-",
        "\ufffd": "-",
        "�": "-",
        "CO2?e": "CO2-e",
        "Non?biomass": "Non-biomass",
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    text = " ".join(text.split())
    return text


def clean_commodity(value: str) -> str:
    commodity = clean(value)
    if commodity == "Natrual Gas":
        return "Natural Gas"
    return commodity


def load_csv_rows(path: Path) -> list[dict[str, str]]:
    last_error: Exception | None = None
    for encoding in ("utf-8-sig", "cp1252", "latin-1", "utf-8"):
        try:
            with path.open("r", encoding=encoding, newline="") as handle:
                rows = []
                for raw_row in csv.DictReader(handle):
                    row = {clean(key): clean(value) for key, value in raw_row.items() if key is not None}
                    rows.append(row)
                return rows
        except UnicodeDecodeError as exc:
            last_error = exc
    raise ValueError(f"Could not decode CSV: {path}") from last_error


def load_platform_names() -> set[str]:
    rows = load_csv_rows(EMISSION_FACTORS_CSV)
    return {
        clean(row.get("Name"))
        for row in rows
        if clean(row.get("Set_Name")) == PLATFORM_SET_NAME
        and clean(row.get("Version_Name")) == PLATFORM_VERSION
        and clean(row.get("Name"))
    }


def load_uom_codes() -> set[str]:
    rows = load_csv_rows(UOM_CSV)
    return {clean(row.get("Uom_Code")) for row in rows if clean(row.get("Uom_Code"))}


def load_taxonomy_ests() -> set[str]:
    rows = load_csv_rows(TAXONOMY_CSV)
    ests: set[str] = set()
    for row in rows:
        parts = [
            clean(row.get("Level 0")).replace(" ", ""),
            clean(row.get("Level 1")).replace(" ", ""),
            clean(row.get("Level 2")).replace(" ", ""),
            clean(row.get("Level 3")).replace(" ", ""),
        ]
        parts = [part for part in parts if part]
        if parts:
            ests.add("_".join(parts))
    return ests


def load_est_mapping() -> dict[str, str]:
    mapping: dict[str, str] = {}
    for row in load_csv_rows(EST_MAPPING_CSV):
        activity = clean(row.get("Normalized Activity"))
        est = clean(row.get("EST"))
        if activity:
            mapping[activity] = est
    return mapping


def choose_existing(candidates: list[str], platform_names: set[str]) -> str:
    for candidate in candidates:
        if candidate in platform_names:
            return candidate
    return clean(candidates[0]) if candidates else ""


def is_refrigerant_row(row: dict[str, str]) -> bool:
    return clean(row.get("Table Number")) == "Table 11"


def is_co2e_row(unit: str) -> bool:
    normalized = clean(unit).lower().replace(" ", "")
    if not normalized:
        return False
    if "gwp" in normalized:
        return False
    if "/" not in normalized:
        return True
    denominator = normalized.split("/", 1)[1]
    if "co2e" in denominator or "co2-e" in denominator:
        return True
    if any(gas in denominator for gas in ("co2", "ch4", "n2o")):
        return False
    return True


def extract_usage_uom(row: dict[str, str]) -> str:
    unit = clean(row.get("Emissions Factor Unit"))
    table_number = clean(row.get("Table Number"))
    if table_number == "Table 11":
        return "kg"
    if "per person" in unit.lower():
        return get_uom_code("Person")
    if "/" in unit:
        denominator = clean(unit.split("/", 1)[1])
        for suffix in ("CO2e", "CO2-e", "CO2", "CH4", "N2O"):
            denominator = denominator.replace(suffix, "")
        denominator = clean(denominator)
        first_token = denominator.split(" ", 1)[0]
        alias = {
            "kWh": "kWh",
            "GJ": "GJ",
            "t": "t",
            "tonne": "t",
            "tonnes": "t",
            "kg": "kg",
        }.get(first_token, first_token)
        resolved = get_uom_code(alias)
        return resolved or alias
    return ""


def lifecycle_value(row: dict[str, str]) -> str:
    lifecycle = clean(row.get("Lifecycle"))
    if lifecycle in {"TTW", "WTT"}:
        return lifecycle
    return ""


def lifecycle_profile_value(row: dict[str, str]) -> str:
    lifecycle = clean(row.get("Lifecycle"))
    if lifecycle == "TTW":
        return "Standard"
    if lifecycle == "WTT":
        return "WTT"
    if lifecycle == "T&D Loss":
        return "TDLoss"
    return ""


def heating_value_type(row: dict[str, str]) -> str:
    return "HHV" if clean(row.get("Heating Value Type")) else ""


def disposal_route_value(route: str) -> str:
    normalized = clean(route)
    mapping = {
        "Landfill": "Landfill",
        "Incineration": "Incineration",
        "Composting": "Composting",
        "Anaerobic digestion": "AnaerobicDigestion",
        "Anaerobic digestion -": "AnaerobicDigestion",
        "WasteToEnergy": "WasteToEnergy",
    }
    if normalized in mapping:
        return mapping[normalized]
    if "waste to energy" in normalized.lower():
        return "WasteToEnergy"
    if normalized in {
        "Managed aerobic treatment",
        "Unmanaged aerobic treatment",
        "Anaerobic digester/reactor",
        "Anaerobic lagoon shallow (<2 metres)",
        "Anaerobic lagoon deep (>2 metres)",
    }:
        return ""
    return normalized


def vehicle_type_value(transport_type: str) -> str:
    return {
        "Cars and light commercial vehicles": "PassengerCar",
        "Light duty vehicles": "LightDutyTruck",
        "Heavy duty vehicles": "HeavyDutyTruck",
    }.get(clean(transport_type), "")


def vehicle_sub_type_value(vehicle_sub_type: str) -> str:
    return {
        "Sedan": "Sedan",
        "Truck": "Truck",
    }.get(clean(vehicle_sub_type), "")


def resolve_est(row: dict[str, str], est_mapping: dict[str, str]) -> str:
    activity = clean(row.get("Normalized Activity"))
    table_number = clean(row.get("Table Number"))
    if table_number == "Table 9":
        return TABLE9_EST_OVERRIDES.get(activity, est_mapping.get(activity, ""))
    return est_mapping.get(activity, "")


def expand_row_variants(row: dict[str, str]) -> list[dict[str, str]]:
    table_number = clean(row.get("Table Number"))
    geography = clean(row.get("Geography"))
    metro = clean(row.get("Metro / Non-Metro"))

    if table_number in {"Table 1", "Table 2", "Table 25"}:
        if geography == "New South Wales and Australian Capital Territory":
            return [
                {"geo_name": "New South Wales", "state": "NSW"},
                {"geo_name": "Australian Capital Territory", "state": "ACT"},
            ]
        if geography in {
            "Western Australia - South West Interconnected System (SWIS)",
            "Western Australia - South-West Interconnected System (SWIS)",
        }:
            geo_name = "South-West Interconnected System (SWIS)" if table_number == "Table 25" else "South West Interconnected System (SWIS)"
            return [{"geo_name": geo_name, "state": "WA(AUS)"}]
        if geography in {
            "Western Australia - North Western Interconnected System (NWIS)",
            "Western Australia - North-Western Interconnected System (NWIS)",
        }:
            geo_name = "Western Australia - North-Western Interconnected System (NWIS)" if table_number == "Table 25" else "Western Australia - North Western Interconnected System (NWIS)"
            return [{"geo_name": geo_name, "state": "WA(AUS)"}]
        if geography == "Northern territory - Darwin Katherine Interconnected System (DKIS)":
            return [{"geo_name": "Darwin Katherine Interconnected System (DKIS)", "state": "NT"}]
        state = {
            "Victoria": "VIC",
            "Queensland": "QLD",
            "South Australia": "SA",
            "Tasmania": "TAS",
            "National": "",
        }.get(geography, "")
        return [{"geo_name": geography, "state": state}]

    if table_number == "Table 3":
        mapping = {
            "National Electricity Market (NEM)": ("National Electricity Market (NEM)", ""),
            "Western Australia - South West Interconnected System (SWIS)": (
                "Western Australia - South West Interconnected System (SWIS)",
                "WA(AUS)",
            ),
            "Northern territory - Darwin Katherine Interconnected System (DKIS)": (
                "Northern territory - Darwin Katherine Interconnected System (DKIS)",
                "NT",
            ),
            "Western Australia - North Western Interconnected System (NWIS)": (
                "Western Australia - North Western Interconnected System (NWIS)",
                "WA(AUS)",
            ),
            "Off-grid": ("Off-grid", ""),
        }
        geo_name, state = mapping.get(geography, (geography, ""))
        return [{"geo_name": geo_name, "state": state}]

    if table_number == "Table 6":
        if geography == "New South Wales and ACT":
            return [
                {"geo_name": "ACT", "state": "ACT", "metro": metro},
                {"geo_name": "New South Wales", "state": "NSW", "metro": metro},
            ]
        state = {
            "Victoria": "VIC",
            "Queensland": "QLD",
            "South Australia": "SA",
            "Western Australia": "WA(AUS)",
            "Northern Territory": "NT",
            "Tasmania": "TAS",
        }.get(geography, "")
        return [{"geo_name": geography, "state": state, "metro": metro}]

    if table_number == "Table 7":
        state = {
            "New South Wales": "NSW",
            "Victoria": "VIC",
        }.get(geography, "")
        return [{"geo_name": geography, "state": state}]

    if table_number == "Table 13":
        state = {
            "New South Wales": "NSW",
            "Victoria": "VIC",
            "Queensland": "QLD",
            "Western Australia": "WA(AUS)",
            "South Australia": "SA",
            "Tasmania": "TAS",
            "Australian Capital Territory": "ACT",
            "Northern Territory": "NT",
        }.get(geography, "")
        return [{"geo_name": geography, "state": state}]

    if geography == "National":
        return [{"geo_name": geography, "state": ""}]

    return [{"geo_name": geography, "state": ""}]


def build_electric_name(row: dict[str, str], variant: dict[str, str], platform_names: set[str]) -> str:
    table_number = clean(row.get("Table Number"))
    lifecycle = clean(row.get("Lifecycle"))
    geo_name = clean(variant.get("geo_name"))
    candidates: list[str]

    if table_number == "Table 3":
        candidates = [f"Electric Power Carbon Credit - {geo_name}"]
    elif table_number == "Table 25" or lifecycle == "WTT":
        candidates = [f"Electric Power - WTT - {geo_name}"]
    elif lifecycle == "T&D Loss":
        candidates = [f"Electric Power - T&D Loss - {geo_name}"]
    else:
        candidates = [f"Electric Power - {geo_name}"]

    return choose_existing(candidates, platform_names)


def build_stationary_name(row: dict[str, str], variant: dict[str, str], platform_names: set[str]) -> str:
    table_number = clean(row.get("Table Number"))
    lifecycle = clean(row.get("Lifecycle"))
    commodity = clean_commodity(row.get("Commodity Name"))
    geography = clean(variant.get("geo_name"))
    metro = clean(variant.get("metro"))

    if table_number == "Table 6":
        return choose_existing(
            [f"Natural Gas - WTT -{metro} - {geography}"],
            platform_names,
        )

    if table_number == "Table 7":
        return choose_existing([f"Ethane - WTT - {geography}"], platform_names)

    if table_number == "Table 13":
        return choose_existing([f"Clay Materials - {geography}"], platform_names)

    if table_number == "Table 15":
        return choose_existing([f"Waste - {commodity}"], platform_names)

    if table_number == "Table 16":
        return choose_existing([f"Waste - Landfill - {commodity}"], platform_names)

    if table_number == "Table 17":
        return choose_existing([f"Waste Water - {clean(row.get('Disposal Route'))}"], platform_names)

    if table_number == "Table 18":
        return choose_existing([f"Waste Incineration - {commodity}"], platform_names)

    if table_number == "Table 29":
        return choose_existing([f"Waste Biological Treatment - {clean(row.get('Disposal Route'))}"], platform_names)

    base = commodity
    if lifecycle == "WTT":
        candidates = [
            f"{base} - WTT",
            f"{base}  - WTT",
            base,
        ]
        return choose_existing(candidates, platform_names)
    return choose_existing([base], platform_names)


def build_transport_name(row: dict[str, str], platform_names: set[str]) -> str:
    transport_type = clean(row.get("Transport Type"))
    commodity = clean_commodity(row.get("Commodity Name"))
    lifecycle = clean(row.get("Lifecycle"))

    if transport_type == "Aviation":
        base = f"Aviation - {commodity}"
    elif transport_type == "Cars and light commercial vehicles":
        if commodity == "Liquefied petroleum gas (LPG)" and lifecycle != "WTT":
            commodity = "Liquefied petroleum gas"
        base = f"{transport_type} - {commodity}"
    else:
        base = f"{transport_type} - {commodity}"

    candidates = [base]
    if lifecycle == "WTT":
        candidates = [f"{base} - WTT", f"{base}  - WTT"]
    return choose_existing(candidates, platform_names)


def build_main_name(row: dict[str, str], variant: dict[str, str], platform_names: set[str]) -> str:
    table_number = clean(row.get("Table Number"))
    if table_number in {"Table 1", "Table 2", "Table 3", "Table 25"}:
        return build_electric_name(row, variant, platform_names)
    if table_number == "Table 9":
        return build_transport_name(row, platform_names)
    return build_stationary_name(row, variant, platform_names)


def build_main_row(
    row: dict[str, str],
    variant: dict[str, str],
    est_mapping: dict[str, str],
    platform_names: set[str],
) -> dict[str, str]:
    est = resolve_est(row, est_mapping)
    is_power = est.startswith("OffSitePurchasedPower")
    output = {
        "Emission Factor Name": build_main_name(row, variant, platform_names),
        "EST": est,
        "Usage UOM": extract_usage_uom(row),
        "platform_ef_year": PLATFORM_VERSION,
        "decision_point_fuel_combustion_lifecycle": lifecycle_value(row),
        "decision_point_lifecycle_coverage_profile": lifecycle_profile_value(row) if is_power else "",
        "decision_point_heating_value_type": heating_value_type(row),
        "decision_point_vehicle_sub_type": vehicle_sub_type_value(row.get("RA+ vehicle type")),
        "decision_point_vehicle_type": vehicle_type_value(row.get("Transport Type")),
        "decision_point_disposal_route": disposal_route_value(row.get("Disposal Route")),
        "decision_point_scope_2_methodology": "Market" if clean(row.get("Residual Mix")) == "Residual Mix" else "",
        "data_asset_Business Entity_Location_Country": "Australia",
        "data_asset_Business Entity_Location_State": clean(variant.get("state")),
    }
    output["scope"], output["scope_3_category"] = derive_scope(
        canonical_est_root(output.get("EST", ""))
    )
    output, _ = apply_lifecycle_mutex(output)
    return output


def build_refrigerant_type(row: dict[str, str]) -> str:
    activity = clean(row.get("Normalized Activity"))
    mapping = {
        "HydrofluorochlorocarbonsHCFC-22": "HCFC-22",
        "HydrofluorocarbonsHFC-32": "HFC-32",
        "HydrofluorocarbonsHFC-134a": "HFC-134a",
        "Refrigerant BlendsMP-39_R-401A": "R-401A",
        "Refrigerant BlendsHP-62, FX-70_R-404A": "R-404A",
    }
    return mapping.get(activity, clean_commodity(row.get("Commodity Name")))


def build_refrigerant_row(row: dict[str, str], est_mapping: dict[str, str]) -> dict[str, str]:
    output = {
        "Emission Factor Name": clean_commodity(row.get("Commodity Name")),
        "EST": resolve_est(row, est_mapping),
        "Usage UOM": "kg",
        "platform_ef_year": PLATFORM_VERSION,
        "decision_point_fuel_combustion_lifecycle": "",
        "decision_point_refrigerant_type": build_refrigerant_type(row),
        "data_asset_Business Entity_Location_Country": "Australia",
    }
    output["scope"], output["scope_3_category"] = derive_scope(
        canonical_est_root(output.get("EST", ""))
    )
    output, _ = apply_lifecycle_mutex(output)
    return output


def dedupe_rows(columns: list[str], rows: list[dict[str, str]]) -> list[dict[str, str]]:
    seen: set[tuple[str, ...]] = set()
    deduped: list[dict[str, str]] = []
    for row in rows:
        key = tuple(clean(row.get(column)) for column in columns)
        if key in seen:
            continue
        seen.add(key)
        deduped.append({column: clean(row.get(column)) for column in columns})
    return deduped


def exclude_three_key_collisions(
    rows: list[dict[str, str]],
) -> tuple[list[dict[str, str]], Counter[str]]:
    """Handle rows that share the same 3-key (EF Name + EST + UOM).

    Rows that share a 3-key but differ in any decision-point or data-asset
    column are legitimately distinct (e.g. location-based vs market-based
    electricity, or TTW vs WTT lifecycle) and are kept.

    Only rows that are completely identical across all columns are true
    duplicates -- but those are already handled by ``dedupe_rows``, so this
    function simply reports any remaining 3-key groups for audit purposes
    without excluding them.
    """
    from collections import defaultdict

    groups: dict[tuple[str, str, str], list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        key = (
            clean(row.get("Emission Factor Name")),
            clean(row.get("EST")),
            clean(row.get("Usage UOM")),
        )
        groups[key].append(row)

    reported: Counter[str] = Counter()
    filtered: list[dict[str, str]] = []
    for key, group in groups.items():
        filtered.extend(group)
        if len(group) > 1:
            reported[" | ".join(key)] = len(group)

    return filtered, reported


def sort_rows(rows: list[dict[str, str]], columns: list[str]) -> list[dict[str, str]]:
    return sorted(rows, key=lambda row: tuple(clean(row.get(column)) for column in columns))


def validate_rows(
    rows: list[dict[str, str]],
    columns: list[str],
    platform_names: set[str],
    taxonomy_ests: set[str],
    uom_codes: set[str],
) -> dict[str, Counter[str]]:
    stats = {
        "missing_platform_names": Counter(),
        "blank_ests": Counter(),
        "invalid_ests": Counter(),
        "invalid_uoms": Counter(),
        "three_key_duplicates": Counter(),
    }

    seen_three_key: Counter[tuple[str, str, str]] = Counter()
    for row in rows:
        ef_name = clean(row.get("Emission Factor Name"))
        est = clean(row.get("EST"))
        uom = clean(row.get("Usage UOM"))
        if ef_name and ef_name not in platform_names:
            stats["missing_platform_names"][ef_name] += 1
        if not est:
            stats["blank_ests"][ef_name or "<blank-ef-name>"] += 1
        elif est not in taxonomy_ests:
            stats["invalid_ests"][est] += 1
        if uom and uom not in uom_codes:
            stats["invalid_uoms"][uom] += 1
        seen_three_key[(ef_name, est, uom)] += 1

    for key, count in seen_three_key.items():
        if count > 1:
            stats["three_key_duplicates"][" | ".join(key)] = count

    return stats


def write_csv(path: Path, columns: list[str], rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        for row in rows:
            writer.writerow({column: clean(row.get(column)) for column in columns})


def format_counter(counter: Counter[str], limit: int = 100) -> list[str]:
    if not counter:
        return ["- none"]
    lines: list[str] = []
    for key, count in counter.most_common(limit):
        lines.append(f"- `{key}`: {count}")
    if len(counter) > limit:
        lines.append(f"- ... and {len(counter) - limit} more")
    return lines


def write_gap_report(
    main_rows: list[dict[str, str]],
    refrigerant_rows: list[dict[str, str]],
    main_source_rows: int,
    refrigerant_source_rows: int,
    main_stats: dict[str, Counter[str]],
    refrigerant_stats: dict[str, Counter[str]],
    excluded_collision_rows: Counter[str],
) -> None:
    VALIDATION_DIR.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Australian Government Gap Report",
        "",
        "## Output Summary",
        "",
        f"- Main source rows processed: {main_source_rows}",
        f"- Main output rows written: {len(main_rows)}",
        f"- Refrigerant source rows processed: {refrigerant_source_rows}",
        f"- Refrigerant output rows written: {len(refrigerant_rows)}",
        "",
        "## Main Output Validation",
        "",
        f"- Missing platform EF names: {len(main_stats['missing_platform_names'])}",
        f"- Blank EST values: {len(main_stats['blank_ests'])}",
        f"- Invalid EST values: {len(main_stats['invalid_ests'])}",
        f"- Invalid Usage UOM values: {len(main_stats['invalid_uoms'])}",
        f"- Three-key groups with multiple rows: {len(excluded_collision_rows)}",
        "",
        "Missing platform EF names:",
        *format_counter(main_stats["missing_platform_names"]),
        "",
        "Blank EST values:",
        *format_counter(main_stats["blank_ests"]),
        "",
        "Invalid EST values:",
        *format_counter(main_stats["invalid_ests"]),
        "",
        "Invalid Usage UOM values:",
        *format_counter(main_stats["invalid_uoms"]),
        "",
        "Three-key groups with multiple rows (kept, distinguished by decision points):",
        *format_counter(excluded_collision_rows),
        "",
        "## Refrigerants Validation",
        "",
        f"- Missing platform EF names: {len(refrigerant_stats['missing_platform_names'])}",
        f"- Blank EST values: {len(refrigerant_stats['blank_ests'])}",
        f"- Invalid EST values: {len(refrigerant_stats['invalid_ests'])}",
        "",
        "Missing platform EF names:",
        *format_counter(refrigerant_stats["missing_platform_names"]),
        "",
        "Blank EST values:",
        *format_counter(refrigerant_stats["blank_ests"]),
        "",
        "Invalid EST values:",
        *format_counter(refrigerant_stats["invalid_ests"]),
        "",
    ]
    GAP_REPORT.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    VALIDATION_DIR.mkdir(parents=True, exist_ok=True)

    platform_names = load_platform_names()
    taxonomy_ests = load_taxonomy_ests()
    uom_codes = load_uom_codes()
    est_mapping = load_est_mapping()
    source_rows = load_csv_rows(MAPPING_CSV)

    main_rows: list[dict[str, str]] = []
    refrigerant_rows: list[dict[str, str]] = []
    main_source_rows = 0
    refrigerant_source_rows = 0

    for row in source_rows:
        if not clean(row.get("Emission Factor Value")):
            continue
        if is_refrigerant_row(row):
            refrigerant_source_rows += 1
            refrigerant_rows.append(build_refrigerant_row(row, est_mapping))
            continue
        if not is_co2e_row(row.get("Emissions Factor Unit", "")):
            continue
        main_source_rows += 1
        for variant in expand_row_variants(row):
            main_rows.append(build_main_row(row, variant, est_mapping, platform_names))

    main_rows = dedupe_rows(MAIN_COLUMNS, main_rows)
    main_rows, excluded_collision_rows = exclude_three_key_collisions(main_rows)
    main_rows = sort_rows(main_rows, MAIN_COLUMNS)
    refrigerant_rows = sort_rows(
        dedupe_rows(REFRIGERANT_COLUMNS, refrigerant_rows),
        REFRIGERANT_COLUMNS,
    )

    write_csv(MAIN_OUTPUT, MAIN_COLUMNS, main_rows)
    write_csv(REFRIGERANTS_OUTPUT, REFRIGERANT_COLUMNS, refrigerant_rows)

    main_stats = validate_rows(main_rows, MAIN_COLUMNS, platform_names, taxonomy_ests, uom_codes)
    refrigerant_stats = validate_rows(
        refrigerant_rows,
        REFRIGERANT_COLUMNS,
        platform_names,
        taxonomy_ests,
        uom_codes,
    )
    write_gap_report(
        main_rows,
        refrigerant_rows,
        main_source_rows,
        refrigerant_source_rows,
        main_stats,
        refrigerant_stats,
        excluded_collision_rows,
    )

    print(f"Wrote {len(main_rows)} rows to {MAIN_OUTPUT}")
    print(f"Wrote {len(refrigerant_rows)} rows to {REFRIGERANTS_OUTPUT}")
    print(f"Wrote validation report to {GAP_REPORT}")


if __name__ == "__main__":
    main()
