"""
apply_taxonomy_names.py

Reads defra_2025_stationary_combustion_corrected.csv and rewrites the
`EST` column (platform taxonomy name) and adds a `taxonomy_level1`
column using the canonical taxonomy names from the mapping table.

Mapping rules
-------------
- For fuels with an exact or approximate match, the EST is rewritten to
  "Stationary Combustion-{taxonomy_level1}" (with Level 2 appended where
  the taxonomy uses a sub-level, e.g. Biomass > Wood).
- For fuels that are no_match (new taxonomy entries needed), the EST is
  rewritten to "Stationary Combustion-{proposed_taxonomy_name}" and a
  `taxonomy_status` column is set to "NEW_TAXONOMY_REQUIRED".
- For approximate matches, `taxonomy_status` is set to "APPROXIMATE_MATCH".
- For exact matches, `taxonomy_status` is set to "MAPPED".

Output
------
  output/defra_2025_stationary_combustion_taxonomy_mapped.csv
"""

import csv
import os

INPUT_FILE = os.path.join(
    os.path.dirname(__file__),
    "output",
    "defra_2025_stationary_combustion_corrected.csv",
)

OUTPUT_FILE = os.path.join(
    os.path.dirname(__file__),
    "output",
    "defra_2025_stationary_combustion_taxonomy_mapped.csv",
)

# ── Mapping table ──────────────────────────────────────────────────────────────
# Key: DEFRA Level 3 label (exact string as it appears in the CSV)
# Value: dict with:
#   taxonomy_level0  - platform Level 0
#   taxonomy_level1  - platform Level 1 (the primary key used in EST)
#   taxonomy_level2  - platform Level 2 (empty string if not applicable)
#   match_type       - exact | approximate | no_match
#   proposed_name    - camelCase name to use in EST (same as taxonomy_level1
#                      for existing entries; new name for no_match entries)

MAPPING = {
    # ── Gaseous fuels ──────────────────────────────────────────────────────────
    "Butane":                                   {"l1": "Butane",                    "l2": "",                       "match": "exact"},
    "CNG":                                      {"l1": "CompressedNaturalGas",      "l2": "",                       "match": "exact"},
    "LNG":                                      {"l1": "LiquefiedNaturalGas",       "l2": "",                       "match": "exact"},
    "LPG":                                      {"l1": "LiquefiedPetroleumGas",     "l2": "",                       "match": "exact"},
    "Natural gas":                              {"l1": "NaturalGas",                "l2": "",                       "match": "exact"},
    "Natural gas (100% mineral blend)":         {"l1": "NaturalGas",                "l2": "",                       "match": "approximate"},
    "Other petroleum gas":                      {"l1": "OtherPetroleumGas",         "l2": "",                       "match": "no_match"},
    "Propane":                                  {"l1": "Propane",                   "l2": "",                       "match": "exact"},
    # ── Liquid fuels ──────────────────────────────────────────────────────────
    "Aviation spirit":                          {"l1": "AviationGasoline",          "l2": "",                       "match": "exact"},
    "Aviation turbine fuel":                    {"l1": "Kerosene",                  "l2": "",                       "match": "approximate"},
    "Burning oil":                              {"l1": "HeatingOil",                "l2": "",                       "match": "approximate"},
    "Diesel (average biofuel blend)":           {"l1": "Diesel",                    "l2": "",                       "match": "approximate"},
    "Diesel (100% mineral diesel)":             {"l1": "Diesel",                    "l2": "",                       "match": "approximate"},
    "Fuel oil":                                 {"l1": "FuelOil",                   "l2": "",                       "match": "exact"},
    "Gas oil":                                  {"l1": "GasOil",                    "l2": "",                       "match": "exact"},
    "Lubricants":                               {"l1": "LubricantOil",              "l2": "",                       "match": "exact"},
    "Naphtha":                                  {"l1": "Naphtha",                   "l2": "",                       "match": "exact"},
    "Petrol (average biofuel blend)":           {"l1": "Petrol",                    "l2": "",                       "match": "approximate"},
    "Petrol (100% mineral petrol)":             {"l1": "Petrol",                    "l2": "",                       "match": "approximate"},
    "Processed fuel oils - residual oil":       {"l1": "FuelOil",                   "l2": "",                       "match": "approximate"},
    "Processed fuel oils - distillate oil":     {"l1": "GasOil",                    "l2": "",                       "match": "approximate"},
    "Refinery miscellaneous":                   {"l1": "RefineryGas",               "l2": "",                       "match": "approximate"},
    "Waste oils":                               {"l1": "UsedOil",                   "l2": "",                       "match": "exact"},
    "Marine gas oil":                           {"l1": "MarineGasOil",              "l2": "",                       "match": "no_match"},
    "Marine fuel oil":                          {"l1": "MarineFuelOil",             "l2": "",                       "match": "no_match"},
    # ── Solid fuels ───────────────────────────────────────────────────────────
    "Coal (industrial)":                        {"l1": "Coal",                      "l2": "Bituminous",             "match": "approximate"},
    "Coal (electricity generation)":            {"l1": "Coal",                      "l2": "Bituminous",             "match": "approximate"},
    "Coal (domestic)":                          {"l1": "Coal",                      "l2": "Anthracite",             "match": "approximate"},
    "Coking coal":                              {"l1": "CokeMixedIndustrial",       "l2": "",                       "match": "approximate"},
    "Petroleum coke":                           {"l1": "PetCoke",                   "l2": "",                       "match": "exact"},
    "Coal (electricity generation - home produced coal only)":
                                                {"l1": "Coal",                      "l2": "Bituminous",             "match": "approximate"},
    # ── Bioenergy ─────────────────────────────────────────────────────────────
    "Bioethanol":                               {"l1": "Biogasoline",               "l2": "",                       "match": "approximate"},
    "Biodiesel ME":                             {"l1": "Biodiesel",                 "l2": "",                       "match": "exact"},
    "Biomethane (compressed)":                  {"l1": "CompressedNaturalGas",      "l2": "",                       "match": "approximate"},
    "Biodiesel ME (from used cooking oil)":     {"l1": "Biodiesel",                 "l2": "",                       "match": "approximate"},
    "Biodiesel ME (from tallow)":               {"l1": "Biodiesel",                 "l2": "",                       "match": "approximate"},
    "Biodiesel HVO":                            {"l1": "BiodieselHVO",              "l2": "",                       "match": "no_match"},
    "Biopropane":                               {"l1": "Biopropane",                "l2": "",                       "match": "no_match"},
    "Development diesel":                       {"l1": "DevelopmentDiesel",         "l2": "",                       "match": "no_match"},
    "Development petrol":                       {"l1": "DevelopmentPetrol",         "l2": "",                       "match": "no_match"},
    "Off road biodiesel":                       {"l1": "Biodiesel",                 "l2": "",                       "match": "approximate"},
    "Biomethane (liquified)":                   {"l1": "LiquefiedNaturalGas",       "l2": "",                       "match": "approximate"},
    "Methanol (bio)":                           {"l1": "Methanol",                  "l2": "",                       "match": "no_match"},
    "Avtur (renewable)":                        {"l1": "SustainableAviationFuel",   "l2": "",                       "match": "no_match"},
    # ── Biomass ───────────────────────────────────────────────────────────────
    "Wood logs":                                {"l1": "Biomass",                   "l2": "Wood",                   "match": "exact"},
    "Wood chips":                               {"l1": "Biomass",                   "l2": "Wood",                   "match": "exact"},
    "Wood pellets":                             {"l1": "Biomass",                   "l2": "Wood",                   "match": "exact"},
    "Grass/straw":                              {"l1": "Biomass",                   "l2": "AgriculturalByproducts", "match": "exact"},
    "Biogas":                                   {"l1": "Biogas",                    "l2": "",                       "match": "exact"},
    "Landfill gas":                             {"l1": "LandfillGas",               "l2": "",                       "match": "exact"},
    # ── Electricity ───────────────────────────────────────────────────────────
    "Electricity: UK":                          {"l1": "ElectricPower",             "l2": "",                       "match": "exact"},
}

STATUS_MAP = {
    "exact":        "MAPPED",
    "approximate":  "APPROXIMATE_MATCH",
    "no_match":     "NEW_TAXONOMY_REQUIRED",
}


def build_est(l1: str, l2: str) -> str:
    """Build the EST string: 'Stationary Combustion-{L1}' or 'Stationary Combustion-{L1}-{L2}'."""
    if l2:
        return f"Stationary Combustion-{l1}-{l2}"
    return f"Stationary Combustion-{l1}"


def main():
    rows_written = 0
    unmapped = set()

    with open(INPUT_FILE, newline="", encoding="utf-8") as fin, \
         open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as fout:

        reader = csv.DictReader(fin)
        fieldnames = reader.fieldnames + ["taxonomy_level1", "taxonomy_level2", "taxonomy_status", "defra_original_label"]
        writer = csv.DictWriter(fout, fieldnames=fieldnames)
        writer.writeheader()

        for row in reader:
            defra_label = row.get("Level 3", "").strip()
            mapping = MAPPING.get(defra_label)

            if mapping:
                l1 = mapping["l1"]
                l2 = mapping["l2"]
                match = mapping["match"]
                row["EST"] = build_est(l1, l2)
                row["taxonomy_level1"] = l1
                row["taxonomy_level2"] = l2
                row["taxonomy_status"] = STATUS_MAP[match]
                row["defra_original_label"] = defra_label
            else:
                unmapped.add(defra_label)
                row["taxonomy_level1"] = ""
                row["taxonomy_level2"] = ""
                row["taxonomy_status"] = "UNMAPPED"
                row["defra_original_label"] = defra_label

            writer.writerow(row)
            rows_written += 1

    print(f"Done. {rows_written} rows written to:\n  {OUTPUT_FILE}")
    if unmapped:
        print(f"\nWARNING — {len(unmapped)} unmapped Level 3 label(s):")
        for label in sorted(unmapped):
            print(f"  - {label}")
    else:
        print("\nAll Level 3 labels were mapped successfully.")


if __name__ == "__main__":
    main()
