"""
CSV Template Compliance Cleanup Script

Transforms provider CSV files to comply with TEMPLATE_STANDARDS.md.
Run from workspace root: python tools/Factor_set_mapping/cleanup_csv_to_template.py
"""

import sys
from pathlib import Path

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
    "AustralianGovernment": [
        "tools/Factor_set_mapping/AustralianGovernment/output/AustralianGovernment_2025_Full.csv",
        "tools/Factor_set_mapping/AustralianGovernment/output/AustralianGovernment_2025_RefrigerantsAndFugitive.csv",
    ],
}


def process_csv(file_path: Path, provider: str) -> None:
    print(f"\nProcessing: {file_path}")

    df = pd.read_csv(file_path, dtype=str, keep_default_na=False)
    print(f"  Original: {len(df)} rows, {len(df.columns)} columns")

    unnamed_cols = [c for c in df.columns if c.startswith("Unnamed") or c == ""]
    if unnamed_cols:
        df = df.drop(columns=unnamed_cols)
        print(f"  Removed {len(unnamed_cols)} empty/unnamed columns")

    renames_applied = {}
    for old_name, new_name in COLUMN_RENAMES.items():
        if old_name in df.columns:
            df = df.rename(columns={old_name: new_name})
            renames_applied[old_name] = new_name
    if renames_applied:
        print(f"  Renamed columns: {renames_applied}")

    if "data_asset_Business Entity_Location_Country" not in df.columns:
        country_source_columns = [
            "business_entity_location_country",
            "Country",
        ]
        for source_col in country_source_columns:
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

    cols_to_drop = [c for c in df.columns if c in COLUMNS_TO_REMOVE]
    if cols_to_drop:
        df = df.drop(columns=cols_to_drop)
        print(f"  Removed {len(cols_to_drop)} helper columns: {cols_to_drop}")

    replacements_made = 0
    for old_val, new_val in VALUE_REPLACEMENTS.items():
        count = (df == old_val).sum().sum()
        if count:
            df = df.replace(old_val, new_val)
            replacements_made += int(count)
    if replacements_made:
        print(f"  Replaced {replacements_made} forbidden values")

    if provider == "eGRID":
        before_dedup = len(df)
        df = df.drop_duplicates(subset=UNIQUE_KEY_COLUMNS, keep="first")
        after_dedup = len(df)
        if before_dedup != after_dedup:
            print(f"  Deduplicated: {before_dedup} -> {after_dedup} rows")

    core_cols = {"Emission Factor Name", "EST", "Usage UOM", "platform_ef_year"}
    blank_cols = []
    for col in df.columns:
        if col in core_cols:
            continue
        if df[col].fillna("").astype(str).str.strip().eq("").all():
            blank_cols.append(col)
    if blank_cols:
        df = df.drop(columns=blank_cols)
        print(f"  Removed {len(blank_cols)} entirely blank columns: {blank_cols}")

    if "Emission Factor Name" in df.columns:
        df = df[df["Emission Factor Name"].fillna("").astype(str).str.strip() != ""]

    final_cols = [c for c in REQUIRED_COLUMN_ORDER if c in df.columns]
    extra_cols = [c for c in df.columns if c not in final_cols]
    if extra_cols:
        print(f"  WARNING: Unexpected columns found: {extra_cols}")
        final_cols.extend(sorted(extra_cols))
    df = df[final_cols]

    df.to_csv(file_path, index=False)
    print(f"  Final: {len(df)} rows, {len(df.columns)} columns")
    print(f"  Header: {','.join(df.columns)}")


def validate_csv(file_path: Path) -> list[str]:
    issues: list[str] = []
    df = pd.read_csv(file_path, dtype=str, keep_default_na=False)

    expected_start = ["Emission Factor Name", "EST", "Usage UOM", "platform_ef_year"]
    actual_start = list(df.columns[:4])
    if actual_start != expected_start:
        issues.append(f"Header mismatch: expected {expected_start}, got {actual_start}")

    forbidden_values = ["N/A", "null", "-", "StandardOnly", "Not Applicable", "NotApplicable"]
    for col in df.columns:
        for forbidden in forbidden_values:
            if (df[col] == forbidden).any():
                issues.append(f"Forbidden value '{forbidden}' found in column '{col}'")

    dupes = df.duplicated(subset=UNIQUE_KEY_COLUMNS, keep=False)
    if dupes.any():
        issues.append(f"Found {int(dupes.sum())} duplicate rows by unique key")

    helper_columns_still_present = [c for c in df.columns if c in COLUMNS_TO_REMOVE or c == ""]
    if helper_columns_still_present:
        issues.append(f"Helper columns still present: {helper_columns_still_present}")

    for col in df.columns:
        if col.startswith("decision_point") and "-" in col:
            issues.append(f"Column '{col}' uses hyphens instead of underscores")
        if col.startswith("data_asset") and "-" in col:
            issues.append(f"Column '{col}' uses hyphens instead of underscores")

    if "EPAEFHUB" in str(file_path) and "data_asset_Business Entity_Location_Country" not in df.columns:
        issues.append("EPAEFHUB output is missing data_asset_Business Entity_Location_Country")

    return issues


def main() -> None:
    print("=" * 60)
    print("CSV Template Compliance Cleanup")
    print("=" * 60)

    all_issues: dict[str, list[str]] = {}
    selected_provider: str | None = None

    if len(sys.argv) > 1:
        if len(sys.argv) != 3 or sys.argv[1] != "--provider":
            print("Usage: python tools/Factor_set_mapping/cleanup_csv_to_template.py [--provider PROVIDER]")
            sys.exit(1)
        selected_provider = sys.argv[2]
        if selected_provider not in PROVIDER_FILES:
            print(f"Unknown provider: {selected_provider}")
            print(f"Available providers: {', '.join(sorted(PROVIDER_FILES))}")
            sys.exit(1)

    providers_to_process = (
        {selected_provider: PROVIDER_FILES[selected_provider]}
        if selected_provider
        else PROVIDER_FILES
    )

    for provider, files in providers_to_process.items():
        print(f"\n{'=' * 60}")
        print(f"Provider: {provider}")
        print("=" * 60)

        for rel_path in files:
            file_path = WORKSPACE_ROOT / rel_path
            if not file_path.exists():
                print(f"WARNING: File not found: {file_path}")
                continue

            process_csv(file_path, provider)

            issues = validate_csv(file_path)
            if issues:
                all_issues[rel_path] = issues
                print("  VALIDATION ISSUES:")
                for issue in issues:
                    print(f"    - {issue}")
            else:
                print("  VALIDATION: PASSED")

    print(f"\n{'=' * 60}")
    print("SUMMARY")
    print("=" * 60)
    total_files = sum(len(files) for files in providers_to_process.values())
    print(f"Processed {total_files} files")
    if all_issues:
        print(f"Files with issues: {len(all_issues)}")
        for path, issues in all_issues.items():
            print(f"  {path}: {len(issues)} issues")
    else:
        print("All files passed validation!")


if __name__ == "__main__":
    main()
