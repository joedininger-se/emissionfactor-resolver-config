"""
map_epa_stationary_combustion.py
=================================
Parse EPA Emission Factors Hub 2025 (Table 1: Stationary Combustion) and
produce a clean, platform-ready CSV/JSON output.

Usage
-----
    python map_epa_stationary_combustion.py --input <path_to_epa_csv> [--year 2025]

Outputs (written to ./output/)
-------------------------------
    epa_efhub_{year}_stationary_combustion.csv   — all rows
    epa_efhub_{year}_stationary_combustion.json  — same data, nulls for blanks
    epa_efhub_{year}_review_needed.csv           — LOW confidence rows only
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

# ---------------------------------------------------------------------------
# Path helpers
# ---------------------------------------------------------------------------
SCRIPT_DIR = Path(__file__).parent
RULES_DIR = SCRIPT_DIR / "rules"
OUTPUT_DIR = SCRIPT_DIR / "output"
MAPPING_CSV = SCRIPT_DIR / "epa_fuel_to_taxonomy_mapping.csv"

sys.path.insert(0, str(SCRIPT_DIR))
sys.path.insert(0, str(SCRIPT_DIR.parent))
from shared.uom_lookup import get_uom_code

from rules.rule_01_fuel_phase import (
    detect_phase_from_unit_header,
    PHASE_SOLID,
    PHASE_GASEOUS,
    PHASE_LIQUID,
)
from rules.rule_02_fuel_category import (
    normalise_category,
    is_category_header,
    KRAFT_CANONICAL,
)
from rules.rule_03_emission_factor_name import apply_emission_factor_name
from rules.rule_04_source_type_match import load_mapping_table, apply_source_type_match

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
PLATFORM_SOURCE = "EPAEFHub"

GHG_SPECS = [
    # (ghg_label, col_index_in_parsed_row, unit_prefix)
    ("CO2", "co2", "kg CO2"),
    ("CH4", "ch4", "g CH4"),
    ("N2O", "n2o", "g N2O"),
]

OUTPUT_COLUMNS = [
    "Emission Factor Name",
    "Fuel Phase",
    "Fuel Category",
    "Fuel Type",
    "Unit Type",
    "UOM",
    "UOM_Code",
    "CO2 EF Value",
    "CH4 EF Value",
    "N2O EF Value",
    "Heat Content (HHV)",
    "Lifecycle",
    "Emission Factor Source Type",
    "platform_ef_source",
    "platform_ef_year",
]


# ---------------------------------------------------------------------------
# Step 1 — Parse the EPA CSV
# ---------------------------------------------------------------------------

def _is_unit_header_row(row_cells: list[str]) -> bool:
    """
    A unit-header row contains a heat-content unit string in column D (index 3)
    and the per-mmBtu unit strings in columns E-G.
    Detected by the presence of 'mmBtu' in the heat content cell.
    """
    heat_cell = str(row_cells[3]).strip() if len(row_cells) > 3 else ""
    return "mmBtu" in heat_cell and "per" in heat_cell.lower()


def _clean_number(val: str) -> str:
    """Strip commas from numbers and return as string, or empty string."""
    cleaned = str(val).strip().replace(",", "")
    try:
        float(cleaned)
        return cleaned
    except (ValueError, TypeError):
        return ""


def parse_epa_stationary_combustion(filepath: str | Path) -> pd.DataFrame:
    """
    Parse EPA EF Hub CSV and extract Table 1 (Stationary Combustion).

    The file is a multi-table spreadsheet export. Data columns are offset
    by 2 blank columns on the left, so:
        col index 2 = Fuel Type
        col index 3 = Heat Content (HHV)
        col index 4 = CO2 per mmBtu
        col index 5 = CH4 per mmBtu
        col index 6 = N2O per mmBtu
        col index 7 = CO2 per physical unit
        col index 8 = CH4 per physical unit
        col index 9 = N2O per physical unit

    Returns a DataFrame with one row per fuel type, with columns:
        fuel_type, fuel_phase, fuel_category,
        heat_content, heat_content_unit,
        co2_per_mmbtu, ch4_per_mmbtu, n2o_per_mmbtu,
        co2_per_physical, ch4_per_physical, n2o_per_physical,
        physical_unit, is_kraft
    """
    # Read raw — no header, all strings
    raw = pd.read_csv(
        filepath,
        header=None,
        dtype=str,
        encoding="utf-8-sig",
        on_bad_lines="skip",
    ).fillna("")

    rows = raw.values.tolist()

    # --- Find Table 1 boundaries ---
    table1_start = None
    table1_end = None
    for i, row in enumerate(rows):
        joined = " ".join(str(c) for c in row)
        if table1_start is None and "Table 1" in joined and "Stationary Combustion" in joined:
            table1_start = i
        elif table1_start is not None and "Table 2" in joined:
            table1_end = i
            break

    if table1_start is None:
        raise ValueError("Could not find 'Table 1 Stationary Combustion' in the source file.")
    if table1_end is None:
        table1_end = len(rows)

    table_rows = rows[table1_start:table1_end]

    # --- Walk rows, tracking phase, category, and physical unit ---
    current_phase: str = ""
    current_category: str = ""
    current_physical_unit: str = ""
    current_heat_content_unit: str = ""

    fuel_records: list[dict] = []

    for row in table_rows:
        # Pad row to at least 10 cells
        while len(row) < 10:
            row.append("")

        fuel_cell = str(row[2]).strip()
        heat_cell = str(row[3]).strip()

        # Skip completely empty rows
        if not fuel_cell and not heat_cell:
            continue

        # Detect unit-header rows (phase transitions)
        if _is_unit_header_row(row):
            detected = detect_phase_from_unit_header(heat_cell)
            if detected:
                current_phase = detected
                current_heat_content_unit = heat_cell
                # Derive physical unit from phase
                if current_phase == PHASE_SOLID:
                    current_physical_unit = "short ton"
                elif current_phase == PHASE_GASEOUS:
                    current_physical_unit = "scf"
                elif current_phase == PHASE_LIQUID:
                    current_physical_unit = "gallon"
            continue

        # Detect sub-category header rows
        factor_cells = [row[3], row[4], row[5], row[6], row[7], row[8], row[9]]
        if is_category_header(fuel_cell, factor_cells):
            current_category = normalise_category(fuel_cell)
            continue

        # Skip rows before we've identified a phase or category
        if not current_phase or not current_category:
            continue

        # Skip the column-label header rows ("Fuel Type", "Heat Content (HHV)", etc.)
        if fuel_cell.lower() in ("fuel type", "fuel", "type"):
            continue

        # Data row — extract values
        heat_content = _clean_number(row[3])
        co2_mmbtu = _clean_number(row[4])
        ch4_mmbtu = _clean_number(row[5])
        n2o_mmbtu = _clean_number(row[6])
        co2_physical = _clean_number(row[7])
        ch4_physical = _clean_number(row[8])
        n2o_physical = _clean_number(row[9])

        # Must have at least one per-mmBtu factor to be a valid data row
        if not co2_mmbtu and not ch4_mmbtu and not n2o_mmbtu:
            continue

        is_kraft = (current_category == KRAFT_CANONICAL)

        fuel_records.append({
            "fuel_type": fuel_cell,
            "fuel_phase": current_phase,
            "fuel_category": current_category,
            "heat_content": heat_content,
            "heat_content_unit": current_heat_content_unit,
            "co2_per_mmbtu": co2_mmbtu,
            "ch4_per_mmbtu": ch4_mmbtu,
            "n2o_per_mmbtu": n2o_mmbtu,
            "co2_per_physical": co2_physical,
            "ch4_per_physical": ch4_physical,
            "n2o_per_physical": n2o_physical,
            "physical_unit": current_physical_unit,
            "is_kraft": is_kraft,
        })

    return pd.DataFrame(fuel_records)


# ---------------------------------------------------------------------------
# Step 2 — Expand each fuel row into output rows
# ---------------------------------------------------------------------------

def _build_uom(unit_type: str, physical_unit: str) -> str:
    """
    Build a single UOM string for the row.
    e.g. "mmBtu", "short ton", "scf", "gallon"
    """
    if unit_type == "per mmBtu":
        return "mmBtu"
    return physical_unit


def expand_to_output_rows(
    fuel_df: pd.DataFrame,
    mapping_table: pd.DataFrame,
    year: int | str,
) -> list[dict]:
    """
    Produce one output row per fuel per unit type:
      - Row 1: per mmBtu  (CO2, CH4, N2O values as separate columns)
      - Row 2: per physical unit  (CO2, CH4, N2O values as separate columns)
                — skipped for Kraft Pulping Liquor (no physical unit data)

    Returns a list of dicts, each representing one output row.
    """
    output_rows: list[dict] = []

    for _, fuel in fuel_df.iterrows():
        fuel_type = fuel["fuel_type"]
        fuel_phase = fuel["fuel_phase"]
        fuel_category = fuel["fuel_category"]
        is_kraft = fuel["is_kraft"]
        physical_unit = fuel["physical_unit"]

        taxonomy = apply_source_type_match(fuel_type, mapping_table)
        ef_name = apply_emission_factor_name(fuel_category, fuel_type, year)

        base = {
            "Emission Factor Name": ef_name,
            "Fuel Phase": fuel_phase,
            "Fuel Category": fuel_category,
            "Fuel Type": fuel_type,
            "Heat Content (HHV)": "HHV",
            "Lifecycle": "TTW",
            "Emission Factor Source Type": taxonomy["emission_factor_source_type"],
            "platform_ef_source": PLATFORM_SOURCE,
            "platform_ef_year": str(year),
        }

        # --- Per-mmBtu row ---
        output_rows.append({
            **base,
            "Unit Type": "per mmBtu",
            "UOM": "mmBtu",
            "UOM_Code": get_uom_code("mmBtu"),
            "CO2 EF Value": fuel["co2_per_mmbtu"],
            "CH4 EF Value": fuel["ch4_per_mmbtu"],
            "N2O EF Value": fuel["n2o_per_mmbtu"],
        })

        # --- Per-physical-unit row (skip for Kraft Pulping Liquor) ---
        if not is_kraft:
            output_rows.append({
                **base,
                "Unit Type": f"per {physical_unit}",
                "UOM": physical_unit,
                "UOM_Code": get_uom_code(physical_unit),
                "CO2 EF Value": fuel["co2_per_physical"],
                "CH4 EF Value": fuel["ch4_per_physical"],
                "N2O EF Value": fuel["n2o_per_physical"],
            })

    return output_rows


# ---------------------------------------------------------------------------
# Step 3 — Validation
# ---------------------------------------------------------------------------

def validate_output(output_df: pd.DataFrame, fuel_df: pd.DataFrame) -> list[str]:
    """
    Run validation checks and return a list of warning strings.
    An empty list means all checks passed.
    """
    warnings: list[str] = []

    # Expected row count: 2 rows per standard fuel (per mmBtu + per physical unit),
    # 1 row per Kraft fuel (per mmBtu only)
    standard_fuels = len(fuel_df[~fuel_df["is_kraft"]])
    kraft_fuels = len(fuel_df[fuel_df["is_kraft"]])
    expected_rows = (standard_fuels * 2) + (kraft_fuels * 1)
    actual_rows = len(output_df)
    if actual_rows != expected_rows:
        warnings.append(
            f"Row count mismatch: expected {expected_rows} "
            f"({standard_fuels} standard x2 + {kraft_fuels} Kraft x1), "
            f"got {actual_rows}"
        )

    # No blank CO2 EF values on per-mmBtu rows (CO2 is always present)
    mmbtu_rows = output_df[output_df["Unit Type"] == "per mmBtu"]
    blank_co2 = mmbtu_rows["CO2 EF Value"].eq("").sum()
    if blank_co2:
        warnings.append(f"{blank_co2} per-mmBtu rows have blank CO2 EF Value")

    # Kraft rows should only have per-mmBtu unit type
    kraft_rows = output_df[output_df["Fuel Category"] == KRAFT_CANONICAL]
    kraft_physical = kraft_rows[~kraft_rows["Unit Type"].str.startswith("per mmBtu")]
    if len(kraft_physical):
        warnings.append(
            f"{len(kraft_physical)} Kraft Pulping Liquor rows have per-physical-unit entries (unexpected)"
        )

    return warnings


# ---------------------------------------------------------------------------
# Step 4 — Write outputs
# ---------------------------------------------------------------------------

def write_outputs(output_df: pd.DataFrame, year: int | str) -> None:
    """Write CSV and JSON to the output directory."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    base = f"epa_efhub_{year}_stationary_combustion"

    # Main CSV
    csv_path = OUTPUT_DIR / f"{base}.csv"
    output_df[OUTPUT_COLUMNS].to_csv(csv_path, index=False, encoding="utf-8-sig")
    print(f"  Written: {csv_path}")

    # JSON — replace empty strings with None (serialises as null)
    json_path = OUTPUT_DIR / f"{base}.json"
    json_records = (
        output_df[OUTPUT_COLUMNS]
        .replace("", None)
        .to_dict(orient="records")
    )
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(json_records, f, indent=2, ensure_ascii=False)
    print(f"  Written: {json_path}")


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Map EPA EF Hub stationary combustion data to platform format."
    )
    parser.add_argument(
        "--input",
        required=True,
        help="Path to the EPA EF Hub CSV file (e.g. ghg-emission-factors-hub-2025.csv)",
    )
    parser.add_argument(
        "--year",
        default=2025,
        type=int,
        help="Publication year of the EPA EF Hub file (default: 2025)",
    )
    parser.add_argument(
        "--mapping",
        default=str(MAPPING_CSV),
        help=f"Path to the fuel taxonomy mapping CSV (default: {MAPPING_CSV})",
    )
    args = parser.parse_args()

    input_path = Path(args.input)
    if not input_path.exists():
        print(f"ERROR: Input file not found: {input_path}", file=sys.stderr)
        sys.exit(1)

    mapping_path = Path(args.mapping)
    if not mapping_path.exists():
        print(f"ERROR: Mapping file not found: {mapping_path}", file=sys.stderr)
        sys.exit(1)

    print(f"\n{'='*60}")
    print(f"EPA EF Hub Stationary Combustion Mapper")
    print(f"{'='*60}")
    print(f"  Input : {input_path}")
    print(f"  Year  : {args.year}")
    print(f"  Mapping: {mapping_path}")
    print()

    # 1. Parse
    print("Step 1: Parsing source CSV...")
    fuel_df = parse_epa_stationary_combustion(input_path)
    print(f"  Found {len(fuel_df)} fuel types")
    phase_counts = fuel_df["fuel_phase"].value_counts().to_dict()
    for phase, count in sorted(phase_counts.items()):
        print(f"    {phase}: {count} fuels")

    # 2. Load mapping table
    print("\nStep 2: Loading taxonomy mapping table...")
    mapping_table = load_mapping_table(mapping_path)
    print(f"  Loaded {len(mapping_table)} mapping entries")

    # 3. Expand to output rows
    print("\nStep 3: Expanding to output rows...")
    output_rows = expand_to_output_rows(fuel_df, mapping_table, args.year)
    output_df = pd.DataFrame(output_rows)
    print(f"  Generated {len(output_df)} output rows")

    # 4. Validate
    print("\nStep 4: Validating output...")
    warnings = validate_output(output_df, fuel_df)
    if warnings:
        for w in warnings:
            print(f"  WARNING: {w}")
    else:
        print("  All validation checks passed.")

    # 5. Write outputs
    print("\nStep 5: Writing output files...")
    write_outputs(output_df, args.year)

    print(f"\n{'='*60}")
    print("Done.")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    main()
