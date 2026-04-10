"""
map_defra_decision_points.py
============================
Main entry point for the DEFRA decision point mapping pipeline.

Usage:
    python map_defra_decision_points.py --input <path_to_csv_or_xlsx> --year 2025

Outputs (written to ./output/ by default):
    defra_<year>_mapped.csv          — full enriched output
    defra_<year>_mapped.json         — platform ingestion format
    defra_<year>_review_needed.csv   — LOW confidence rows for manual review
    defra_<year>_unique_combos.csv   — Phase 1 taxonomy audit file
"""

import argparse
import json
import os
import sys
from pathlib import Path

import pandas as pd

# Add parent directory to path so rules can be imported when running from any cwd
SCRIPT_DIR = Path(__file__).parent
sys.path.insert(0, str(SCRIPT_DIR))

from rules.rule_01_lifecycle import (
    apply_fuel_combustion_lifecycle,
    apply_lifecycle_coverage_profile,
    detect_defra_lifecycle_signal,
    is_combustion_activity,
    is_power_activity,
)
from rules.rule_02_activity_name import apply_activity_name
from rules.rule_03_vehicle_type import apply_vehicle_type, apply_vehicle_type_api
from rules.rule_04_usage_uom import apply_usage_uom
from rules.rule_05_material import apply_material
from rules.rule_06_disposal_route import apply_disposal_route
from rules.rule_07_haul_length import apply_haul_length
from rules.rule_08_cabin_class import apply_cabin_class
from rules.rule_09_ferry_passenger_type import apply_ferry_passenger_type
from rules.rule_10_car_rail_bus_type import apply_sub_type
from rules.rule_11_country import apply_country
from rules.rule_12_homeworking import apply_homeworking
from rules.rule_13_radiative_forcing import apply_radiative_forcing
from rules.ef_name_normalization import normalize_emission_factor_name

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

DECISION_POINT_COLUMNS = [
    "Platform Name",
    "decision_point_fuel_combustion_lifecycle",
    "decision_point_lifecycle_coverage_profile",
    "Activity Name",
    "Vehicle Type",
    "Usage UOM",
    "Material",
    "Disposal Route",
    "Haul Length",
    "Cabin Class",
    "Vehicle Sub-type",
    "Country",
    "Homeworking",
    "Radiative Forcing",
    "Context_Key",
    "Activity Type",
]

PLATFORM_COLUMNS = [
    "platform_ef_source",
    "platform_ef_year",
    "mapping_confidence",
    "mapping_notes",
]

# Columns required in the source file (flexible — we handle missing ones gracefully)
REQUIRED_SOURCE_COLUMNS = ["Level 1", "Level 2"]

# ---------------------------------------------------------------------------
# Platform Name builder
# ---------------------------------------------------------------------------

def build_platform_name(row: pd.Series) -> str:
    """Concatenate Level 1-4 with ' - ' separator, omitting empty/null levels."""
    parts = []
    for col in ["Level 1", "Level 2", "Level 3", "Level 4"]:
        val = row.get(col, "")
        if pd.notna(val) and str(val).strip():
            parts.append(str(val).strip())
    return " - ".join(parts)


# ---------------------------------------------------------------------------
# Confidence scoring
# ---------------------------------------------------------------------------

def assess_confidence(result: dict) -> str:
    """
    HIGH   = all decision point columns assigned via deterministic exact match
    MEDIUM = at least one column assigned via partial/fuzzy match (CONTAINS logic)
    LOW    = any decision point column is None/empty after all rules

    In practice we flag LOW when Activity Name or Vehicle Type is a fallback
    concatenation (contains ' - ') rather than a canonical label.
    """
    notes = []

    activity_name = result.get("Activity Name", "")
    vehicle_type = result.get("Vehicle Type", "")
    fuel_lifecycle = result.get("decision_point_fuel_combustion_lifecycle", "")
    coverage_profile = result.get("decision_point_lifecycle_coverage_profile", "")
    legacy_lifecycle = result.get("_defra_lifecycle_signal", "")

    # Check for unresolved fallbacks
    if " - " in str(activity_name) and activity_name not in [
        "Road Freight (HGV)", "Road Freight (Van)", "Sea Freight", "Air Freight",
        "Purchased Heat / Steam",
    ]:
        notes.append(f"Activity Name fell back to concatenation: '{activity_name}'")

    if not fuel_lifecycle and not coverage_profile and not legacy_lifecycle:
        notes.append("Lifecycle decision points not applicable")

    if not activity_name or activity_name == "Unknown":
        notes.append("Activity Name is unknown")
        return "LOW"

    if notes:
        return "MEDIUM", "; ".join(notes)

    return "HIGH"


def assess_confidence_with_notes(result: dict):
    """
    Returns (confidence, notes) tuple.

    HIGH   = all key decision points resolved deterministically
    MEDIUM = Lifecycle is N/A (GWP/unit-conversion rows where lifecycle doesn't apply)
    LOW    = Platform Name is empty/unknown (Level 1 not recognised by any rule)
    """
    notes = []

    platform_name = result.get("Platform Name", "")
    fuel_lifecycle = result.get("decision_point_fuel_combustion_lifecycle", "")
    coverage_profile = result.get("decision_point_lifecycle_coverage_profile", "")
    legacy_lifecycle = result.get("_defra_lifecycle_signal", "")

    if not platform_name or platform_name == "Unknown":
        notes.append("Platform Name is unknown — Level 1 not recognized")
        return "LOW", "; ".join(notes)

    if not fuel_lifecycle and not coverage_profile and not legacy_lifecycle:
        notes.append("Lifecycle decision points not applicable — GWP or unit-conversion row")
        return "MEDIUM", "; ".join(notes)

    return "HIGH", ""


# ---------------------------------------------------------------------------
# Row mapper
# ---------------------------------------------------------------------------

def map_row(row: pd.Series, ef_year: int) -> dict:
    """Apply all decision point rules to a single row and return enriched dict."""
    result = row.to_dict()

    # Core decision points
    lifecycle_signal = detect_defra_lifecycle_signal(row)
    fuel_combustion_lifecycle = apply_fuel_combustion_lifecycle(row)
    lifecycle_coverage_profile = apply_lifecycle_coverage_profile(row)
    vehicle_type = apply_vehicle_type(row)
    vehicle_type_api = apply_vehicle_type_api(row)

    result["Platform Name"] = build_platform_name(row)
    result.pop("Lifecycle", None)
    result.pop("decision_point_lifecycle", None)
    result["decision_point_fuel_combustion_lifecycle"] = fuel_combustion_lifecycle
    result["decision_point_lifecycle_coverage_profile"] = lifecycle_coverage_profile
    result["_defra_lifecycle_signal"] = lifecycle_signal
    result["Vehicle Type"] = vehicle_type
    result["Vehicle Type API"] = vehicle_type_api
    result["Usage UOM"] = apply_usage_uom(row)
    # Drop the source "Usage UoM" abstract category column (e.g. "any mass uom") —
    # Usage UOM (direct copy of UOM (Simple)) is the specific, correct value
    result.pop("Usage UoM", None)
    result["Material"] = apply_material(row)
    result["Disposal Route"] = apply_disposal_route(row)
    result["Haul Length"] = apply_haul_length(row)
    result["Cabin Class"] = apply_cabin_class(row)
    # Condense Ferry Passenger Type + Car/Rail/Bus sub-type into a single column
    ferry_subtype = apply_ferry_passenger_type(row)
    vehicle_subtype = apply_sub_type(row, vehicle_type)
    result["Vehicle Sub-type"] = ferry_subtype if ferry_subtype != "N/A" else vehicle_subtype
    # Remove the old separate columns if they were carried over from the source row
    result.pop("Ferry Passenger Type", None)
    result.pop("Car Type or Rail Type or Bus Type", None)
    result["Country"] = apply_country(row)
    result["Homeworking"] = apply_homeworking(row)
    result["Radiative Forcing"] = apply_radiative_forcing(row, lifecycle_signal)
    result["Platform Name"] = normalize_emission_factor_name(row, result["Platform Name"])

    # Retain existing Context_Key and Activity Type if present, else default to N/A
    result["Context_Key"] = str(row.get("Context_Key", "") or "").strip() or "N/A"
    result["Activity Type"] = str(row.get("Activity Type", "") or "").strip() or "N/A"

    # Platform integration columns
    result["platform_ef_source"] = "DEFRA"
    result["platform_ef_year"] = ef_year

    confidence, notes = assess_confidence_with_notes(result)
    result["mapping_confidence"] = confidence
    result["mapping_notes"] = notes
    result.pop("_defra_lifecycle_signal", None)

    return result


# ---------------------------------------------------------------------------
# I/O helpers
# ---------------------------------------------------------------------------

def _detect_header_row(path: str, ext: str) -> int:
    """
    Detect which row contains the actual column headers.
    Some DEFRA exports have a title row before the real headers.
    Returns the 0-based row index to use as header.
    """
    if ext == ".csv":
        import csv
        with open(path, encoding="cp1252", errors="replace") as f:
            reader = csv.reader(f)
            for i, row in enumerate(reader):
                # The real header row contains "Level 1" or "ID"
                row_lower = [c.strip().lower() for c in row]
                if "level 1" in row_lower or "id" in row_lower:
                    return i
    return 0


def load_input(input_path: str) -> pd.DataFrame:
    """Load CSV or Excel input file into a DataFrame."""
    path = Path(input_path)
    if not path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    ext = path.suffix.lower()
    if ext == ".csv":
        header_row = _detect_header_row(input_path, ext)
        if header_row > 0:
            print(f"  Detected header on row {header_row + 1} (skipping {header_row} title row(s))")
        for encoding in ("utf-8-sig", "cp1252", "latin-1"):
            try:
                df = pd.read_csv(input_path, dtype=str, keep_default_na=False, header=header_row, encoding=encoding)
                if encoding != "utf-8-sig":
                    print(f"  Encoding detected: {encoding}")
                break
            except UnicodeDecodeError:
                continue
        else:
            raise ValueError(f"Could not decode {input_path} with utf-8, cp1252, or latin-1 encodings")
    elif ext in (".xlsx", ".xls"):
        df = pd.read_excel(input_path, dtype=str, keep_default_na=False)
    else:
        raise ValueError(f"Unsupported file format: {ext}. Use .csv or .xlsx")

    # Normalize column names (strip whitespace)
    df.columns = [c.strip() for c in df.columns]

    # Alias common column name variants
    # Note: only alias "UOM (Simple)" — do NOT alias GHG/Unit to Column Text
    # because some exports have both (Column Text = fuel type, GHG/Unit = GHG metric)
    column_aliases = {
        "UOM (Simple)": ["UOM", "Unit", "Unit of Measure", "UoM"],
    }
    for canonical, aliases in column_aliases.items():
        if canonical not in df.columns:
            for alias in aliases:
                if alias in df.columns:
                    df = df.rename(columns={alias: canonical})
                    print(f"  Column alias: '{alias}' -> '{canonical}'")
                    break

    # Drop rows that are entirely empty or look like sub-headers
    df = df[df.iloc[:, 0].str.strip().ne("") & df.iloc[:, 0].notna()]
    df = df[~df.iloc[:, 0].str.lower().str.startswith("id", na=False).eq(False) | df.iloc[:, 0].str.lower().ne("id")]

    # Check required columns
    missing = [c for c in REQUIRED_SOURCE_COLUMNS if c not in df.columns]
    if missing:
        available = list(df.columns)
        raise ValueError(
            f"Input file is missing required columns: {missing}\n"
            f"Available columns: {available}"
        )

    print(f"Loaded {len(df):,} rows from {path.name}")
    return df


def write_outputs(mapped_df: pd.DataFrame, output_dir: str, year: int):
    """Write all four output files."""
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    prefix = f"defra_{year}"

    # 1. Full enriched CSV
    csv_path = out / f"{prefix}_mapped.csv"
    mapped_df.to_csv(csv_path, index=False)
    print(f"  Written: {csv_path} ({len(mapped_df):,} rows)")

    # 2. Platform ingestion JSON
    # Replace "N/A" with null and "Global" Country with "" for clean ingestion
    json_path = out / f"{prefix}_mapped.json"
    records = mapped_df.to_dict(orient="records")
    for record in records:
        for k, v in record.items():
            if v == "N/A":
                record[k] = None
            elif k == "Country" and v == "Global":
                record[k] = ""
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2, ensure_ascii=False, default=str)
    print(f"  Written: {json_path} ({len(records):,} records)")

    # 3. Review-needed CSV (LOW confidence rows)
    review_df = mapped_df[mapped_df["mapping_confidence"] == "LOW"]
    review_path = out / f"{prefix}_review_needed.csv"
    review_df.to_csv(review_path, index=False)
    print(f"  Written: {review_path} ({len(review_df):,} LOW-confidence rows)")

    # 4. Unique taxonomy combos (Phase 1 audit)
    combo_cols = [c for c in ["Scope", "Level 1", "Level 2", "Level 3", "Level 4", "Column Text"] if c in mapped_df.columns]
    combos_df = mapped_df[combo_cols].drop_duplicates().sort_values(combo_cols)
    combos_path = out / f"{prefix}_unique_combos.csv"
    combos_df.to_csv(combos_path, index=False)
    print(f"  Written: {combos_path} ({len(combos_df):,} unique combinations)")


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------

def run_validation(df: pd.DataFrame) -> list[str]:
    """Run post-mapping validation checks. Returns list of warning strings."""
    warnings = []

    total = len(df)

    def check(condition_series, message):
        count = condition_series.sum()
        if count > 0:
            warnings.append(f"  WARN [{count:,}/{total:,}]: {message}")

    # No NULLs allowed in key columns
    for col in ["Platform Name", "Vehicle Type"]:
        if col in df.columns:
            check(df[col].isna() | (df[col] == ""), f"'{col}' is empty/null")

    fuel_col = "decision_point_fuel_combustion_lifecycle"
    coverage_col = "decision_point_lifecycle_coverage_profile"

    if fuel_col in df.columns:
        check(
            df[fuel_col].ne("") & ~df[fuel_col].isin({"TTW", "WTT"}),
            f"'{fuel_col}' contains values outside TTW/WTT",
        )

    if coverage_col in df.columns:
        check(
            df[coverage_col].ne("") & ~df[coverage_col].isin({"Standard", "WTT", "TDLoss"}),
            f"'{coverage_col}' contains values outside Standard/WTT/TDLoss",
        )

    if fuel_col in df.columns and coverage_col in df.columns:
        check(
            df[fuel_col].ne("") & df[coverage_col].ne(""),
            "Both lifecycle decision point columns are populated on the same row",
        )

    power_applicable = pd.Series([is_power_activity(row) for _, row in df.iterrows()], index=df.index)
    combustion_applicable = pd.Series([is_combustion_activity(row) for _, row in df.iterrows()], index=df.index)

    if coverage_col in df.columns:
        check(
            power_applicable & df[coverage_col].eq(""),
            f"'{coverage_col}' is empty for an applicable power row",
        )
        check(
            ~power_applicable & df[coverage_col].ne(""),
            f"'{coverage_col}' is populated for a non-power row",
        )

    if fuel_col in df.columns:
        check(
            combustion_applicable & ~power_applicable & df[fuel_col].eq(""),
            f"'{fuel_col}' is empty for an applicable combustion row",
        )
        check(
            ~combustion_applicable & df[fuel_col].ne(""),
            f"'{fuel_col}' is populated for a non-combustion row",
        )

    # RF=Yes must have lifecycle signal != WTT
    if "Radiative Forcing" in df.columns and fuel_col in df.columns:
        check(
            (df["Radiative Forcing"] == "Yes") & (df[fuel_col] == "WTT"),
            "Radiative Forcing=Yes but fuel combustion lifecycle=WTT (should never happen)"
        )

    # Cabin Class != N/A must have Vehicle Type = Aircraft
    if "Cabin Class" in df.columns and "Vehicle Type" in df.columns:
        check(
            (df["Cabin Class"] != "N/A") & (df["Vehicle Type"] != "Aircraft"),
            "Cabin Class set but Vehicle Type != Aircraft"
        )

    # Vehicle Sub-type ferry values must have Vehicle Type = Ferry
    ferry_subtypes = {"Foot passenger", "Passenger with vehicle", "Average passenger"}
    if "Vehicle Sub-type" in df.columns and "Vehicle Type" in df.columns:
        check(
            df["Vehicle Sub-type"].isin(ferry_subtypes) & (df["Vehicle Type"] != "Ferry"),
            "Vehicle Sub-type is a ferry type but Vehicle Type != Ferry"
        )

    # Disposal Route != N/A must be waste rows
    if "Disposal Route" in df.columns and "Level 1" in df.columns:
        check(
            (df["Disposal Route"] != "N/A") & (~df["Level 1"].str.lower().str.contains("waste", na=False)),
            "Disposal Route set but Level 1 is not waste disposal"
        )

    # Material != N/A must be material rows
    if "Material" in df.columns and "Level 1" in df.columns:
        check(
            (df["Material"] != "N/A") & (~df["Level 1"].str.lower().str.contains("material", na=False)),
            "Material set but Level 1 is not material use"
        )

    # Homeworking = Yes must be homeworking rows
    if "Homeworking" in df.columns and "Level 1" in df.columns:
        check(
            (df["Homeworking"] == "Yes") & (~df["Level 1"].str.lower().str.contains("homeworking", na=False)),
            "Homeworking=Yes but Level 1 is not Homeworking"
        )

    # LOW confidence check
    if "mapping_confidence" in df.columns:
        low_count = (df["mapping_confidence"] == "LOW").sum()
        low_pct = low_count / total * 100 if total > 0 else 0
        if low_pct > 2:
            warnings.append(f"  WARN: {low_count:,} LOW-confidence rows ({low_pct:.1f}%) — exceeds 2% threshold")
        else:
            warnings.append(f"  INFO: {low_count:,} LOW-confidence rows ({low_pct:.1f}%) — within 2% threshold")

    return warnings


# ---------------------------------------------------------------------------
# Summary stats
# ---------------------------------------------------------------------------

def print_summary(df: pd.DataFrame):
    """Print distribution summary for key decision point columns."""
    print("\n--- Mapping Summary ---")
    print(f"Total rows: {len(df):,}")

    for col in [
        "decision_point_fuel_combustion_lifecycle",
        "decision_point_lifecycle_coverage_profile",
        "mapping_confidence",
    ]:
        if col in df.columns:
            print(f"\n{col} distribution:")
            for val, cnt in df[col].value_counts().items():
                print(f"  {val}: {cnt:,} ({cnt/len(df)*100:.1f}%)")

    if "Vehicle Type" in df.columns:
        print("\nVehicle Type distribution (top 10):")
        for val, cnt in df["Vehicle Type"].value_counts().head(10).items():
            print(f"  {val}: {cnt:,}")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Map DEFRA flat file rows to platform decision point columns."
    )
    parser.add_argument(
        "--input", "-i",
        required=True,
        help="Path to the DEFRA flat file (.csv or .xlsx)"
    )
    parser.add_argument(
        "--year", "-y",
        type=int,
        default=2025,
        help="DEFRA publication year (default: 2025)"
    )
    parser.add_argument(
        "--output", "-o",
        default=str(SCRIPT_DIR / "output"),
        help="Output directory (default: ./output/)"
    )
    args = parser.parse_args()

    print(f"\n=== DEFRA Decision Point Mapper ===")
    print(f"Input:  {args.input}")
    print(f"Year:   {args.year}")
    print(f"Output: {args.output}")
    print()

    # Phase 1: Load
    df = load_input(args.input)

    # Phase 1: Taxonomy audit
    combo_cols = [c for c in ["Scope", "Level 1", "Level 2", "Level 3", "Level 4", "Column Text"] if c in df.columns]
    combos = df[combo_cols].drop_duplicates()
    print(f"Unique taxonomy combinations: {len(combos):,}")

    # Phase 3+4: Apply rules row by row
    print("\nApplying decision point rules...")
    mapped_records = [map_row(row, args.year) for _, row in df.iterrows()]
    mapped_df = pd.DataFrame(mapped_records)

    # Phase 5: Validation
    print("\nRunning validation checks...")
    validation_warnings = run_validation(mapped_df)
    for w in validation_warnings:
        print(w)

    # Summary
    print_summary(mapped_df)

    # Phase 6: Write outputs
    print(f"\nWriting outputs to {args.output}/")
    write_outputs(mapped_df, args.output, args.year)

    print("\nDone.")


if __name__ == "__main__":
    main()
