"""
CSV Template Compliance Cleanup Script.

Transforms provider CSV files to comply with TEMPLATE_STANDARDS.md.
Run from workspace root: python tools/Factor_set_mapping/cleanup_csv_to_template.py
"""

from __future__ import annotations

import argparse
import csv
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pandas as pd


WORKSPACE_ROOT = Path(__file__).resolve().parent.parent.parent

COLUMNS_TO_REMOVE = {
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
    "Activity Name",
    "Instrument Type (remove)",
    "eGRID Subregion",
    "State",
    "platform_ef_source",
    "Notes",
    "da_level_0",
    "da_level_1",
    "da_level_2",
    "da_level_3",
    "fuel_phase",
    "is_renewable",
    "grid_region",
    "data_quality_tier",
    "investment_type",
    "supplier_specific",
    "decision_point_fuel_phase",
    "decision_point_is_renewable",
    "decision_point_grid_region",
    "decision_point_data_quality_tier",
    "decision_point_investment_type",
    "decision_point_supplier_specific",
}

COLUMN_RENAMES = {
    "decision_point-lifecycle_coverage_profile": "decision_point_lifecycle_coverage_profile",
    "decision_point-scope_2_methodology": "decision_point_scope_2_methodology",
    "data_asset-Business Entity_Location_Country": "data_asset_Business Entity_Location_Country",
    "decision_point_Scope_2_Methodology": "decision_point_scope_2_methodology",
    "data_asset_Business Entity_Location_State/Province": "data_asset_Business Entity_Location_State",
    "data_asset_Business Entity_Location_Country": "data_asset_Business Entity_Location_Country",
    "decision_point_Scope_2_methodology": "decision_point_scope_2_methodology",
    "fuel_combustion_lifecycle": "decision_point_fuel_combustion_lifecycle",
    "lifecycle_coverage_profile": "decision_point_lifecycle_coverage_profile",
    "biogenic_treatment": "decision_point_biogenic_treatment",
    "refrigerant_type": "decision_point_refrigerant_type",
    "homeworking": "decision_point_homeworking",
    "data_asset_location_country": "data_asset_Business Entity_Location_Country",
    "data_asset_location_state": "data_asset_Business Entity_Location_State",
    "decision_point_Fuel Combustion Lifecycle": "decision_point_fuel_combustion_lifecycle",
    "decision_point_Lifecycle Coverage Profile": "decision_point_lifecycle_coverage_profile",
}

VALUE_REPLACEMENTS = {
    "N/A": "",
    "StandardOnly": "Standard",
    "Not Applicable": "",
    "NotApplicable": "",
}

REQUIRED_COLUMN_ORDER = [
    "Emission Factor Name",
    "EST",
    "Usage UOM",
    "platform_ef_year",
    "scope",
    "scope_3_category",
    "decision_point_fuel_combustion_lifecycle",
    "decision_point_lifecycle_coverage_profile",
    "decision_point_fuel_blend_profile",
    "decision_point_fuel_type",
    "decision_point_heating_value_type",
    "decision_point_biogenic_treatment",
    "decision_point_vehicle_sub_type",
    "decision_point_vehicle_type",
    "decision_point_cabin_class",
    "decision_point_haul_length",
    "decision_point_radiative_forcing",
    "decision_point_disposal_route",
    "decision_point_material",
    "decision_point_homeworking",
    "decision_point_scope_2_methodology",
    "decision_point_refrigerant_type",
    "data_asset_Business Entity_Location_Country",
    "data_asset_Business Entity_Location_State",
]

UNIQUE_KEY_COLUMNS = ["Emission Factor Name", "EST", "Usage UOM"]

PROVIDER_FILES = {
    "eGRID": [
        "tools/Factor_set_mapping/eGRID/US eGRID_2014.csv",
        "tools/Factor_set_mapping/eGRID/US eGRID_2016.csv",
        "tools/Factor_set_mapping/eGRID/US eGRID_2018.csv",
        "tools/Factor_set_mapping/eGRID/US eGRID_2019.csv",
        "tools/Factor_set_mapping/eGRID/US eGRID_2020.csv",
        "tools/Factor_set_mapping/eGRID/US eGRID_2021.csv",
        "tools/Factor_set_mapping/eGRID/US eGRID_2022.csv",
        "tools/Factor_set_mapping/eGRID/US eGRID_2023.csv",
    ],
    "AIB": [
        "tools/Factor_set_mapping/AIB/AIB EU Residual Mixes_2015.csv",
        "tools/Factor_set_mapping/AIB/AIB EU Residual Mixes_2016.csv",
        "tools/Factor_set_mapping/AIB/AIB EU Residual Mixes_2017.csv",
        "tools/Factor_set_mapping/AIB/AIB EU Residual Mixes_2018.csv",
        "tools/Factor_set_mapping/AIB/AIB EU Residual Mixes_2019.csv",
        "tools/Factor_set_mapping/AIB/AIB EU Residual Mixes_2020.csv",
        "tools/Factor_set_mapping/AIB/AIB EU Residual Mixes_2021.csv",
        "tools/Factor_set_mapping/AIB/AIB EU Residual Mixes_2022.csv",
        "tools/Factor_set_mapping/AIB/AIB EU Residual Mixes_2023.csv",
        "tools/Factor_set_mapping/AIB/AIB EU Residual Mixes_2024.csv",
    ],
    "Green-e": [
        "tools/Factor_set_mapping/Green-e/Green-e Residuals_2019.csv",
        "tools/Factor_set_mapping/Green-e/Green-e Residuals_2020.csv",
        "tools/Factor_set_mapping/Green-e/Green-e Residuals_2021.csv",
        "tools/Factor_set_mapping/Green-e/Green-e Residuals_2022.csv",
        "tools/Factor_set_mapping/Green-e/Green-e Residuals_2023.csv",
        "tools/Factor_set_mapping/Green-e/Green-e Residuals_2024.csv",
        "tools/Factor_set_mapping/Green-e/Green-e Residuals_2025.csv",
    ],
    "EPAEFHUB": [
        "tools/Factor_set_mapping/EPAEFHUB/output/EPAEFHUB_2025_Full.csv",
    ],
    "BaseCarbone": [
        "tools/Factor_set_mapping/BaseCarbone/output/BaseCarbone_2023_Full.csv",
    ],
    "IEA": [
        # Intentionally 2025-only; earlier-year IEA files are frozen.
        "tools/Factor_set_mapping/IEA/output/IEA - Emission Factors_2025_StationaryCombustion.csv",
        "tools/Factor_set_mapping/IEA/output/IEA - Emission Factors_2025_ElectricPower.csv",
    ],
    "AustralianGovernment": [
        "tools/Factor_set_mapping/AustralianGovernment/output/AustralianGovernment_2025_Full.csv",
        "tools/Factor_set_mapping/AustralianGovernment/output/AustralianGovernment_2025_RefrigerantsAndFugitive.csv",
    ],
    "DEFRA": [
        "tools/Factor_set_mapping/DEFRA/output/UK DESZN (ex-DEFRA)_2025_Full.csv",
    ],
}

PERSON_TRAVEL_ONLY_FILES = (
    "tools/Factor_set_mapping/DEFRA/output/defra_2025_mapped.csv",
    "tools/Factor_set_mapping/DEFRA/output/defra_2025_mapped_with_activities.csv",
    "tools/Factor_set_mapping/DEFRA/output/UK DESZN (ex-DEFRA)_2025_Full_removed_platform_gaps.csv",
    "tools/Factor_set_mapping/DEFRA/output/validation_run/defra_2025_mapped_with_activities.csv",
)

EST_ROOT_TO_SCOPE: dict[str, tuple[str, str]] = {
    "StationaryCombustion": ("1", ""),
    "MobileCombustion": ("1", ""),
    "IndustrialProcessEmissions": ("1", ""),
    "RefrigerantsAndFugitiveGases": ("1", ""),
    "RefrigerantsandFugitiveGases": ("1", ""),
    "OffSitePurchasedPower": ("2", ""),
    "BusinessTravel": ("3", "6"),
    "EmployeeCommuting": ("3", "7"),
    "Waste": ("3", "5"),
    "FreightAndTransportation": ("3", ""),
    "FreightandTransportation": ("3", ""),
    "Water": ("3", ""),
    "Outsideofscopes": ("", ""),
}

AMBIGUOUS_EST_ROOTS = {"Water"}
FORBIDDEN_EST_ROOTS = {"PersonTravel"}

ELECTRICITY_ROOTS = {"OffSitePurchasedPower"}
COMBUSTION_ROOTS = {
    "StationaryCombustion",
    "MobileCombustion",
    "IndustrialProcessEmissions",
    "BusinessTravel",
    "EmployeeCommuting",
    "FreightAndTransportation",
    "FreightandTransportation",
}
NON_COMBUSTION_ROOTS = {
    "Waste",
    "Water",
    "RefrigerantsAndFugitiveGases",
    "RefrigerantsandFugitiveGases",
    "Outsideofscopes",
}
COMBUSTION_ROOTS_FOR_WTT_33 = {
    "StationaryCombustion",
    "MobileCombustion",
    "IndustrialProcessEmissions",
}
ELECTRICITY_3_3_LIFECYCLES = {"WTT", "TDLoss"}
FREIGHT_ROOTS_FOR_3_4 = {"FreightAndTransportation", "FreightandTransportation"}
SCOPE_2_METHODOLOGY_VALUES = ("Location", "Market")
METHODOLOGY_DUPLICATION_FILES = {
    "tools/Factor_set_mapping/IEA/output/IEA - Emission Factors_2025_ElectricPower.csv",
}

FLEET_NAME_MARKERS = (
    "managed assets-",
    "managed hgv",
    "managed vans",
    "managed cars",
    "managed motorbikes",
    "passenger vehicles -",
    "wtt- pass vehs & travel- land -",
)

FUEL_TOKEN_MAP = {
    "diesel": "Diesel",
    "petrol": "Petrol",
    "unknown": "Petrol",
    "hybrid": "Petrol",
    "plug-in hybrid electric vehicle": "PlugInHybridWithPetrol",
    "battery electric vehicle": "BatteryElectricVehicle",
    "bev": "BatteryElectricVehicle",
    "cng": "CompressedNaturalGas",
    "compressed natural gas": "CompressedNaturalGas",
    "lpg": "LiquidPetroleumGas",
    "lng": "NaturalGas",
    "liquefied natural gas": "NaturalGas",
}

SEGMENT_VALUE_MAP: dict[tuple[str, str], tuple[str, str]] = {
    ("Automobile", "Sedan"): ("decision_point_vehicle_sub_type", "Sedan"),
    ("Automobile", "Truck"): ("decision_point_vehicle_sub_type", "Truck"),
    ("Automobile", "Motorcycle"): ("decision_point_vehicle_sub_type", "Motorcycle"),
    ("Automobile", "Taxi"): ("decision_point_vehicle_sub_type", "Taxi"),
    ("Automobile", "Van"): ("decision_point_vehicle_sub_type", "Van"),
    ("Rail", "NationalRail"): ("decision_point_vehicle_sub_type", "NationalRail"),
    ("Rail", "LightRailAndTram"): ("decision_point_vehicle_sub_type", "LightRailAndTram"),
    ("Rail", "Subway"): ("decision_point_vehicle_sub_type", "Subway"),
    ("Rail", "InternationalRail"): ("decision_point_vehicle_sub_type", "InternationalRail"),
    ("Bus", "IntercityBus"): ("decision_point_vehicle_sub_type", "IntercityBus"),
    ("Bus", "LocalBus"): ("decision_point_vehicle_sub_type", "LocalBus"),
    ("Ferry", "PedestrianPassenger"): ("decision_point_vehicle_sub_type", "Pedestrian Passenger"),
    ("Ferry", "VehiclePassenger"): ("decision_point_vehicle_sub_type", "Vehicle Passenger"),
    ("Air", "ShortHaul"): ("decision_point_haul_length", "ShortHaul"),
    ("Air", "MediumHaul"): ("decision_point_haul_length", "MediumHaul"),
    ("Air", "LongHaul"): ("decision_point_haul_length", "LongHaul"),
}

CABIN_CLASS_MAP = {
    "AveragePassenger": "AveragePassenger",
    "Economy": "Economy",
    "PremiumEconomy": "PremiumEconomy",
    "Business": "Business",
    "FirstClass": "FirstClass",
}

BACKED_UP_FILES: set[Path] = set()


@dataclass
class PassResult:
    rows_in: int = 0
    rows_out: int = 0
    rows_modified: int = 0
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    def extend(self, other: "PassResult") -> None:
        self.rows_in += other.rows_in
        self.rows_out += other.rows_out
        self.rows_modified += other.rows_modified
        self.warnings.extend(other.warnings)
        self.errors.extend(other.errors)


def normalize_spaces(value: str) -> str:
    return " ".join((value or "").strip().split())


def canonical_est_root(est: str) -> str:
    value = normalize_spaces(est)
    if not value:
        return ""
    return value.split("_", 1)[0]


def derive_scope(est_root: str) -> tuple[str, str]:
    return EST_ROOT_TO_SCOPE.get(est_root, ("", ""))


def derive_scope_with_lifecycle(
    est_root: str,
    fuel_lifecycle: str,
    coverage_profile: str,
) -> tuple[str, str]:
    fuel_lifecycle = normalize_spaces(fuel_lifecycle)
    coverage_profile = normalize_spaces(coverage_profile)
    if est_root in COMBUSTION_ROOTS_FOR_WTT_33 and fuel_lifecycle == "WTT":
        return "3", "3"
    if est_root in ELECTRICITY_ROOTS and coverage_profile in ELECTRICITY_3_3_LIFECYCLES:
        return "3", "3"
    if est_root in FREIGHT_ROOTS_FOR_3_4:
        return "3", "4"
    return derive_scope(est_root)


def classify_est_root(est_root: str) -> str:
    if est_root in ELECTRICITY_ROOTS:
        return "electricity"
    if est_root in COMBUSTION_ROOTS:
        return "combustion"
    return "non_combustion"


def parse_fuel_token(ef_name: str) -> str | None:
    normalized = normalize_spaces(ef_name)
    lowered = normalized.lower()

    if "managed hgv" in lowered:
        return "Diesel"
    if "motorbike" in lowered:
        return "Petrol"

    if " - " not in normalized:
        return None
    token = normalized.rsplit(" - ", 1)[-1].strip().lower()
    return FUEL_TOKEN_MAP.get(token)


def provider_for_path(file_path: Path) -> str:
    rel_parts = file_path.relative_to(WORKSPACE_ROOT).parts
    factor_idx = rel_parts.index("Factor_set_mapping")
    return rel_parts[factor_idx + 1]


def matches_relative_path(file_path: Path, relative_path: str) -> bool:
    try:
        return file_path.relative_to(WORKSPACE_ROOT).as_posix() == Path(relative_path).as_posix()
    except ValueError:
        return False


def needs_methodology_duplication(file_path: Path) -> bool:
    return any(matches_relative_path(file_path, relative_path) for relative_path in METHODOLOGY_DUPLICATION_FILES)


def validation_dir_for_path(file_path: Path) -> Path:
    provider = provider_for_path(file_path)
    path = WORKSPACE_ROOT / "tools" / "Factor_set_mapping" / provider / "output" / "Validation"
    path.mkdir(parents=True, exist_ok=True)
    return path


def log_path_for(file_path: Path, filename: str) -> Path:
    return validation_dir_for_path(file_path) / filename


def write_log_lines(path: Path, lines: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    content = "\n".join(lines).rstrip()
    if content:
        content += "\n"
    path.write_text(content, encoding="utf-8")


def ensure_backup(file_path: Path, *, no_backup: bool, dry_run: bool) -> None:
    if no_backup or dry_run or file_path in BACKED_UP_FILES:
        return
    backup_path = file_path.with_suffix(file_path.suffix + ".bak")
    BACKED_UP_FILES.add(file_path)
    if backup_path.exists():
        return
    shutil.copy2(file_path, backup_path)


def resolve_file_path(path_value: str) -> Path:
    path = Path(path_value)
    if not path.is_absolute():
        path = WORKSPACE_ROOT / path
    return path.resolve()


def insert_columns_before_data_assets(columns: list[str], new_columns: list[str]) -> list[str]:
    result = list(columns)
    for column in new_columns:
        if column in result:
            continue
        insertion_index = next((idx for idx, value in enumerate(result) if value.startswith("data_asset_")), len(result))
        result.insert(insertion_index, column)
    return result


def apply_iea_methodology_duplication(df: pd.DataFrame) -> tuple[pd.DataFrame, PassResult, list[str]]:
    result = PassResult(rows_in=len(df), rows_out=len(df))
    log_lines: list[str] = []
    methodology_column = "decision_point_scope_2_methodology"
    ordered_columns = insert_columns_before_data_assets(
        [column for column in df.columns if column != methodology_column],
        [methodology_column],
    )
    if methodology_column not in df.columns:
        df[methodology_column] = ""
    if df.empty:
        return df.reindex(columns=ordered_columns, fill_value=""), result, log_lines

    identity_columns = [column for column in df.columns if column != methodology_column]
    methodology_sets: dict[tuple[str, ...], list[str]] = {}
    for row in df.to_dict(orient="records"):
        key = tuple(str(row.get(column, "")) for column in identity_columns)
        methodology_sets.setdefault(key, []).append(
            normalize_spaces(str(row.get(methodology_column, "")))
        )

    already_duplicated = all(
        len(values) == len(SCOPE_2_METHODOLOGY_VALUES)
        and tuple(values) == SCOPE_2_METHODOLOGY_VALUES
        for values in methodology_sets.values()
    )
    if already_duplicated:
        return df.reindex(columns=ordered_columns, fill_value=""), result, log_lines

    base_df = df.drop(columns=[methodology_column], errors="ignore").drop_duplicates().copy()
    output_rows: list[dict[str, str]] = []
    for row in base_df.to_dict(orient="records"):
        for methodology in SCOPE_2_METHODOLOGY_VALUES:
            duplicated_row = dict(row)
            duplicated_row[methodology_column] = methodology
            output_rows.append(duplicated_row)

    duplicated_df = pd.DataFrame(output_rows).reindex(columns=ordered_columns, fill_value="")
    result.rows_modified = len(base_df)
    result.rows_out = len(duplicated_df)
    log_lines.append(f"{len(base_df)} base rows expanded to {len(duplicated_df)} methodology rows")
    return duplicated_df, result, log_lines


def maybe_set_segment_value(
    row: dict[str, str],
    columns: list[str],
    column_name: str,
    value: str,
    trace: dict[str, Any],
) -> list[str]:
    added_columns: list[str] = []
    if column_name not in row:
        row[column_name] = ""
        if column_name not in columns:
            added_columns.append(column_name)
    current = normalize_spaces(row.get(column_name, ""))
    if not current:
        row[column_name] = value
        trace.setdefault("segments_moved", []).append(f"{column_name}={value}")
    else:
        trace.setdefault("segments_dropped_due_to_conflict", []).append(value)
    return added_columns


def route_person_travel_row(
    est: str,
    ef_name: str,
    row: dict[str, str],
    columns: list[str],
) -> tuple[list[dict[str, str]], dict[str, Any]]:
    trace: dict[str, Any] = {
        "rule_id": "",
        "reason": "",
        "segments_moved": [],
        "segments_dropped_due_to_conflict": [],
        "added_columns": [],
    }
    normalized_name = normalize_spaces(ef_name)
    lowered_name = normalized_name.lower()

    if any(marker in lowered_name for marker in FLEET_NAME_MARKERS):
        fuel = parse_fuel_token(normalized_name)
        if fuel:
            routed = dict(row)
            routed["EST"] = f"MobileCombustion_{fuel}"
            routed["decision_point_fuel_combustion_lifecycle"] = (
                "WTT" if normalized_name.startswith("WTT-") else "TTW"
            )
            if "decision_point_lifecycle_coverage_profile" not in routed:
                routed["decision_point_lifecycle_coverage_profile"] = ""
                if "decision_point_lifecycle_coverage_profile" not in columns:
                    trace["added_columns"].append("decision_point_lifecycle_coverage_profile")
            else:
                routed["decision_point_lifecycle_coverage_profile"] = ""
            if "decision_point_fuel_combustion_lifecycle" not in columns:
                trace["added_columns"].append("decision_point_fuel_combustion_lifecycle")
            trace["rule_id"] = "fleet"
            trace["reason"] = f"fleet marker + fuel {fuel}"
            return [routed], trace
        trace["reason"] = "fleet marker with no fuel token; falling through"

    if est == "PersonTravel_Hotel" or "Hotel stay" in normalized_name:
        routed = dict(row)
        routed["EST"] = "BusinessTravel_Hotel"
        trace["rule_id"] = "hotel"
        trace["reason"] = "hotel factor"
        return [routed], trace

    segments = est.split("_")
    if len(segments) < 2:
        trace["rule_id"] = "unmatched"
        trace["reason"] = "missing level-1 segment"
        return [], trace

    level1 = segments[1]
    if level1 not in {"Air", "Rail", "Bus", "Ferry", "Automobile"}:
        trace["rule_id"] = "unmatched"
        trace["reason"] = f"unknown level-1 segment {level1}"
        return [], trace

    results: list[dict[str, str]] = []
    targets = [f"BusinessTravel_{level1}", f"EmployeeCommuting_{level1}"]
    for target_est in targets:
        routed = dict(row)
        routed["EST"] = target_est
        added_columns: list[str] = []
        if len(segments) > 2:
            mapping = SEGMENT_VALUE_MAP.get((level1, segments[2]))
            if mapping:
                added_columns.extend(
                    maybe_set_segment_value(routed, columns, mapping[0], mapping[1], trace)
                )
        if level1 == "Air" and len(segments) > 3:
            cabin_value = CABIN_CLASS_MAP.get(segments[3])
            if cabin_value:
                added_columns.extend(
                    maybe_set_segment_value(
                        routed,
                        columns,
                        "decision_point_cabin_class",
                        cabin_value,
                        trace,
                    )
                )
        trace["added_columns"].extend(added_columns)
        results.append(routed)

    trace["rule_id"] = "duplicate"
    trace["reason"] = f"passenger travel {level1}"
    return results, trace


def apply_lifecycle_mutex(row: dict[str, str]) -> tuple[dict[str, str], dict[str, Any]]:
    updated = dict(row)
    est_root = canonical_est_root(updated.get("EST", ""))
    classification = classify_est_root(est_root)
    trace: dict[str, Any] = {"classification": classification, "cleared": []}

    fuel_col = "decision_point_fuel_combustion_lifecycle"
    elec_col = "decision_point_lifecycle_coverage_profile"

    if classification == "electricity":
        if normalize_spaces(updated.get(fuel_col, "")):
            updated[fuel_col] = ""
            trace["cleared"].append(fuel_col)
    elif classification == "combustion":
        if normalize_spaces(updated.get(elec_col, "")):
            updated[elec_col] = ""
            trace["cleared"].append(elec_col)
    else:
        if normalize_spaces(updated.get(fuel_col, "")):
            updated[fuel_col] = ""
            trace["cleared"].append(fuel_col)
        if normalize_spaces(updated.get(elec_col, "")):
            updated[elec_col] = ""
            trace["cleared"].append(elec_col)

    return updated, trace


def insert_scope_columns(df: pd.DataFrame) -> pd.DataFrame:
    if "scope" not in df.columns:
        insert_at = df.columns.get_loc("platform_ef_year") + 1 if "platform_ef_year" in df.columns else len(df.columns)
        df.insert(insert_at, "scope", "")
    if "scope_3_category" not in df.columns:
        insert_at = df.columns.get_loc("scope") + 1 if "scope" in df.columns else len(df.columns)
        df.insert(insert_at, "scope_3_category", "")
    return df


def rename_headers(header: list[str]) -> list[str]:
    return [COLUMN_RENAMES.get(column, column) for column in header]


def pass_headers_only(file_path: Path, *, dry_run: bool, no_backup: bool) -> PassResult:
    result = PassResult()
    with open(file_path, newline="", encoding="utf-8-sig") as handle:
        reader = csv.reader(handle)
        rows = list(reader)

    if not rows:
        return result

    original_header = rows[0]
    renamed_header = rename_headers(original_header)
    if renamed_header == original_header:
        return result

    result.rows_in = max(len(rows) - 1, 0)
    result.rows_out = result.rows_in
    result.rows_modified = result.rows_in
    if dry_run:
        return result

    ensure_backup(file_path, no_backup=no_backup, dry_run=dry_run)
    rows[0] = renamed_header
    with open(file_path, "w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.writer(handle)
        writer.writerows(rows)
    return result


def person_travel_unmatched_output(
    unmatched_rows: list[dict[str, str]],
    fieldnames: list[str],
    output_path: Path,
) -> None:
    if not unmatched_rows:
        if output_path.exists():
            output_path.unlink()
        return
    names = list(fieldnames)
    if "router_reason" not in names:
        names.append("router_reason")
    with open(output_path, "w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=names)
        writer.writeheader()
        for row in unmatched_rows:
            writer.writerow({name: row.get(name, "") for name in names})


def apply_person_travel_to_rows(
    rows: list[dict[str, str]],
    fieldnames: list[str],
) -> tuple[list[dict[str, str]], list[str], PassResult, list[str], list[dict[str, str]]]:
    result = PassResult(rows_in=len(rows))
    output_rows: list[dict[str, str]] = []
    updated_fieldnames = list(fieldnames)
    log_lines: list[str] = []
    unmatched_rows: list[dict[str, str]] = []

    for row in rows:
        est = normalize_spaces(row.get("EST", ""))
        ef_name = normalize_spaces(row.get("Emission Factor Name", ""))
        if not est.startswith("PersonTravel_"):
            output_rows.append(row)
            continue

        routed_rows, trace = route_person_travel_row(est, ef_name, row, updated_fieldnames)
        if not routed_rows:
            unmatched = dict(row)
            unmatched["router_reason"] = trace.get("reason", "unmatched")
            unmatched_rows.append(unmatched)
            output_rows.append(row)
            result.errors.append(f"{ef_name or est}: {trace.get('reason', 'unmatched')}")
            log_lines.append(f"UNMATCHED|{est}|{ef_name}|{trace.get('reason', '')}")
            continue

        updated_fieldnames = insert_columns_before_data_assets(
            updated_fieldnames,
            sorted(set(trace.get("added_columns", []))),
        )
        output_rows.extend(routed_rows)
        result.rows_modified += 1
        log_lines.append(
            "|".join(
                [
                    trace.get("rule_id", ""),
                    est,
                    ef_name,
                    ",".join(r.get("EST", "") for r in routed_rows),
                    ",".join(trace.get("segments_moved", [])),
                    ",".join(trace.get("segments_dropped_due_to_conflict", [])),
                ]
            )
        )

    result.rows_out = len(output_rows)
    return output_rows, updated_fieldnames, result, log_lines, unmatched_rows


def pass_person_travel(file_path: Path, *, dry_run: bool, no_backup: bool) -> PassResult:
    result = PassResult()
    with open(file_path, newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        fieldnames = reader.fieldnames or []
        rows = list(reader)

    if not fieldnames or "EST" not in fieldnames or "Emission Factor Name" not in fieldnames:
        result.rows_in = len(rows)
        result.rows_out = len(rows)
        return result

    (
        output_rows,
        updated_fieldnames,
        routed_result,
        log_lines,
        unmatched_rows,
    ) = apply_person_travel_to_rows(rows, fieldnames)
    result.extend(routed_result)

    validation_dir = validation_dir_for_path(file_path)
    write_log_lines(validation_dir / "person_travel_remap.log", log_lines)
    person_travel_unmatched_output(
        unmatched_rows,
        updated_fieldnames,
        validation_dir / "person_travel_unmatched.csv",
    )

    if rows == output_rows and updated_fieldnames == fieldnames:
        return result
    if dry_run:
        return result

    ensure_backup(file_path, no_backup=no_backup, dry_run=dry_run)
    with open(file_path, "w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=updated_fieldnames)
        writer.writeheader()
        for row in output_rows:
            writer.writerow({column: row.get(column, "") for column in updated_fieldnames})
    return result


def apply_scope_to_dataframe(df: pd.DataFrame, provider: str = "") -> tuple[pd.DataFrame, PassResult, list[str]]:
    result = PassResult(rows_in=len(df), rows_out=len(df))
    log_lines: list[str] = []
    df = insert_scope_columns(df)
    if "EST" not in df.columns:
        return df, result, log_lines

    for index in df.index:
        est_root = canonical_est_root(str(df.at[index, "EST"]))
        fuel_lifecycle = str(df.at[index, "decision_point_fuel_combustion_lifecycle"]) if "decision_point_fuel_combustion_lifecycle" in df.columns else ""
        coverage_profile = str(df.at[index, "decision_point_lifecycle_coverage_profile"]) if "decision_point_lifecycle_coverage_profile" in df.columns else ""
        derived_scope, derived_category = derive_scope_with_lifecycle(
            est_root,
            fuel_lifecycle,
            coverage_profile,
        )
        current_scope = normalize_spaces(str(df.at[index, "scope"]))
        current_category = normalize_spaces(str(df.at[index, "scope_3_category"]))
        if est_root not in EST_ROOT_TO_SCOPE:
            if est_root:
                result.warnings.append(f"Unknown EST root for scope derivation: {est_root}")
                log_lines.append(f"UNKNOWN|{est_root}|{df.at[index, 'EST']}")
            continue
        if current_scope != derived_scope or current_category != derived_category:
            df.at[index, "scope"] = derived_scope
            df.at[index, "scope_3_category"] = derived_category
            result.rows_modified += 1
            log_lines.append(
                f"{df.at[index, 'EST']}|{current_scope}/{current_category}|{derived_scope}/{derived_category}"
            )
    return df, result, log_lines


def pass_scope(file_path: Path, *, dry_run: bool, no_backup: bool) -> PassResult:
    df = pd.read_csv(file_path, dtype=str, keep_default_na=False)
    df, result, log_lines = apply_scope_to_dataframe(df, provider_for_path(file_path))
    write_log_lines(log_path_for(file_path, "scope_derivation.log"), log_lines)
    if dry_run or result.rows_modified == 0:
        return result
    ensure_backup(file_path, no_backup=no_backup, dry_run=dry_run)
    df.to_csv(file_path, index=False)
    return result


def apply_lifecycle_to_dataframe(df: pd.DataFrame) -> tuple[pd.DataFrame, PassResult, list[str]]:
    result = PassResult(rows_in=len(df), rows_out=len(df))
    log_lines: list[str] = []
    if "decision_point_fuel_combustion_lifecycle" not in df.columns:
        df["decision_point_fuel_combustion_lifecycle"] = ""
    if "decision_point_lifecycle_coverage_profile" not in df.columns:
        df["decision_point_lifecycle_coverage_profile"] = ""
    if "EST" not in df.columns:
        return df, result, log_lines

    for index in df.index:
        row = {column: str(df.at[index, column]) for column in df.columns}
        updated_row, trace = apply_lifecycle_mutex(row)
        cleared = trace.get("cleared", [])
        if cleared:
            for column in cleared:
                df.at[index, column] = updated_row[column]
            result.rows_modified += 1
            log_lines.append(
                f"{df.at[index, 'EST']}|{trace.get('classification', '')}|{','.join(cleared)}"
            )
    return df, result, log_lines


def pass_lifecycle(file_path: Path, *, dry_run: bool, no_backup: bool) -> PassResult:
    df = pd.read_csv(file_path, dtype=str, keep_default_na=False)
    df, result, log_lines = apply_lifecycle_to_dataframe(df)
    write_log_lines(log_path_for(file_path, "lifecycle_mutex.log"), log_lines)
    if dry_run or result.rows_modified == 0:
        return result
    ensure_backup(file_path, no_backup=no_backup, dry_run=dry_run)
    df.to_csv(file_path, index=False)
    return result


def reorder_final_columns(df: pd.DataFrame) -> pd.DataFrame:
    required_present = [column for column in REQUIRED_COLUMN_ORDER if column in df.columns]
    standard_decision_columns = [
        column
        for column in REQUIRED_COLUMN_ORDER
        if column.startswith("decision_point_") and column in df.columns
    ]
    extra_decision_columns = sorted(
        column
        for column in df.columns
        if column.startswith("decision_point_") and column not in standard_decision_columns
    )
    standard_data_asset_columns = [
        column
        for column in REQUIRED_COLUMN_ORDER
        if column.startswith("data_asset_") and column in df.columns
    ]
    extra_data_asset_columns = sorted(
        column
        for column in df.columns
        if column.startswith("data_asset_") and column not in standard_data_asset_columns
    )
    known_columns = set(required_present) | set(extra_decision_columns) | set(extra_data_asset_columns)
    unexpected_columns = sorted(column for column in df.columns if column not in known_columns)
    final_columns = []
    for column in required_present:
        if column.startswith("decision_point_") or column.startswith("data_asset_"):
            continue
        final_columns.append(column)
    final_columns.extend(standard_decision_columns)
    final_columns.extend(extra_decision_columns)
    final_columns.extend(standard_data_asset_columns)
    final_columns.extend(extra_data_asset_columns)
    final_columns.extend(unexpected_columns)
    return df[final_columns]


def pass_full(file_path: Path, provider: str, *, dry_run: bool, no_backup: bool) -> PassResult:
    result = PassResult()
    df = pd.read_csv(file_path, dtype=str, keep_default_na=False)
    result.rows_in = len(df)
    print(f"\nProcessing: {file_path}")
    print(f"  Original: {len(df)} rows, {len(df.columns)} columns")

    unnamed_cols = [column for column in df.columns if column.startswith("Unnamed") or column == ""]
    if unnamed_cols:
        df = df.drop(columns=unnamed_cols)
        result.rows_modified += len(df)
        print(f"  Removed {len(unnamed_cols)} empty/unnamed columns")

    renames_applied = {}
    for old_name, new_name in COLUMN_RENAMES.items():
        if old_name in df.columns:
            df = df.rename(columns={old_name: new_name})
            renames_applied[old_name] = new_name
    if renames_applied:
        print(f"  Renamed columns: {renames_applied}")

    if "data_asset_Business Entity_Location_Country" not in df.columns:
        for source_col in ["business_entity_location_country", "Country"]:
            if source_col in df.columns:
                df["data_asset_Business Entity_Location_Country"] = df[source_col]
                print(
                    "  Created data_asset_Business Entity_Location_Country "
                    f"from {source_col}"
                )
                break
    if provider == "EPAEFHUB" and "data_asset_Business Entity_Location_Country" not in df.columns:
        df["data_asset_Business Entity_Location_Country"] = "USA"
        print("  Created data_asset_Business Entity_Location_Country with constant USA")

    cols_to_drop = [column for column in df.columns if column in COLUMNS_TO_REMOVE]
    if cols_to_drop:
        df = df.drop(columns=cols_to_drop)
        print(f"  Removed {len(cols_to_drop)} helper columns: {cols_to_drop}")

    replacements_made = 0
    for old_val, new_val in VALUE_REPLACEMENTS.items():
        count = int((df == old_val).sum().sum())
        if count:
            df = df.replace(old_val, new_val)
            replacements_made += count
    if replacements_made:
        print(f"  Replaced {replacements_made} forbidden values")

    if needs_methodology_duplication(file_path):
        df, methodology_result, methodology_logs = apply_iea_methodology_duplication(df)
        result.extend(methodology_result)
        write_log_lines(log_path_for(file_path, "scope_2_methodology_duplication.log"), methodology_logs)
        if methodology_logs:
            print(f"  Expanded Scope 2 methodology rows: {methodology_logs[-1]}")

    if provider == "eGRID":
        before_dedup = len(df)
        df = df.drop_duplicates(subset=UNIQUE_KEY_COLUMNS, keep="first")
        after_dedup = len(df)
        if before_dedup != after_dedup:
            print(f"  Deduplicated: {before_dedup} -> {after_dedup} rows")

    records = df.to_dict(orient="records")
    fieldnames = list(df.columns)
    (
        routed_rows,
        routed_fieldnames,
        routed_result,
        route_logs,
        unmatched_rows,
    ) = apply_person_travel_to_rows(records, fieldnames)
    if route_logs:
        write_log_lines(log_path_for(file_path, "person_travel_remap.log"), route_logs)
    person_travel_unmatched_output(
        unmatched_rows,
        routed_fieldnames,
        log_path_for(file_path, "person_travel_unmatched.csv"),
    )
    result.extend(routed_result)
    df = pd.DataFrame(routed_rows)
    if routed_fieldnames:
        for column in routed_fieldnames:
            if column not in df.columns:
                df[column] = ""
        df = df[routed_fieldnames]

    df, scope_result, scope_logs = apply_scope_to_dataframe(df, provider)
    result.extend(scope_result)
    write_log_lines(log_path_for(file_path, "scope_derivation.log"), scope_logs)

    df, lifecycle_result, lifecycle_logs = apply_lifecycle_to_dataframe(df)
    result.extend(lifecycle_result)
    write_log_lines(log_path_for(file_path, "lifecycle_mutex.log"), lifecycle_logs)

    core_cols = {
        "Emission Factor Name",
        "EST",
        "Usage UOM",
        "platform_ef_year",
        "scope",
        "scope_3_category",
    }
    blank_cols = []
    for column in df.columns:
        if column in core_cols:
            continue
        if df[column].fillna("").astype(str).str.strip().eq("").all():
            blank_cols.append(column)
    if blank_cols:
        df = df.drop(columns=blank_cols)
        print(f"  Removed {len(blank_cols)} entirely blank columns: {blank_cols}")

    if "Emission Factor Name" in df.columns:
        before_rows = len(df)
        df = df[df["Emission Factor Name"].fillna("").astype(str).str.strip() != ""]
        if len(df) != before_rows:
            result.rows_modified += before_rows - len(df)

    df = reorder_final_columns(df)
    result.rows_out = len(df)
    if "EST" in df.columns:
        blank_est_count = int(df["EST"].fillna("").astype(str).str.strip().eq("").sum())
        if blank_est_count:
            result.warnings.append(f"Found {blank_est_count} rows with blank EST")
    if "Emission Factor Name" in df.columns:
        name_series = df["Emission Factor Name"].fillna("").astype(str).str.strip().str.upper()
        fuel_series = (
            df["decision_point_fuel_combustion_lifecycle"].fillna("").astype(str).str.strip()
            if "decision_point_fuel_combustion_lifecycle" in df.columns
            else pd.Series("", index=df.index)
        )
        coverage_series = (
            df["decision_point_lifecycle_coverage_profile"].fillna("").astype(str).str.strip()
            if "decision_point_lifecycle_coverage_profile" in df.columns
            else pd.Series("", index=df.index)
        )
        missing_lifecycle = name_series.str.startswith("WTT-") & fuel_series.eq("") & coverage_series.eq("")
        if int(missing_lifecycle.sum()):
            result.warnings.append(
                f"Found {int(missing_lifecycle.sum())} WTT-named rows with blank lifecycle columns"
            )

    if dry_run:
        return result

    ensure_backup(file_path, no_backup=no_backup, dry_run=dry_run)
    df.to_csv(file_path, index=False)
    print(f"  Final: {len(df)} rows, {len(df.columns)} columns")
    print(f"  Header: {','.join(df.columns)}")
    return result


def validate_csv(file_path: Path) -> list[str]:
    issues: list[str] = []
    df = pd.read_csv(file_path, dtype=str, keep_default_na=False)
    provider = provider_for_path(file_path)

    expected_start = [
        "Emission Factor Name",
        "EST",
        "Usage UOM",
        "platform_ef_year",
        "scope",
        "scope_3_category",
    ]
    actual_start = list(df.columns[:6])
    if actual_start != expected_start:
        issues.append(f"Header mismatch: expected {expected_start}, got {actual_start}")

    forbidden_values = ["N/A", "null", "-", "StandardOnly", "Not Applicable", "NotApplicable"]
    for col in df.columns:
        for forbidden in forbidden_values:
            if (df[col] == forbidden).any():
                issues.append(f"Forbidden value '{forbidden}' found in column '{col}'")

    exact_dupes = df.duplicated(keep=False)
    if exact_dupes.any():
        issues.append(f"Found {int(exact_dupes.sum())} exact duplicate rows")

    helper_columns_still_present = [col for col in df.columns if col in COLUMNS_TO_REMOVE or col == ""]
    if helper_columns_still_present:
        issues.append(f"Helper columns still present: {helper_columns_still_present}")

    allowed_scope = {"", "1", "2", "3"}
    allowed_scope_3_category = {""} | {str(value) for value in range(1, 16)}
    if "scope" not in df.columns:
        issues.append("Missing required column 'scope'")
    elif not df["scope"].astype(str).isin(allowed_scope).all():
        issues.append("Column 'scope' contains invalid values")

    if "scope_3_category" not in df.columns:
        issues.append("Missing required column 'scope_3_category'")
    elif not df["scope_3_category"].astype(str).isin(allowed_scope_3_category).all():
        issues.append("Column 'scope_3_category' contains invalid values")

    allowed_fuel_lifecycle = {"", "TTW", "WTT"}
    allowed_electric_lifecycle = {"", "Standard", "WTT", "TDLoss"}
    fuel_col = "decision_point_fuel_combustion_lifecycle"
    elec_col = "decision_point_lifecycle_coverage_profile"
    if fuel_col in df.columns and not df[fuel_col].astype(str).isin(allowed_fuel_lifecycle).all():
        issues.append(f"Column '{fuel_col}' contains invalid values")
    if elec_col in df.columns and not df[elec_col].astype(str).isin(allowed_electric_lifecycle).all():
        issues.append(f"Column '{elec_col}' contains invalid values")

    if "EST" in df.columns:
        for _, row in df.iterrows():
            est = str(row.get("EST", ""))
            est_root = canonical_est_root(est)
            if est_root in FORBIDDEN_EST_ROOTS:
                issues.append(f"Forbidden EST root '{est_root}' found in row '{est}'")

            if est_root in EST_ROOT_TO_SCOPE and est_root != "Outsideofscopes":
                if est_root not in AMBIGUOUS_EST_ROOTS:
                    expected_scope, expected_category = derive_scope_with_lifecycle(
                        est_root,
                        str(row.get(fuel_col, "")),
                        str(row.get(elec_col, "")),
                    )
                    if (
                        str(row.get("scope", "")) != expected_scope
                        or str(row.get("scope_3_category", "")) != expected_category
                    ):
                        issues.append(
                            f"Scope mismatch for EST '{est}': expected "
                            f"{expected_scope}/{expected_category}"
                        )

            if (
                normalize_spaces(str(row.get(fuel_col, "")))
                and normalize_spaces(str(row.get(elec_col, "")))
            ):
                issues.append(
                    f"Lifecycle mutex violated for EST '{est}'"
                )

    methodology_column = "decision_point_scope_2_methodology"
    if needs_methodology_duplication(file_path):
        if methodology_column not in df.columns:
            issues.append(f"Missing required column '{methodology_column}' for IEA ElectricPower")
        else:
            valid_methodologies = set(SCOPE_2_METHODOLOGY_VALUES)
            if not df[methodology_column].astype(str).isin(valid_methodologies).all():
                issues.append(
                    f"Column '{methodology_column}' contains invalid values for IEA ElectricPower"
                )
            identity_columns = [column for column in df.columns if column != methodology_column]
            methodology_sets: dict[tuple[str, ...], list[str]] = {}
            for row in df.to_dict(orient="records"):
                key = tuple(str(row.get(column, "")) for column in identity_columns)
                methodology_sets.setdefault(key, []).append(str(row.get(methodology_column, "")))
            invalid_groups = sum(
                1
                for values in methodology_sets.values()
                if tuple(values) != SCOPE_2_METHODOLOGY_VALUES
            )
            if invalid_groups:
                issues.append(
                    f"Found {invalid_groups} IEA ElectricPower row groups without both Location and Market variants"
                )

    for col in df.columns:
        if col.startswith("decision_point") and "-" in col:
            issues.append(f"Column '{col}' uses hyphens instead of underscores")
        if col.startswith("data_asset") and "-" in col:
            issues.append(f"Column '{col}' uses hyphens instead of underscores")

    if "EPAEFHUB" in str(file_path) and "data_asset_Business Entity_Location_Country" not in df.columns:
        issues.append("EPAEFHUB output is missing data_asset_Business Entity_Location_Country")

    return issues


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="CSV Template Compliance Cleanup")
    parser.add_argument("--provider", help="Restrict to one provider from PROVIDER_FILES")
    parser.add_argument("--file", help="Restrict to one file path (absolute or workspace-relative)")
    parser.add_argument("--dry-run", action="store_true", help="Print intended changes without writing")
    parser.add_argument("--no-backup", action="store_true", help="Do not create .bak snapshots")
    parser.add_argument("-v", "--verbose", action="store_true", help="Increase output verbosity")
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument("--headers-only", action="store_true", help="Run only header renames")
    mode_group.add_argument("--person-travel", action="store_true", help="Run only the PersonTravel router")
    mode_group.add_argument("--scope", action="store_true", help="Run only the scope derivation pass")
    mode_group.add_argument("--lifecycle", action="store_true", help="Run only the lifecycle mutex pass")
    mode_group.add_argument("--all", action="store_true", help="Run the full pipeline")
    return parser


def iter_files_for_mode(args: argparse.Namespace) -> list[Path]:
    if args.file:
        return [resolve_file_path(args.file)]

    if args.provider and args.provider not in PROVIDER_FILES:
        raise ValueError(
            f"Unknown provider: {args.provider}. Available providers: {', '.join(sorted(PROVIDER_FILES))}"
        )

    if args.person_travel:
        files = [WORKSPACE_ROOT / rel_path for rel_path in PERSON_TRAVEL_ONLY_FILES]
        for provider, rel_paths in PROVIDER_FILES.items():
            if args.provider and provider != args.provider:
                continue
            files.extend(WORKSPACE_ROOT / rel_path for rel_path in rel_paths)
        return files

    providers = (
        {args.provider: PROVIDER_FILES[args.provider]}
        if args.provider
        else PROVIDER_FILES
    )
    return [WORKSPACE_ROOT / rel_path for rel_paths in providers.values() for rel_path in rel_paths]


def summarize_issues(path_label: str, issues: list[str]) -> None:
    print("  VALIDATION ISSUES:")
    for issue in issues:
        print(f"    - {issue}")
    print(f"  {path_label}: {len(issues)} issues")


def main() -> None:
    parser = build_arg_parser()
    args = parser.parse_args()
    if not any([args.headers_only, args.person_travel, args.scope, args.lifecycle, args.all]):
        args.all = True

    print("=" * 60)
    print("CSV Template Compliance Cleanup")
    print("=" * 60)

    try:
        target_files = iter_files_for_mode(args)
    except ValueError as exc:
        parser.error(str(exc))
        return

    all_issues: dict[str, list[str]] = {}
    for file_path in target_files:
        if not file_path.exists():
            print(f"WARNING: File not found: {file_path}")
            continue

        rel_path = str(file_path.relative_to(WORKSPACE_ROOT))
        provider = provider_for_path(file_path)
        print(f"\n{'=' * 60}")
        print(f"Provider: {provider}")
        print(f"File: {rel_path}")
        print("=" * 60)

        if args.headers_only:
            result = pass_headers_only(file_path, dry_run=args.dry_run, no_backup=args.no_backup)
        elif args.person_travel:
            result = pass_person_travel(file_path, dry_run=args.dry_run, no_backup=args.no_backup)
        elif args.scope:
            result = pass_scope(file_path, dry_run=args.dry_run, no_backup=args.no_backup)
        elif args.lifecycle:
            result = pass_lifecycle(file_path, dry_run=args.dry_run, no_backup=args.no_backup)
        else:
            result = pass_full(file_path, provider, dry_run=args.dry_run, no_backup=args.no_backup)

        print(
            f"  Rows: {result.rows_in} -> {result.rows_out}; modified: {result.rows_modified}"
        )
        for warning in result.warnings:
            print(f"  WARNING: {warning}")
        for error in result.errors:
            print(f"  ERROR: {error}")

        should_validate = (args.all or args.lifecycle) and not args.dry_run and file_path not in {
            WORKSPACE_ROOT / rel_path for rel_path in PERSON_TRAVEL_ONLY_FILES
        }
        if should_validate:
            issues = validate_csv(file_path)
            if issues:
                all_issues[rel_path] = issues
                summarize_issues(rel_path, issues)
            else:
                print("  VALIDATION: PASSED")

        if result.errors:
            all_issues.setdefault(rel_path, []).extend(result.errors)

    print(f"\n{'=' * 60}")
    print("SUMMARY")
    print("=" * 60)
    print(f"Processed {len(target_files)} files")
    if all_issues:
        print(f"Files with issues: {len(all_issues)}")
        for path, issues in all_issues.items():
            print(f"  {path}: {len(issues)} issues")
        raise SystemExit(1)
    print("All files completed without blocking issues.")


if __name__ == "__main__":
    main()
