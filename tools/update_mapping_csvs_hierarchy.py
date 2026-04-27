#!/usr/bin/env python3
"""
Apply hierarchy + decision-point updates per plan:
- DEFRA UK DESZN Full
- EPAEFHUB Full
- IEA 2024 ElectricPower

Creates *.bak next to each modified CSV before overwrite.
"""

from __future__ import annotations

import csv
import shutil
import sys
from collections import Counter
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parent.parent
TAXONOMY_CSV = REPO_ROOT / "reference_documentation" / "Data_Asset_list_with_levels.csv"

DEFRA_PATH = (
    REPO_ROOT
    / "tools"
    / "Factor_set_mapping"
    / "DEFRA"
    / "output"
    / "UK DESZN (ex-DEFRA)_2025_Full.csv"
)
EPAEFHUB_PATH = (
    REPO_ROOT
    / "tools"
    / "Factor_set_mapping"
    / "EPAEFHUB"
    / "output"
    / "EPAEFHUB_2025_Full.csv"
)
IEA_ELECTRIC_PATH = (
    REPO_ROOT
    / "tools"
    / "Factor_set_mapping"
    / "IEA"
    / "output"
    / "IEA - Emission Factors_2024_ElectricPower.csv"
)

SHARED_BT_EC_MODES = frozenset({"Air", "Automobile", "Bus", "Ferry", "Rail"})

DEFRA_IDX = {
    "ef_name": 0,
    "est": 1,
    "usage_uom": 2,
    "fuel_combustion_lifecycle": 6,
    "fuel_type": 8,
    "vehicle_sub_type": 10,
    "vehicle_type": 11,
    "cabin_class": 12,
    "haul_length": 13,
    "homeworking": 17,
}

EPA_IDX = {
    "ef_name": 0,
    "est": 1,
    "usage_uom": 2,
    "vehicle_sub_type": 9,
    "vehicle_type": 10,
    "cabin_class": 11,
    "haul_length": 12,
}

IEA_IDX = {
    "fuel_combustion_lifecycle": 6,
    "lifecycle_coverage_profile": 7,
}

FUEL_TO_MC_EST = {
    "Diesel": "MobileCombustion_Diesel",
    "Petrol": "MobileCombustion_Petrol",
    "BEV": "MobileCombustion_BatteryElectricVehicle",
    "CNG": "MobileCombustion_CompressedNaturalGas",
    "LPG": "MobileCombustion_LiquidPetroleumGas",
    "PHEV": "MobileCombustion_PlugInHybridWithPetrol",
    "Hybrid": "MobileCombustion_Petrol",
    "Unknown": "MobileCombustion_Petrol",
}


def load_taxonomy_ests(path: Path) -> set[str]:
    ests: set[str] = set()
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.reader(f)
        for row in reader:
            if not row or row[0] == "Level 0":
                continue
            parts = [p.replace(" ", "") for p in row if p.strip()]
            for i in range(1, len(parts) + 1):
                ests.add("_".join(parts[:i]))
    return ests


def backup_file(path: Path) -> None:
    bak = path.with_suffix(path.suffix + ".bak")
    shutil.copy2(path, bak)
    print(f"  Backup: {bak}")


def defra_classify(ef_name: str) -> tuple[str, str] | None:
    """
    Returns (category, lifecycle_hint) where category is 'business_travel' | 'mobile_combustion'
    and lifecycle_hint is 'TTW' | 'WTT' | 'blank' for hotel.
    None if not a PersonTravel row handler (caller checks EST).
    """
    if ef_name.startswith("Business travel-"):
        return "business_travel", "TTW"
    if ef_name.startswith("WTT- business travel-"):
        return "business_travel", "WTT"
    if ef_name.startswith("Hotel stay"):
        return "business_travel", "blank"
    if ef_name.startswith("Passenger vehicles"):
        return "mobile_combustion", "TTW"
    if ef_name.startswith("Managed assets- vehicles"):
        return "mobile_combustion", "TTW"
    if ef_name.startswith("WTT- pass vehs & travel- land - "):
        after = ef_name.replace("WTT- pass vehs & travel- land - ", "")
        if after.startswith("WTT- cars (by market segment)") or after.startswith(
            "WTT- cars (by size)"
        ):
            return "mobile_combustion", "WTT"
        if after.startswith("WTT- motorbike"):
            return "mobile_combustion", "WTT"
        if (
            after.startswith("WTT- taxis")
            or after.startswith("WTT- bus")
            or after.startswith("WTT- rail")
        ):
            return "business_travel", "WTT"
        raise ValueError(f"Unclassified WTT pass vehs row: {ef_name[:120]}")
    return None


def defra_mobile_combustion_est(row: list[str], review: list[str]) -> str:
    fuel = (row[DEFRA_IDX["fuel_type"]] or "").strip()
    vtype = (row[DEFRA_IDX["vehicle_type"]] or "").strip()
    if fuel in FUEL_TO_MC_EST:
        if fuel == "Unknown":
            review.append(row[DEFRA_IDX["ef_name"]][:80])
        return FUEL_TO_MC_EST[fuel]
    if fuel == "" and vtype == "HeavyDutyTruck":
        return "MobileCombustion_Diesel"
    if fuel == "" and vtype == "Motorcycle":
        review.append(row[DEFRA_IDX["ef_name"]][:80])
        return "MobileCombustion_Petrol"
    if fuel == "":
        review.append(row[DEFRA_IDX["ef_name"]][:80])
        return "MobileCombustion_Petrol"
    review.append(f"UNMAPPED fuel={fuel!r} EF={row[DEFRA_IDX['ef_name']][:60]}")
    return "MobileCombustion_Petrol"


def defra_person_travel_to_bt_est(old_est: str) -> str:
    parts = old_est.split("_")
    if len(parts) < 2 or parts[0] != "PersonTravel":
        raise ValueError(f"Expected PersonTravel_* EST, got {old_est}")
    mode = parts[1]
    return f"BusinessTravel_{mode}"


def defra_transform_row(
    row: list[str], review: list[str]
) -> tuple[list[str] | None, dict[str, int]]:
    """Transform a single row if it is PersonTravel or homeworking. Returns (new_row_or_none, counters)."""
    counters: dict[str, int] = Counter()
    est = row[DEFRA_IDX["est"]]
    ef = row[DEFRA_IDX["ef_name"]]

    if est.startswith("EmployeeCommuting_Homeworking_"):
        suffix = est.removeprefix("EmployeeCommuting_Homeworking_")
        row = list(row)
        row[DEFRA_IDX["est"]] = "EmployeeCommuting_Homeworking"
        if suffix == "OfficeEquipment":
            row[DEFRA_IDX["homeworking"]] = "OfficeEquipment"
        elif suffix == "Heating":
            row[DEFRA_IDX["homeworking"]] = "Heating"
        elif suffix == "Combined":
            row[DEFRA_IDX["homeworking"]] = "Combined"
        else:
            review.append(f"Unexpected homeworking suffix: {suffix} {ef[:60]}")
        counters["homeworking_fixed"] = 1
        return row, counters

    if "PersonTravel" not in est:
        return None, counters

    classified = defra_classify(ef)
    if classified is None:
        raise ValueError(f"PersonTravel row not classifiable: {ef[:120]}")

    cat, life_hint = classified
    row = list(row)

    if cat == "business_travel":
        row[DEFRA_IDX["est"]] = defra_person_travel_to_bt_est(est)
        if life_hint == "TTW":
            row[DEFRA_IDX["fuel_combustion_lifecycle"]] = "TTW"
        elif life_hint == "WTT":
            row[DEFRA_IDX["fuel_combustion_lifecycle"]] = "WTT"
        else:
            row[DEFRA_IDX["fuel_combustion_lifecycle"]] = ""
        counters["person_travel_to_bt"] = 1
    else:
        row[DEFRA_IDX["est"]] = defra_mobile_combustion_est(row, review)
        if life_hint == "TTW":
            row[DEFRA_IDX["fuel_combustion_lifecycle"]] = "TTW"
        else:
            row[DEFRA_IDX["fuel_combustion_lifecycle"]] = "WTT"
        counters["person_travel_to_mc"] = 1

    return row, counters


def defra_normalize_cabin_class(v: str) -> str:
    m = {
        "Average passenger": "AveragePassenger",
        "Economy+": "PremiumEconomy",
        "First": "FirstClass",
    }
    return m.get(v, v)


def defra_normalize_haul_length(v: str) -> str:
    m = {
        "Short-haul": "ShortHaul",
        "Long-haul": "LongHaul",
        "Domestic": "ShortHaul",
        "International (non-UK)": "LongHaul",
    }
    return m.get(v, v)


def defra_normalize_vehicle_sub_type(est: str, vst: str) -> str:
    if not est.startswith("BusinessTravel_"):
        return vst
    if est.startswith("BusinessTravel_Ferry") and vst == "Average passenger":
        return ""
    m = {
        "Foot passenger": "Pedestrian Passenger",
        "Passenger with vehicle": "Vehicle Passenger",
        "Light Rail": "LightRailAndTram",
        "Local bus": "LocalBus",
        "Coach": "IntercityBus",
        "London Underground": "Subway",
        "International Rail": "InternationalRail",
        "National Rail": "NationalRail",
    }
    return m.get(vst, vst)


def defra_process() -> None:
    print("\n=== DEFRA ===")
    taxonomy = load_taxonomy_ests(TAXONOMY_CSV)
    review: list[str] = []

    with open(DEFRA_PATH, newline="", encoding="utf-8-sig") as f:
        reader = csv.reader(f)
        header = next(reader)
        rows = [list(r) for r in reader]

    original_ests = {r[1] for r in rows}
    valid_ests = taxonomy | original_ests

    n_before = len(rows)
    est_before = Counter(r[1] for r in rows if "PersonTravel" in r[1])
    print(f"  Rows before: {n_before}")
    print(f"  PersonTravel EST counts: {dict(est_before)}")

    new_rows: list[list[str]] = []
    total = Counter()
    for row in rows:
        out, ctr = defra_transform_row(row, review)
        if out is None:
            new_rows.append(row)
        else:
            new_rows.append(out)
        total.update(ctr)

    # Normalize all rows
    for row in new_rows:
        est = row[DEFRA_IDX["est"]]
        if row[DEFRA_IDX["cabin_class"]]:
            row[DEFRA_IDX["cabin_class"]] = defra_normalize_cabin_class(row[DEFRA_IDX["cabin_class"]].strip())
        if row[DEFRA_IDX["haul_length"]]:
            row[DEFRA_IDX["haul_length"]] = defra_normalize_haul_length(row[DEFRA_IDX["haul_length"]].strip())
        if row[DEFRA_IDX["vehicle_sub_type"]]:
            row[DEFRA_IDX["vehicle_sub_type"]] = defra_normalize_vehicle_sub_type(est, row[DEFRA_IDX["vehicle_sub_type"]].strip())
        if est.startswith("BusinessTravel_Air") and (row[DEFRA_IDX["vehicle_type"]] or "").strip() == "Aircraft":
            row[DEFRA_IDX["vehicle_type"]] = ""

    # Duplicate BT -> EC (after all transforms)
    dup_count = 0
    to_append: list[list[str]] = []
    for row in new_rows:
        est = row[DEFRA_IDX["est"]]
        if not est.startswith("BusinessTravel_"):
            continue
        mode = est.removeprefix("BusinessTravel_")
        if mode not in SHARED_BT_EC_MODES:
            continue
        dup = list(row)
        dup[1] = f"EmployeeCommuting_{mode}"
        to_append.append(dup)
        dup_count += 1

    new_rows.extend(to_append)
    print(f"  Transform counters: {dict(total)}")
    print(f"  EmployeeCommuting duplicates added: {dup_count}")
    print(f"  Rows after: {len(new_rows)}")

    # Validate (taxonomy ∪ original: legacy DEFRA refrigerant paths may differ from taxonomy file)
    bad_ests = [r[1] for r in new_rows if r[1] and r[1] not in valid_ests]
    if bad_ests:
        uniq = sorted(set(bad_ests))
        print(f"  ERROR: Unknown ESTs: {uniq[:20]}...")
        sys.exit(1)

    if any("PersonTravel" in r[1] for r in new_rows):
        print("  ERROR: PersonTravel still present")
        sys.exit(1)

    if any(r[1].startswith("EmployeeCommuting_Homeworking_") for r in new_rows):
        print("  ERROR: Unflattened homeworking EST")
        sys.exit(1)

    keys: set[tuple[str, str, str]] = set()
    for r in new_rows:
        k = (r[0], r[1], r[2])
        if k in keys:
            print(f"  ERROR duplicate key: {k}")
            sys.exit(1)
        keys.add(k)

    if len(new_rows) != 2855:
        print(f"  ERROR: expected 2855 rows, got {len(new_rows)}")
        sys.exit(1)

    if review:
        print(f"  Review flags ({len(review)}):")
        for line in review[:15]:
            print(f"    - {line}")
        if len(review) > 15:
            print(f"    ... and {len(review) - 15} more")

    backup_file(DEFRA_PATH)
    with open(DEFRA_PATH, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, quoting=csv.QUOTE_MINIMAL)
        w.writerow(header)
        w.writerows(new_rows)
    print(f"  Wrote {DEFRA_PATH}")


def epa_normalize_cabin(v: str) -> str:
    return "AveragePassenger" if v == "Average passenger" else v


def epa_normalize_haul(v: str) -> str:
    m = {"Short-haul": "ShortHaul", "Medium-haul": "MediumHaul", "Long-haul": "LongHaul"}
    return m.get(v, v)


def epa_normalize_vst(v: str) -> str:
    m = {
        "National Rail": "NationalRail",
        "Light Rail": "LightRailAndTram",
        "Local bus": "LocalBus",
    }
    return m.get(v, v)


def epa_process() -> None:
    print("\n=== EPAEFHUB ===")
    taxonomy = load_taxonomy_ests(TAXONOMY_CSV)

    with open(EPAEFHUB_PATH, newline="", encoding="utf-8-sig") as f:
        reader = csv.reader(f)
        header = next(reader)
        rows = [list(r) for r in reader]

    original_ests = {r[1] for r in rows}
    valid_ests = taxonomy | original_ests

    print(f"  Rows before: {len(rows)}")
    new_rows: list[list[str]] = []

    for row in rows:
        est = row[EPA_IDX["est"]]
        if "PersonTravel" not in est:
            new_rows.append(row)
            continue

        parts = est.split("_")
        if len(parts) < 2 or parts[0] != "PersonTravel":
            new_rows.append(row)
            continue

        mode = parts[1]
        row = list(row)
        row[EPA_IDX["est"]] = f"BusinessTravel_{mode}"

        if row[EPA_IDX["vehicle_sub_type"]]:
            row[EPA_IDX["vehicle_sub_type"]] = epa_normalize_vst(row[EPA_IDX["vehicle_sub_type"]].strip())
        if row[EPA_IDX["cabin_class"]]:
            row[EPA_IDX["cabin_class"]] = epa_normalize_cabin(row[EPA_IDX["cabin_class"]].strip())
        if row[EPA_IDX["haul_length"]]:
            row[EPA_IDX["haul_length"]] = epa_normalize_haul(row[EPA_IDX["haul_length"]].strip())
        if mode == "Air" and (row[EPA_IDX["vehicle_type"]] or "").strip() == "Aircraft":
            row[EPA_IDX["vehicle_type"]] = ""

        dup = list(row)
        dup[EPA_IDX["est"]] = f"EmployeeCommuting_{mode}"
        new_rows.append(row)
        new_rows.append(dup)

    print(f"  Rows after: {len(new_rows)}")

    bad = [r[1] for r in new_rows if r[1] and r[1] not in valid_ests]
    if bad:
        print(f"  ERROR unknown EST: {sorted(set(bad))[:15]}")
        sys.exit(1)

    if any("PersonTravel" in r[1] for r in new_rows):
        print("  ERROR PersonTravel remains")
        sys.exit(1)

    keys: set[tuple[str, str, str]] = set()
    for r in new_rows:
        k = (r[0], r[1], r[2])
        if k in keys:
            print(f"  ERROR dup key {k}")
            sys.exit(1)
        keys.add(k)

    if len(new_rows) != 348:
        print(f"  ERROR expected 348 rows got {len(new_rows)}")
        sys.exit(1)

    backup_file(EPAEFHUB_PATH)
    with open(EPAEFHUB_PATH, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(new_rows)
    print(f"  Wrote {EPAEFHUB_PATH}")


def iea_electric_process() -> None:
    print("\n=== IEA ElectricPower ===")
    with open(IEA_ELECTRIC_PATH, newline="", encoding="utf-8-sig") as f:
        reader = csv.reader(f)
        header = next(reader)
        rows = [list(r) for r in reader]

    patterns = Counter()
    for row in rows:
        fcl = (row[IEA_IDX["fuel_combustion_lifecycle"]] or "").strip()
        lcp = (row[IEA_IDX["lifecycle_coverage_profile"]] or "").strip()
        patterns[(fcl, lcp)] += 1
    print(f"  Before patterns: {dict(patterns)}")

    for row in rows:
        fcl = (row[IEA_IDX["fuel_combustion_lifecycle"]] or "").strip()
        lcp = (row[IEA_IDX["lifecycle_coverage_profile"]] or "").strip()
        row[IEA_IDX["fuel_combustion_lifecycle"]] = ""
        if fcl == "TTW" and lcp == "TDLoss":
            row[IEA_IDX["lifecycle_coverage_profile"]] = "Standard"
        elif fcl == "WTT" and lcp == "":
            row[IEA_IDX["lifecycle_coverage_profile"]] = "WTT"
        elif fcl == "" and lcp == "TDLoss":
            row[IEA_IDX["lifecycle_coverage_profile"]] = "TDLoss"
        else:
            print(f"  ERROR unexpected pattern: fcl={fcl!r} lcp={lcp!r}")
            sys.exit(1)

    after = Counter((r[4], r[5]) for r in rows)
    print(f"  After patterns: {dict(after)}")
    print(f"  Rows: {len(rows)}")

    if len(rows) != 4424:
        print(f"  ERROR expected 4424 rows")
        sys.exit(1)

    backup_file(IEA_ELECTRIC_PATH)
    with open(IEA_ELECTRIC_PATH, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)
    print(f"  Wrote {IEA_ELECTRIC_PATH}")


def main() -> None:
    print("update_mapping_csvs_hierarchy.py")
    defra_process()
    epa_process()
    iea_electric_process()
    print("\nDone.")


if __name__ == "__main__":
    main()
