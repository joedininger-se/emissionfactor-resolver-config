"""
condense_ghg_units.py
=====================
Reads the final DEFRA export and removes the individual per-gas breakdown rows
(kg CO2e of CO2 per unit, kg CO2e of CH4 per unit, kg CO2e of N2O per unit),
keeping only the single combined "kg CO2e" total row for each activity / UOM
combination.

Input:  output/UK DESZN (ex-DEFRA)_2025_Full.csv
Output: output/UK DESZN (ex-DEFRA)_2025_Full.csv
"""

from pathlib import Path

import pandas as pd


SCRIPT_DIR = Path(__file__).parent
INPUT_FILE = SCRIPT_DIR / "output" / "UK DESZN (ex-DEFRA)_2025_Full.csv"
OUTPUT_FILE = INPUT_FILE
KEEP_GHG_UNIT = "kg CO2e"


def main() -> None:
    df = pd.read_csv(INPUT_FILE, dtype=str, keep_default_na=False, encoding="utf-8-sig")

    if "GHG/Unit" not in df.columns:
        raise ValueError(f"Required column 'GHG/Unit' not found in {INPUT_FILE}")

    before = len(df)
    df_condensed = df[df["GHG/Unit"].str.strip() == KEEP_GHG_UNIT].copy()
    after = len(df_condensed)

    temp_output = OUTPUT_FILE.with_suffix(".tmp.csv")
    df_condensed.to_csv(temp_output, index=False, encoding="utf-8-sig")
    temp_output.replace(OUTPUT_FILE)

    print(f"Rows before condensing: {before}")
    print(f"Rows after condensing:  {after}")
    print(f"Removed:                {before - after}")
    print(f"Kept GHG/Unit value:    {KEEP_GHG_UNIT}")
    print(f"Output written to:      {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
