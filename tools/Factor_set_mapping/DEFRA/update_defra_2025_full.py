"""
Update DEFRA 2025 final output to align with current platform EF names.

This script does two things:
1. Upgrade EF names in the existing final output when the platform now
   requires an HHV/LHV suffix in the name itself.
2. Merge back rows from the parked platform-gap file only when the gap row's
   EF name now exists exactly in the platform reference.
"""

from __future__ import annotations

import csv
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent
WORKSPACE_ROOT = SCRIPT_DIR.parent.parent.parent

FULL_PATH = SCRIPT_DIR / "output" / "UK DESZN (ex-DEFRA)_2025_Full.csv"
GAPS_PATH = SCRIPT_DIR / "output" / "UK DESZN (ex-DEFRA)_2025_Full_removed_platform_gaps.csv"
PLATFORM_EF_PATH = WORKSPACE_ROOT / "reference_documentation" / "EmissionFactors.csv"

PLATFORM_SET_NAME = "UK DESZN (ex-DEFRA)"
PLATFORM_VERSION_NAME = "2025"
WTT_PASS_VEH_NAME_PREFIX = "WTT- pass vehs & travel- land -"
BUSINESS_TRAVEL_EST = "BusinessTravel_Automobile"
EMPLOYEE_COMMUTING_EST = "EmployeeCommuting_Automobile"

import sys

sys.path.insert(0, str(SCRIPT_DIR.parent))
from cleanup_csv_to_template import (
    apply_lifecycle_mutex,
    canonical_est_root,
    derive_scope_with_lifecycle,
)

FULL_OUTPUT_COLUMNS = [
    "Emission Factor Name",
    "EST",
    "Usage UOM",
    "platform_ef_year",
    "scope",
    "scope_3_category",
    "decision_point_fuel_combustion_lifecycle",
    "decision_point_lifecycle_coverage_profile",
    "decision_point_fuel_type",
    "decision_point_heating_value_type",
    "decision_point_vehicle_sub_type",
    "decision_point_vehicle_type",
    "decision_point_cabin_class",
    "decision_point_haul_length",
    "decision_point_radiative_forcing",
    "decision_point_disposal_route",
    "decision_point_material",
    "decision_point_homeworking",
    "data_asset_Business Entity_Location_Country",
]

GAPS_TO_OUTPUT_MAPPING = {
    "Emission Factor Name": "Emission Factor Name",
    "EST": "EST",
    "Usage UOM": "Usage UOM",
    "platform_ef_year": "platform_ef_year",
    "decision_point_fuel_combustion_lifecycle": "decision_point_lifecycle",
    "decision_point_fuel_type": "decision_point_fuel_type",
    "decision_point_vehicle_sub_type": "decision_point_vehicle_sub_type",
    "decision_point_vehicle_type": "decision_point_vehicle_type",
    "decision_point_cabin_class": "decision_point_cabin_class",
    "decision_point_haul_length": "decision_point_haul_length",
    "decision_point_radiative_forcing": "decision_point_radiative_forcing",
    "decision_point_disposal_route": "decision_point_disposal_route",
    "decision_point_material": "decision_point_material",
    "decision_point_homeworking": "decision_point_homeworking",
}


def _clean(value: object) -> str:
    return str(value or "").strip()


def load_csv_rows(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    last_error: Exception | None = None
    for encoding in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            with path.open("r", encoding=encoding, newline="") as handle:
                reader = csv.DictReader(handle)
                fieldnames = [field.strip() for field in (reader.fieldnames or [])]
                rows = []
                for raw_row in reader:
                    row = {key.strip(): _clean(value) for key, value in raw_row.items() if key is not None}
                    rows.append(row)
                return fieldnames, rows
        except UnicodeDecodeError as exc:
            last_error = exc
    raise ValueError(f"Could not decode {path}") from last_error


def load_platform_names(path: Path) -> set[str]:
    _, rows = load_csv_rows(path)
    names = set()
    for row in rows:
        if row.get("Set_Name") != PLATFORM_SET_NAME:
            continue
        if row.get("Version_Name") != PLATFORM_VERSION_NAME:
            continue
        name = _clean(row.get("Name"))
        if name:
            names.add(name)
    return names


def upgrade_full_row_name(row: dict[str, str], platform_names: set[str]) -> str:
    current_name = _clean(row.get("Emission Factor Name"))
    heating_value_type = _clean(row.get("decision_point_heating_value_type"))

    if heating_value_type in {"HHV", "LHV"}:
        candidate = f"{current_name} - {heating_value_type}"
        if candidate in platform_names:
            return candidate

    return current_name


def map_gap_row_to_output(row: dict[str, str]) -> dict[str, str]:
    mapped = {column: "" for column in FULL_OUTPUT_COLUMNS}
    for output_column, gaps_column in GAPS_TO_OUTPUT_MAPPING.items():
        mapped[output_column] = _clean(row.get(gaps_column))
    return finalize_output_row(mapped)


def dedupe_rows(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    seen: set[tuple[str, str, str]] = set()
    deduped: list[dict[str, str]] = []

    for row in rows:
        key = (
            _clean(row.get("Emission Factor Name")),
            _clean(row.get("EST")),
            _clean(row.get("Usage UOM")),
        )
        if key in seen:
            continue
        seen.add(key)
        deduped.append(row)

    return deduped


def finalize_output_row(row: dict[str, str]) -> dict[str, str]:
    finalized = {column: _clean(row.get(column)) for column in FULL_OUTPUT_COLUMNS}
    finalized["scope"], finalized["scope_3_category"] = derive_scope_with_lifecycle(
        canonical_est_root(finalized.get("EST", "")),
        finalized.get("decision_point_fuel_combustion_lifecycle", ""),
        finalized.get("decision_point_lifecycle_coverage_profile", ""),
    )
    finalized, _ = apply_lifecycle_mutex(finalized)
    return finalized


def duplicate_wtt_pass_veh_rows(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    """Add BusinessTravel and EmployeeCommuting twins for WTT pass-veh land rows."""
    expanded: list[dict[str, str]] = []

    for row in rows:
        expanded.append(row)

        emission_factor_name = _clean(row.get("Emission Factor Name"))
        est = _clean(row.get("EST"))
        if not emission_factor_name.startswith(WTT_PASS_VEH_NAME_PREFIX):
            continue
        if not est.startswith("MobileCombustion_"):
            continue

        for target_est in (BUSINESS_TRAVEL_EST, EMPLOYEE_COMMUTING_EST):
            twin = dict(row)
            twin["EST"] = target_est
            expanded.append(finalize_output_row(twin))

    return expanded


def write_full_rows(path: Path, rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=FULL_OUTPUT_COLUMNS,
            quoting=csv.QUOTE_ALL,
            lineterminator="\n",
        )
        writer.writeheader()
        for row in rows:
            writer.writerow({column: _clean(row.get(column)) for column in FULL_OUTPUT_COLUMNS})


def validate_output_rows(rows: list[dict[str, str]], platform_names: set[str]) -> list[str]:
    warnings: list[str] = []

    missing_platform_names = sorted(
        {
            _clean(row.get("Emission Factor Name"))
            for row in rows
            if _clean(row.get("Emission Factor Name")) not in platform_names
        }
    )
    if missing_platform_names:
        warnings.append(
            f"{len(missing_platform_names)} EF names still do not exist in platform reference."
        )

    duplicate_check = len(rows) - len(
        {
            (
                _clean(row.get("Emission Factor Name")),
                _clean(row.get("EST")),
                _clean(row.get("Usage UOM")),
            )
            for row in rows
        }
    )
    if duplicate_check:
        warnings.append(f"{duplicate_check} duplicate unique-key rows remain after dedupe.")

    return warnings


def main() -> None:
    platform_names = load_platform_names(PLATFORM_EF_PATH)

    full_header, full_rows = load_csv_rows(FULL_PATH)
    if full_header != FULL_OUTPUT_COLUMNS:
        raise ValueError(
            "Full output columns do not match expected template order.\n"
            f"Expected: {FULL_OUTPUT_COLUMNS}\n"
            f"Actual:   {full_header}"
        )

    updated_full_rows: list[dict[str, str]] = []
    updated_name_count = 0
    for row in full_rows:
        updated_row = {column: _clean(row.get(column)) for column in FULL_OUTPUT_COLUMNS}
        updated_name = upgrade_full_row_name(updated_row, platform_names)
        if updated_name != updated_row["Emission Factor Name"]:
            updated_name_count += 1
            updated_row["Emission Factor Name"] = updated_name
        updated_full_rows.append(finalize_output_row(updated_row))

    _, gap_rows = load_csv_rows(GAPS_PATH)
    eligible_gap_rows: list[dict[str, str]] = []
    for gap_row in gap_rows:
        if _clean(gap_row.get("Emission Factor Name")) not in platform_names:
            continue
        eligible_gap_rows.append(map_gap_row_to_output(gap_row))

    expanded_rows = duplicate_wtt_pass_veh_rows(updated_full_rows + eligible_gap_rows)
    twin_count = len(expanded_rows) - len(updated_full_rows) - len(eligible_gap_rows)
    merged_rows = dedupe_rows(expanded_rows)
    write_full_rows(FULL_PATH, merged_rows)

    warnings = validate_output_rows(merged_rows, platform_names)

    print(f"Loaded {len(platform_names):,} platform EF names for {PLATFORM_SET_NAME} {PLATFORM_VERSION_NAME}.")
    print(f"Updated {updated_name_count:,} Full.csv rows with HHV/LHV EF suffixes.")
    print(f"Found {len(eligible_gap_rows):,} directly mergeable rows in removed_platform_gaps.csv.")
    print(f"Duplicated WTT pass-veh rows: {twin_count:,} BusinessTravel/EmployeeCommuting twins added.")
    print(f"Wrote {len(merged_rows):,} rows to {FULL_PATH}.")
    if warnings:
        print("Warnings:")
        for warning in warnings:
            print(f"  - {warning}")
    else:
        print("Validation checks passed.")


if __name__ == "__main__":
    main()
