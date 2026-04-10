"""
condense_to_co2e_totals.py
==========================
Reads defra_2025_stationary_combustion_corrected.csv and removes the
individual per-gas breakdown rows (kg CO2e of CO2 per unit, kg CO2e of CH4
per unit, kg CO2e of N2O per unit), keeping only the single combined
"kg CO2e" total row for each activity / UOM combination.

Also merges in the "decision_point__fuel_combustion_lifecycle" column from
defra_2025_mapped.csv, matched on
Level 1 + Level 2 + Level 3 + UOM (Simple) + GHG/Unit.

Input:  output/defra_2025_stationary_combustion_corrected.csv
        output/defra_2025_mapped.csv
Output: output/defra_2025_stationary_combustion_condensed.csv
"""

import sys
import pandas as pd
from pathlib import Path

SCRIPT_DIR      = Path(__file__).parent
sys.path.insert(0, str(SCRIPT_DIR.parent))
from shared.uom_lookup import get_uom_code

INPUT_FILE      = SCRIPT_DIR / "output" / "defra_2025_stationary_combustion_corrected.csv"
LIFECYCLE_FILE  = SCRIPT_DIR / "output" / "defra_2025_mapped.csv"
OUTPUT_FILE     = SCRIPT_DIR / "output" / "defra_2025_stationary_combustion_condensed.csv"

JOIN_KEYS = ["Level 1", "Level 2", "Level 3", "UOM (Simple)", "GHG/Unit"]

# Keep only the kg CO2e total rows
df = pd.read_csv(INPUT_FILE)
before = len(df)
df_condensed = df[df["GHG/Unit"] == "kg CO2e"].copy()
after = len(df_condensed)

# Build a deduplicated lifecycle lookup from the stationary combustion file
df_lc = pd.read_csv(LIFECYCLE_FILE)
lifecycle_lookup = (
    df_lc[JOIN_KEYS + ["Lifecycle"]]
    .drop_duplicates(subset=JOIN_KEYS)
)

# Merge lifecycle into the condensed file
df_condensed = df_condensed.merge(lifecycle_lookup, on=JOIN_KEYS, how="left")

# Rename to match our decision_point naming convention
df_condensed = df_condensed.rename(columns={"Lifecycle": "decision_point__fuel_combustion_lifecycle"})

# Reorder: insert lifecycle right after EST
cols = df_condensed.columns.tolist()
cols.remove("decision_point__fuel_combustion_lifecycle")
insert_at = cols.index("EST") + 1
cols.insert(insert_at, "decision_point__fuel_combustion_lifecycle")
df_condensed = df_condensed[cols]

unmatched = df_condensed["decision_point__fuel_combustion_lifecycle"].isna().sum()

# Add UOM_Code column by resolving each UOM (Simple) label to its canonical code
df_condensed["UOM_Code"] = df_condensed["UOM (Simple)"].apply(get_uom_code)
uom_unmatched = (df_condensed["UOM_Code"] == "").sum()

df_condensed.to_csv(OUTPUT_FILE, index=False)

print(f"Rows before condensing: {before}")
print(f"Rows after condensing:  {after}")
print(f"Removed:                {before - after}")
print(f"Unmatched lifecycle:    {unmatched}")
print(f"Unmatched UOM codes:    {uom_unmatched}")
print(f"Output written to: {OUTPUT_FILE}")
