"""
build_stationary_combustion.py
==============================
Takes defra_2025_mapped.csv, enriches the Activity Name (column L) by
concatenating it with the matching hierarchy from the Data Asset list
(Level 0 > Level 1 > Level 2 > Level 3), then filters to Stationary
Combustion rows only and writes a new output file.

Usage:
    python build_stationary_combustion.py
"""

import re
import sys
import pandas as pd
from pathlib import Path

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
SCRIPT_DIR = Path(__file__).parent
REPO_ROOT = SCRIPT_DIR.parent.parent.parent  # c:/ef_set_mapping

sys.path.insert(0, str(SCRIPT_DIR.parent))
from shared.uom_lookup import get_uom_code

MAPPED_CSV = SCRIPT_DIR / "output" / "defra_2025_mapped.csv"
DATA_ASSET_CSV = REPO_ROOT / "reference_documentation" / "Copy of Data Asset list with levels.csv"
OUTPUT_CSV = SCRIPT_DIR / "output" / "defra_2025_stationary_combustion.csv"


# ---------------------------------------------------------------------------
# Normalisation helpers
# ---------------------------------------------------------------------------

def normalise(s: str) -> str:
    """Lower-case, strip spaces, remove underscores and hyphens for fuzzy matching."""
    return re.sub(r"[\s_\-]", "", str(s or "")).lower()


# ---------------------------------------------------------------------------
# Build lookup: normalised Level 1 -> full hierarchy string
# ---------------------------------------------------------------------------

def build_hierarchy_lookup(asset_df: pd.DataFrame) -> dict:
    """
    Returns a dict mapping normalised(Level 1) -> hierarchy string.
    Hierarchy is built as: Level 0 > Level 1 [> Level 2 [> Level 3]]
    Only non-empty levels are included.
    """
    lookup: dict[str, list[str]] = {}  # norm_key -> list of hierarchy strings (may have L2/L3 variants)

    for _, row in asset_df.iterrows():
        l0 = str(row.get("Level 0", "") or "").strip()
        l1 = str(row.get("Level 1", "") or "").strip()
        l2 = str(row.get("Level 2", "") or "").strip()
        l3 = str(row.get("Level 3", "") or "").strip()

        if not l1:
            continue

        parts = [p for p in [l0, l1, l2, l3] if p]
        hierarchy = " > ".join(parts)
        key = normalise(l1)

        if key not in lookup:
            lookup[key] = []
        lookup[key].append((l0, hierarchy))

    return lookup


# ---------------------------------------------------------------------------
# Match Activity Name to hierarchy
# ---------------------------------------------------------------------------

def match_hierarchy(activity_name: str, lookup: dict, target_level0: str = None) -> str | None:
    """
    Try to find a matching hierarchy for the given activity_name.
    If target_level0 is given, prefer entries where Level 0 == target_level0.
    Returns the hierarchy string or None if no match found.
    """
    key = normalise(activity_name)
    entries = lookup.get(key)
    if not entries:
        return None

    if target_level0:
        # Prefer entries matching the target Level 0
        preferred = [h for l0, h in entries if l0 == target_level0]
        if preferred:
            return preferred[0]

    return entries[0][1]


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    print("Loading files...")
    mapped_df = pd.read_csv(MAPPED_CSV, dtype=str, keep_default_na=False)
    asset_df = pd.read_csv(DATA_ASSET_CSV, dtype=str, keep_default_na=False)

    print(f"  Mapped CSV:      {len(mapped_df):,} rows")
    print(f"  Data Asset list: {len(asset_df):,} rows")

    # Build hierarchy lookup from Data Asset list
    lookup = build_hierarchy_lookup(asset_df)
    print(f"  Unique Level 1 keys in lookup: {len(lookup):,}")

    # ---------------------------------------------------------------------------
    # Enrich Activity Name with hierarchy
    # ---------------------------------------------------------------------------
    def enrich_activity_name(row: pd.Series) -> str:
        activity_name = str(row.get("Activity Name", "") or "").strip()
        if not activity_name or activity_name in ("N/A", "Unknown"):
            return activity_name

        # Try to match against the Data Asset list, preferring Stationary Combustion
        hierarchy = match_hierarchy(activity_name, lookup, target_level0="Stationary Combustion")

        # If no SC match, try any match
        if hierarchy is None:
            hierarchy = match_hierarchy(activity_name, lookup)

        if hierarchy:
            return hierarchy

        # No match found — return original value unchanged
        return activity_name

    print("\nEnriching Activity Name with hierarchy...")
    mapped_df["Activity Name"] = mapped_df.apply(enrich_activity_name, axis=1)

    # Add UOM_Code by resolving the UOM (Simple) label
    mapped_df["UOM_Code"] = mapped_df["UOM (Simple)"].apply(get_uom_code)

    # ---------------------------------------------------------------------------
    # Filter to Stationary Combustion
    # Stationary Combustion rows are those where Activity Name starts with
    # "Stationary Combustion" (after enrichment), OR where the DEFRA Level 1
    # is "Fuels" and Scope is "Scope 1" (direct combustion).
    # We use the Activity Name prefix as the primary filter since that reflects
    # the Data Asset hierarchy.
    # ---------------------------------------------------------------------------
    print("\nFiltering to Stationary Combustion rows...")

    sc_mask = mapped_df["Activity Name"].str.startswith("Stationary Combustion", na=False)
    sc_df = mapped_df[sc_mask].copy()

    print(f"  Stationary Combustion rows: {len(sc_df):,} (of {len(mapped_df):,} total)")

    if len(sc_df) == 0:
        print("\n  WARNING: No Stationary Combustion rows found after enrichment.")
        print("  Checking what Activity Name values exist for fuel rows...")
        fuel_rows = mapped_df[mapped_df["Level 1"].str.lower().str.contains("fuel", na=False)]
        print(f"  Sample Activity Names for fuel rows:\n{fuel_rows['Activity Name'].value_counts().head(20)}")
        return

    # ---------------------------------------------------------------------------
    # Write output
    # ---------------------------------------------------------------------------
    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    sc_df.to_csv(OUTPUT_CSV, index=False)
    print(f"\nWritten: {OUTPUT_CSV}")
    print(f"  Rows: {len(sc_df):,}")

    # Summary of Activity Names in the output
    print("\nActivity Name distribution (top 20):")
    for val, cnt in sc_df["Activity Name"].value_counts().head(20).items():
        print(f"  {cnt:>5}  {val}")


if __name__ == "__main__":
    main()
