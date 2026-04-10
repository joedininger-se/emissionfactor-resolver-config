"""
Rule 04 - Emission Factor Source Type Match
Looks up the platform taxonomy path for a given EPA fuel type using the
explicit mapping table (epa_fuel_to_taxonomy_mapping.csv).

Returns a formatted taxonomy path string:
  "Stationary Combustion / {Level1}"           (when Level2 is blank)
  "Stationary Combustion / {Level1} / {Level2}" (when Level2 is populated)

Also returns the mapping_confidence and mapping_notes from the table.
"""

from __future__ import annotations

import pandas as pd
from pathlib import Path


def load_mapping_table(mapping_csv_path: str | Path) -> pd.DataFrame:
    """
    Load the epa_fuel_to_taxonomy_mapping.csv into a DataFrame.
    Indexed by epa_fuel_type for fast lookup.
    """
    df = pd.read_csv(mapping_csv_path, dtype=str).fillna("")
    df["epa_fuel_type"] = df["epa_fuel_type"].str.strip()
    return df.set_index("epa_fuel_type")


def apply_source_type_match(
    fuel_type: str,
    mapping_table: pd.DataFrame,
) -> dict:
    """
    Look up the taxonomy mapping for a given EPA fuel type.

    Parameters
    ----------
    fuel_type : str
        Exact fuel name from the EPA source file.
    mapping_table : pd.DataFrame
        Loaded mapping table, indexed by epa_fuel_type.

    Returns
    -------
    dict with keys:
        emission_factor_source_type : str  — formatted taxonomy path
        taxonomy_level_0            : str
        taxonomy_level_1            : str
        taxonomy_level_2            : str
        mapping_confidence          : str  — HIGH / MEDIUM / LOW
        mapping_notes               : str
    """
    key = fuel_type.strip()
    if key not in mapping_table.index:
        return {
            "emission_factor_source_type": "Stationary Combustion",
            "taxonomy_level_0": "Stationary Combustion",
            "taxonomy_level_1": "",
            "taxonomy_level_2": "",
            "mapping_confidence": "LOW",
            "mapping_notes": f"No mapping found for fuel type: {fuel_type!r}",
        }

    row = mapping_table.loc[key]
    level_0 = row.get("taxonomy_level_0", "Stationary Combustion").strip()
    level_1 = row.get("taxonomy_level_1", "").strip()
    level_2 = row.get("taxonomy_level_2", "").strip()
    confidence = row.get("mapping_confidence", "LOW").strip()
    notes = row.get("mapping_notes", "").strip()

    # Build the formatted taxonomy path
    parts = [p for p in [level_0, level_1, level_2] if p]
    taxonomy_path = " / ".join(parts)

    return {
        "emission_factor_source_type": taxonomy_path,
        "taxonomy_level_0": level_0,
        "taxonomy_level_1": level_1,
        "taxonomy_level_2": level_2,
        "mapping_confidence": confidence,
        "mapping_notes": notes,
    }
