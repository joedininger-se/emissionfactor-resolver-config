"""
Round 2 fix script for EPAEFHUB_2025_Full.csv.

Changes applied:
1. vehicle_type: HGV -> HeavyDutyTruck (row 109)
2. disposal_route: promote 'Recycled' -> Closed-loop/Open-loop recycling
   using the decision_point_recycling_type staging column, then remove that column
3. UOM: rows 110-112 (Rail, Waterborne Craft, Aircraft freight) -> st-mi
4. material: map EPA-specific names to system allowed values
"""

import csv
import os

INPUT_FILE = "tools/Factor_set_mapping/EPAEFHUB/output/EPAEFHUB_2025_Full.csv"
OUTPUT_FILE = "tools/Factor_set_mapping/EPAEFHUB/output/EPAEFHUB_2025_Full.csv"

# --- Material mapping: EPA name -> allowed system value ---
MATERIAL_MAP = {
    # Metals
    "Aluminum Cans":        "Metal",
    "Aluminum Ingot":       "Metal",
    "Steel Cans":           "Metal",
    "Copper Wire":          "Metal",
    "Mixed Metals":         "Metals",
    "Structural Steel":     "Metal",
    # Plastics
    "HDPE":                 "Plastic",
    "LDPE":                 "Plastic",
    "PET":                  "Plastic",
    "LLDPE":                "Plastic",
    "PP":                   "Plastic",
    "PS":                   "Plastic",
    "PVC":                  "Plastic",
    "Mixed Plastics":       "Plastic",
    "Vinyl Flooring":       "Plastic",
    # Paper / Cardboard
    "Corrugated Containers":                    "Paper",
    "Magazines/Third-class mail":               "Paper",
    "Newspaper":                                "Paper",
    "Office Paper":                             "Paper",
    "Phonebooks":                               "Paper",
    "Mixed Paper (general)":                    "Paper",
    "Mixed Paper (primarily residential)":      "Paper",
    "Mixed Paper (primarily from offices)":     "Paper",
    # Books
    "Textbooks":            "Books",
    # Wood
    "Dimensional Lumber":           "Wood",
    "Medium-density Fiberboard":    "Wood",
    "Wood Flooring":                "Wood",
    # Construction
    "Asphalt Concrete":     "Asphalt",
    "Asphalt Shingles":     "Asphalt",
    "Drywall":              "Plasterboard",
    "Fiberglass Insulation":"Insulation",
    "Clay Bricks":          "Bricks",
    # Electronics
    "Desktop CPUs":                 "Electrical items - IT",
    "Flat-panel Displays":          "Electrical items - IT",
    "CRT Displays":                 "Electrical items - IT",
    "Hard-copy Devices":            "Electrical items - IT",
    "Mixed Electronics":            "Electrical items - IT",
    "Personal Computers":           "Electrical items - IT",
    "Portable Electronic Devices":  "Electrical items - small",
    "Electronic Peripherals":       "Electrical items - small",
    # Food
    "Food Waste":           "Food and drink",
    "Food Waste (meat only)":"Food and drink",
    "Food Waste (non-meat)":"Food and drink",
    "Dairy Products":       "Food and drink",
    "Fruits and Vegetables":"Food and drink",
    "Grains":               "Food and drink",
    "Beef":                 "Food and drink",
    "Bread":                "Food and drink",
    "Poultry":              "Food and drink",
    # Organics / yard waste
    "Mixed Organics":       "Organic",
    "Yard Trimmings":       "Organic",
    "Grass":                "Organic",
    "Leaves":               "Organic",
    "Branches":             "Organic",
    # Tyres
    "Tires":                "Tyres",
    # Already correct — no change needed
    # "Concrete", "Glass", "Paper", "Metal", "Metals", "Plastic", "Wood",
    # "Asphalt", "Plasterboard", "Insulation", "Bricks", "Tyres",
    # "Electrical items - IT", "Electrical items - small", "Food and drink",
    # "Organic", "Books"
    # Leave as-is (accept DP warnings):
    # "Fly Ash", "Carpet", "PLA", "Mixed Recyclables", "Mixed MSW"
}

# Rows where freight UOM should be st-mi (0-indexed: rows 109-111 = indices 108-110)
# Activity names to match on (safer than relying on row index)
FREIGHT_ST_MI_ACTIVITIES = {"Rail", "Waterborne Craft", "Aircraft"}


def fix_row(row):
    # Fix 1: vehicle_type HGV -> HeavyDutyTruck
    if row.get("decision_point_vehicle_type") == "HGV":
        row["decision_point_vehicle_type"] = "HeavyDutyTruck"

    # Fix 2: promote 'Recycled' disposal_route using recycling_type staging column
    if row.get("decision_point_disposal_route") == "Recycled":
        recycling_type = row.get("decision_point_recycling_type", "")
        if recycling_type in ("Closed-loop recycling", "Open-loop recycling"):
            row["decision_point_disposal_route"] = recycling_type

    # Fix 3: freight UOM mi -> st-mi for Rail, Waterborne Craft, Aircraft
    activity = row.get("Activity Name", "")
    level1 = row.get("Level 1", "")
    scope = row.get("Scope", "")
    if (scope == "Scope 3"
            and level1 == "Freight and Transportation"
            and activity in FREIGHT_ST_MI_ACTIVITIES
            and row.get("Usage UOM") == "mi"):
        row["Usage UOM"] = "st-mi"

    # Fix 4: material name mapping
    mat = row.get("decision_point_material", "")
    if mat in MATERIAL_MAP:
        row["decision_point_material"] = MATERIAL_MAP[mat]

    return row


def main():
    with open(INPUT_FILE, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        original_fieldnames = list(reader.fieldnames)
        rows = list(reader)

    # Remove decision_point_recycling_type column (staging column, no longer needed)
    new_fieldnames = [h for h in original_fieldnames if h != "decision_point_recycling_type"]

    fixed_rows = [fix_row(dict(row)) for row in rows]

    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=new_fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(fixed_rows)

    print(f"Done. Written {len(fixed_rows)} rows to {OUTPUT_FILE}")

    # Summary
    hgv_fixed = sum(1 for r in fixed_rows if r.get("decision_point_vehicle_type") == "HeavyDutyTruck")
    closed_loop = sum(1 for r in fixed_rows if r.get("decision_point_disposal_route") == "Closed-loop recycling")
    open_loop = sum(1 for r in fixed_rows if r.get("decision_point_disposal_route") == "Open-loop recycling")
    st_mi_fixed = sum(1 for r in fixed_rows if r.get("Usage UOM") == "st-mi" and r.get("Level 1") == "Freight and Transportation")
    material_fixed = sum(1 for r in fixed_rows if r.get("decision_point_material") in set(MATERIAL_MAP.values()))

    print(f"  vehicle_type HeavyDutyTruck rows: {hgv_fixed}")
    print(f"  disposal_route Closed-loop recycling rows: {closed_loop}")
    print(f"  disposal_route Open-loop recycling rows: {open_loop}")
    print(f"  freight st-mi UOM rows: {st_mi_fixed}")
    print(f"  material values mapped to allowed values: {material_fixed}")
    print(f"  decision_point_recycling_type column: removed")

    print()
    print("=== Final disposal_route values ===")
    for v in sorted(set(r.get("decision_point_disposal_route", "") for r in fixed_rows if r.get("decision_point_disposal_route"))):
        print(f"  {v!r}")

    print()
    print("=== Remaining unmapped material values ===")
    allowed = set(MATERIAL_MAP.values()) | {"Concrete", "Glass", "Paper", "Metal", "Metals", "Plastic",
                                             "Wood", "Asphalt", "Plasterboard", "Insulation", "Bricks",
                                             "Tyres", "Electrical items - IT", "Electrical items - small",
                                             "Food and drink", "Organic", "Books", "Cardboard"}
    unmapped = sorted(set(r.get("decision_point_material", "") for r in fixed_rows
                          if r.get("decision_point_material") and r.get("decision_point_material") not in allowed))
    for m in unmapped:
        print(f"  {m!r}")


if __name__ == "__main__":
    main()
