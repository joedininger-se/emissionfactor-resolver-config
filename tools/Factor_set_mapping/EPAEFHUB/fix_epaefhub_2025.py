"""
Fix script for EPAEFHUB_2025.csv dry run issues.

Changes applied:
1. Usage UOM: gal -> g for mobile combustion rows (Scope 1, Mobile Combustion)
2. Usage UOM: st-mi -> mi for freight transport rows
3. decision_point_vehicle_type: Ship->MarineVessel, Car->PassengerCar, Van->LightDutyTruck
4. decision_point_disposal_route: WasteToEnergy->Incineration, Composted->Composting, AnaerobicDigestion->Anaerobic Digestion
5. Add decision_point_recycling_type column (Closed-loop/Open-loop recycling based on material)
6. EST column: convert hyphen-separated with spaces to underscore-separated without spaces
"""

import csv
import os

INPUT_FILE = "tools/Factor_set_mapping/EPAEFHUB/output/EPAEFHUB_2025.csv"
OUTPUT_FILE = "tools/Factor_set_mapping/EPAEFHUB/output/EPAEFHUB_2025_fixed.csv"

# --- EST mapping: old value -> new value ---
EST_MAP = {
    # Mobile Combustion
    "Mobile Combustion-AviationGasoline":   "MobileCombustion_AviationGasoline",
    "Mobile Combustion-Diesel":             "MobileCombustion_Diesel",
    "Mobile Combustion-GasOil":             "MobileCombustion_GasOil",
    "Mobile Combustion-JetFuelA1":          "MobileCombustion_JetFuelA1",
    "Mobile Combustion-LiquidPetroleumGas": "MobileCombustion_LiquidPetroleumGas",
    "Mobile Combustion-Petrol":             "MobileCombustion_Petrol",
    # OffSitePurchasedPower
    "OffSitePurchasedPower-Steam":          "OffSitePurchasedPower_Steam",
    "OffSitePurchasedPower-DistrictHeating":"OffSitePurchasedPower_DistrictHeating",
    # Freight and Transportation
    "Freight and Transportation-AirTransport":    "FreightAndTransportation_AirTransport",
    "Freight and Transportation-MarineTransport":  "FreightAndTransportation_MarineTransport",
    "Freight and Transportation-RailTransport":    "FreightAndTransportation_RailTransport",
    "Freight and Transportation-RoadTransport":    "FreightAndTransportation_RoadTransport",
    # Waste (EST is material-only; disposal route is decision_point_disposal_route)
    "Waste-Cardboard-Landfill":                        "Waste_Cardboard",
    "Waste-Cardboard-Recycled":                        "Waste_Cardboard",
    "Waste-Cardboard-WasteToEnergy":                   "Waste_Cardboard",
    "Waste-ConstructionMaterialInert-Landfill":        "Waste_ConstructionMaterialInert",
    "Waste-ConstructionMaterialInert-Recycled":        "Waste_ConstructionMaterialInert",
    "Waste-ConstructionMaterialInert-WasteToEnergy":   "Waste_ConstructionMaterialInert",
    "Waste-ElectricalItems-Landfill":                  "Waste_ElectricalItems",
    "Waste-ElectricalItems-Recycled":                  "Waste_ElectricalItems",
    "Waste-ElectricalItems-WasteToEnergy":             "Waste_ElectricalItems",
    "Waste-Glass-Landfill":                            "Waste_Glass",
    "Waste-Glass-Recycled":                            "Waste_Glass",
    "Waste-Glass-WasteToEnergy":                       "Waste_Glass",
    "Waste-Metals-Landfill":                           "Waste_Metals",
    "Waste-Metals-Recycled":                           "Waste_Metals",
    "Waste-Metals-WasteToEnergy":                      "Waste_Metals",
    "Waste-MixedMunicipalSolidWaste-Landfill":         "Waste_MixedMunicipalSolidWaste",
    "Waste-MixedMunicipalSolidWaste-WasteToEnergy":    "Waste_MixedMunicipalSolidWaste",
    "Waste-MixedRecyclables-Landfill":                 "Waste_MixedRecyclables",
    "Waste-MixedRecyclables-Recycled":                 "Waste_MixedRecyclables",
    "Waste-MixedRecyclables-WasteToEnergy":            "Waste_MixedRecyclables",
    "Waste-Organics-AnaerobicDigestion":               "Waste_Organics",
    "Waste-Organics-Composted":                        "Waste_Organics",
    "Waste-Organics-Landfill":                         "Waste_Organics",
    "Waste-Organics-WasteToEnergy":                    "Waste_Organics",
    "Waste-Paper-Landfill":                            "Waste_Paper",
    "Waste-Paper-Recycled":                            "Waste_Paper",
    "Waste-Paper-WasteToEnergy":                       "Waste_Paper",
    "Waste-Plastics-Composted":                        "Waste_Plastics",
    "Waste-Plastics-Landfill":                         "Waste_Plastics",
    "Waste-Plastics-Recycled":                         "Waste_Plastics",
    "Waste-Plastics-WasteToEnergy":                    "Waste_Plastics",
    "Waste-Wood-Landfill":                             "Waste_Wood",
    "Waste-Wood-WasteToEnergy":                        "Waste_Wood",
    # Person Travel
    "Person Travel-Air-LongHaul-AveragePassenger":     "PersonTravel_Air_LongHaul_AveragePassenger",
    "Person Travel-Air-MediumHaul-AveragePassenger":   "PersonTravel_Air_MediumHaul_AveragePassenger",
    "Person Travel-Air-ShortHaul-AveragePassenger":    "PersonTravel_Air_ShortHaul_AveragePassenger",
    "Person Travel-Automobile-Motorcycle":             "PersonTravel_Automobile_Motorcycle",
    "Person Travel-Automobile-Sedan":                  "PersonTravel_Automobile_Sedan",
    "Person Travel-Automobile-Truck":                  "PersonTravel_Automobile_Truck",
    "Person Travel-Bus-LocalBus":                      "PersonTravel_Bus_LocalBus",
    "Person Travel-Rail-LightRailAndTram":             "PersonTravel_Rail_LightRailAndTram",
    "Person Travel-Rail-NationalRail":                 "PersonTravel_Rail_NationalRail",
    # Refrigerants and Fugitive Gases
    "Refrigerants and Fugitive Gases-Refrigerant Blends-AC9100_R-410B":                    "RefrigerantsAndFugitiveGases_RefrigerantBlends_AC9100_R-410B",
    "Refrigerants and Fugitive Gases-Refrigerant Blends-AZ-20, Puron, Suva 9100_R-410A":  "RefrigerantsAndFugitiveGases_RefrigerantBlends_AZ-20_Puron_Suva9100_R-410A",
    "Refrigerants and Fugitive Gases-Refrigerant Blends-AZ-50_R-507A":                    "RefrigerantsAndFugitiveGases_RefrigerantBlends_AZ-50_R-507A",
    "Refrigerants and Fugitive Gases-Refrigerant Blends-FX-10_R-408A":                    "RefrigerantsAndFugitiveGases_RefrigerantBlends_FX-10_R-408A",
    "Refrigerants and Fugitive Gases-Refrigerant Blends-FX-56_R-409A":                    "RefrigerantsAndFugitiveGases_RefrigerantBlends_FX-56_R-409A",
    "Refrigerants and Fugitive Gases-Refrigerant Blends-GHG-X4_R-414A":                   "RefrigerantsAndFugitiveGases_RefrigerantBlends_GHG-X4_R-414A",
    "Refrigerants and Fugitive Gases-Refrigerant Blends-GHG_R-406A":                      "RefrigerantsAndFugitiveGases_RefrigerantBlends_GHG_R-406A",
    "Refrigerants and Fugitive Gases-Refrigerant Blends-HP-62, FX-70_R-404A":             "RefrigerantsAndFugitiveGases_RefrigerantBlends_HP-62_FX-70_R-404A",
    "Refrigerants and Fugitive Gases-Refrigerant Blends-HP-80_R-402A":                    "RefrigerantsAndFugitiveGases_RefrigerantBlends_HP-80_R-402A",
    "Refrigerants and Fugitive Gases-Refrigerant Blends-HP-81_R-402B":                    "RefrigerantsAndFugitiveGases_RefrigerantBlends_HP-81_R-402B",
    "Refrigerants and Fugitive Gases-Refrigerant Blends-Hot Shot_R-414B":                 "RefrigerantsAndFugitiveGases_RefrigerantBlends_HotShot_R-414B",
    "Refrigerants and Fugitive Gases-Refrigerant Blends-ISCEON 79_R-422A":                "RefrigerantsAndFugitiveGases_RefrigerantBlends_ISCEON79_R-422A",
    "Refrigerants and Fugitive Gases-Refrigerant Blends-ISCEON MO29_R-422D":              "RefrigerantsAndFugitiveGases_RefrigerantBlends_ISCEONMO29_R-422D",
    "Refrigerants and Fugitive Gases-Refrigerant Blends-KLEA 407B_R-407B":                "RefrigerantsAndFugitiveGases_RefrigerantBlends_KLEA407B_R-407B",
    "Refrigerants and Fugitive Gases-Refrigerant Blends-KLEA 407C, AC9000_R-407C":        "RefrigerantsAndFugitiveGases_RefrigerantBlends_KLEA407C_AC9000_R-407C",
    "Refrigerants and Fugitive Gases-Refrigerant Blends-KLEA 60, KLEA 407A_R-407A":       "RefrigerantsAndFugitiveGases_RefrigerantBlends_KLEA60_KLEA407A_R-407A",
    "Refrigerants and Fugitive Gases-Refrigerant Blends-Klea 5R3_R-508A":                 "RefrigerantsAndFugitiveGases_RefrigerantBlends_Klea5R3_R-508A",
    "Refrigerants and Fugitive Gases-Refrigerant Blends-MP-39_R-401A":                    "RefrigerantsAndFugitiveGases_RefrigerantBlends_MP-39_R-401A",
    "Refrigerants and Fugitive Gases-Refrigerant Blends-MP-52_R-401C":                    "RefrigerantsAndFugitiveGases_RefrigerantBlends_MP-52_R-401C",
    "Refrigerants and Fugitive Gases-Refrigerant Blends-MP-66_R-401B":                    "RefrigerantsAndFugitiveGases_RefrigerantBlends_MP-66_R-401B",
    "Refrigerants and Fugitive Gases-Refrigerant Blends-NU-22/ISCEON 59_R-417A":          "RefrigerantsAndFugitiveGases_RefrigerantBlends_NU-22_ISCEON59_R-417A",
    "Refrigerants and Fugitive Gases-Refrigerant Blends-R-403B_R-403B":                   "RefrigerantsAndFugitiveGases_RefrigerantBlends_R-403B_R-403B",
    "Refrigerants and Fugitive Gases-Refrigerant Blends-R-411A_R-411A":                   "RefrigerantsAndFugitiveGases_RefrigerantBlends_R-411A_R-411A",
    "Refrigerants and Fugitive Gases-Refrigerant Blends-R-411B_R-411B":                   "RefrigerantsAndFugitiveGases_RefrigerantBlends_R-411B_R-411B",
    "Refrigerants and Fugitive Gases-Refrigerant Blends-R407D":                           "RefrigerantsAndFugitiveGases_RefrigerantBlends_R407D",
    "Refrigerants and Fugitive Gases-Refrigerant Blends-RS-24 (new composition)_R-426A":  "RefrigerantsAndFugitiveGases_RefrigerantBlends_RS-24_R-426A",
    "Refrigerants and Fugitive Gases-Refrigerant Blends-RS-44 (new composition)_R-424A":  "RefrigerantsAndFugitiveGases_RefrigerantBlends_RS-44_R-424A",
    "Refrigerants and Fugitive Gases-Refrigerant Blends-RS-45_R-434A":                    "RefrigerantsAndFugitiveGases_RefrigerantBlends_RS-45_R-434A",
    "Refrigerants and Fugitive Gases-Refrigerant Blends-RS-52_R-428A":                    "RefrigerantsAndFugitiveGases_RefrigerantBlends_RS-52_R-428A",
    "Refrigerants and Fugitive Gases-Refrigerant Blends-Suva 95_R-508B":                  "RefrigerantsAndFugitiveGases_RefrigerantBlends_Suva95_R-508B",
}

# --- Recycling type by material ---
# Closed-loop: metals and glass (recycled back into same/similar product)
CLOSED_LOOP_MATERIALS = {
    "Aluminum Cans", "Aluminum Ingot", "Steel Cans", "Copper Wire",
    "Mixed Metals", "Structural Steel", "Glass",
}
# Open-loop: paper, plastics, electronics, construction (downcycled)
OPEN_LOOP_MATERIALS = {
    "Corrugated Containers", "Magazines/Third-class mail", "Newspaper",
    "Office Paper", "Phonebooks", "Textbooks",
    "Mixed Paper (general)", "Mixed Paper (primarily residential)", "Mixed Paper (primarily from offices)",
    "HDPE", "LDPE", "LLDPE", "PET", "PP", "PS", "PVC", "PLA",
    "Mixed Plastics", "Tires", "Carpet", "Vinyl Flooring",
    "Desktop CPUs", "Portable Electronic Devices", "Flat-panel Displays",
    "Electronic Peripherals", "Hard-copy Devices", "Mixed Electronics",
    "Concrete", "Fly Ash", "Asphalt Concrete", "Asphalt Shingles",
    "Fiberglass Insulation", "Clay Bricks", "Drywall",
    "Mixed Recyclables", "MixedRecyclables",
    "Wood Flooring", "Dimensional Lumber", "Medium-density Fiberboard",
}


def get_recycling_type(material, disposal_route):
    """Return recycling type value for the new decision_point_recycling_type column."""
    if disposal_route != "Recycled":
        return ""
    if material in CLOSED_LOOP_MATERIALS:
        return "Closed-loop recycling"
    if material in OPEN_LOOP_MATERIALS:
        return "Open-loop recycling"
    # Default for any unmatched recycled materials
    return "Open-loop recycling"


def fix_row(row):
    # 1. Fix Usage UOM: gal -> g for mobile combustion
    if row["Scope"] == "Scope 1" and row["Level 1"] == "Mobile Combustion":
        if row["Usage UOM"] == "gal":
            row["Usage UOM"] = "g"

    # 2. Fix Usage UOM: st-mi -> mi for freight transport
    if row["Usage UOM"] == "st-mi":
        row["Usage UOM"] = "mi"

    # 3. Fix vehicle_type
    vt_map = {"Ship": "MarineVessel", "Car": "PassengerCar", "Van": "LightDutyTruck"}
    vt = row.get("decision_point_vehicle_type", "")
    if vt in vt_map:
        row["decision_point_vehicle_type"] = vt_map[vt]

    # 4. Fix disposal_route
    dr_map = {
        "WasteToEnergy":       "Incineration",
        "Composted":           "Composting",
        "AnaerobicDigestion":  "Anaerobic Digestion",
    }
    dr = row.get("decision_point_disposal_route", "")
    if dr in dr_map:
        row["decision_point_disposal_route"] = dr_map[dr]

    # 5. Set recycling_type (populated after disposal_route fix)
    material = row.get("decision_point_material", "")
    disposal = row.get("decision_point_disposal_route", "")
    row["decision_point_recycling_type"] = get_recycling_type(material, disposal)

    # 6. Fix EST format
    est = row.get("EST", "")
    if est in EST_MAP:
        row["EST"] = EST_MAP[est]

    return row


def main():
    with open(INPUT_FILE, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        original_fieldnames = list(reader.fieldnames)
        rows = list(reader)

    # Insert new column after decision_point_disposal_route
    new_fieldnames = list(original_fieldnames)
    if "decision_point_recycling_type" not in new_fieldnames:
        insert_after = "decision_point_disposal_route"
        if insert_after in new_fieldnames:
            idx = new_fieldnames.index(insert_after) + 1
            new_fieldnames.insert(idx, "decision_point_recycling_type")
        else:
            new_fieldnames.append("decision_point_recycling_type")

    fixed_rows = [fix_row(dict(row)) for row in rows]

    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=new_fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(fixed_rows)

    print(f"Done. Written {len(fixed_rows)} rows to {OUTPUT_FILE}")

    # Print a summary of changes
    uom_gal_fixed = sum(1 for r in fixed_rows if r["Scope"] == "Scope 1" and r["Level 1"] == "Mobile Combustion" and r["Usage UOM"] == "g")
    uom_mi_fixed = sum(1 for r in fixed_rows if r["Usage UOM"] == "mi" and r.get("Level 1") in ("Road Transport", "Rail Transport", "Marine Transport", "Air Transport"))
    vt_fixed = sum(1 for r in fixed_rows if r.get("decision_point_vehicle_type") in ("MarineVessel", "PassengerCar", "LightDutyTruck"))
    dr_fixed = sum(1 for r in fixed_rows if r.get("decision_point_disposal_route") in ("Incineration", "Composting", "Anaerobic Digestion"))
    recycling_set = sum(1 for r in fixed_rows if r.get("decision_point_recycling_type"))
    est_fixed = sum(1 for r in fixed_rows if r.get("EST", "").startswith(("MobileCombustion", "OffSitePurchasedPower_", "FreightAndTransportation", "Waste_", "PersonTravel", "RefrigerantsAndFugitiveGases")))

    print(f"  Mobile combustion UOM fixed (gal->g): {uom_gal_fixed}")
    print(f"  vehicle_type values updated: {vt_fixed}")
    print(f"  disposal_route values updated: {dr_fixed}")
    print(f"  recycling_type values set: {recycling_set}")
    print(f"  EST values converted to new format: {est_fixed}")

    # Check for any unmapped ESTs
    unmapped = [r["EST"] for r in fixed_rows if "-" in r.get("EST", "") and not r["EST"].startswith("Stationary")]
    if unmapped:
        print(f"\nWARNING: {len(unmapped)} ESTs still contain hyphens (may be unmapped):")
        for e in sorted(set(unmapped)):
            print(f"  {e!r}")


if __name__ == "__main__":
    main()
