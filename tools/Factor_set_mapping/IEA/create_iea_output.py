from __future__ import annotations

import csv
import sys
from collections import Counter
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parents[2]
REFERENCE_DIR = REPO_ROOT / "reference_documentation"
SOURCE_DIR = REFERENCE_DIR / "IEA"
RULES_DIR = SCRIPT_DIR / "rules"
OUTPUT_DIR = SCRIPT_DIR / "output"
VALIDATION_DIR = OUTPUT_DIR / "Validation"

EMISSION_FACTORS_CSV = REFERENCE_DIR / "EmissionFactors.csv"
COUNTRY_STATE_CSV = REFERENCE_DIR / "Country_State.csv"
TAXONOMY_CSV = REFERENCE_DIR / "Data_Asset_list_with_levels.csv"
EST_MAPPING_CSV = RULES_DIR / "iea_est_mapping.csv"

ELECTRIC_SOURCES = [
    {
        "label": "gas_t_and_d",
        "path": SOURCE_DIR / "IEA Gas Factors & T&D Loss.csv",
        "fuel_combustion_lifecycle": "",
        "lifecycle_coverage_profile": "Standard",
    },
    {
        "label": "fuel_lifecycle_t_and_d",
        "path": SOURCE_DIR / "IEA Fuel LifeCycle T&D Loss.csv",
        "fuel_combustion_lifecycle": "",
        "lifecycle_coverage_profile": "TDLoss",
    },
    {
        "label": "total_upstream",
        "path": SOURCE_DIR / "IEA Total upstream factors mapping.csv",
        "fuel_combustion_lifecycle": "",
        "lifecycle_coverage_profile": "WTT",
    },
]

DIRECT_COMBUSTION_SOURCE = SOURCE_DIR / "IEA Direct Combustion.csv"

ELECTRIC_OUTPUT = OUTPUT_DIR / "IEA - Emission Factors_2025_ElectricPower.csv"
COMBUSTION_OUTPUT = OUTPUT_DIR / "IEA - Emission Factors_2025_StationaryCombustion.csv"
GAP_REPORT = VALIDATION_DIR / "IEA_gap_report.md"

sys.path.insert(0, str(SCRIPT_DIR.parent))
from shared.uom_lookup import get_uom_code
from cleanup_csv_to_template import apply_lifecycle_mutex, canonical_est_root, derive_scope

ELECTRIC_COLUMNS = [
    "Emission Factor Name",
    "EST",
    "Usage UOM",
    "platform_ef_year",
    "scope",
    "scope_3_category",
    "decision_point_Fuel Combustion Lifecycle",
    "decision_point_Lifecycle Coverage Profile",
    "data_asset_Business Entity_Location_Country",
]

COMBUSTION_COLUMNS = [
    "Emission Factor Name",
    "EST",
    "Usage UOM",
    "platform_ef_year",
    "scope",
    "scope_3_category",
    "decision_point_Fuel Combustion Lifecycle",
    "data_asset_Business Entity_Location_Country",
]

PLATFORM_GEO_OVERRIDES = {
    "Burkina Faso": "Burkina Faso*",
    "Chad": "Chad*",
    "China": "China (PR of China and Hong Kong China)",
    "Global": "World",
    "Greenland": "Greenland*",
    "Mali": "Mali*",
    "Mauritania": "Mauritania*",
    "Palestinian Authority": "Palestinian Authority*",
}

# Maps IEA source geography names to platform Country_Name values from Country_State.csv.
# Entries that map to "" are regional aggregates or geographies with no platform country entry.
IEA_GEO_TO_PLATFORM_COUNTRY: dict[str, str] = {
    # IEA name differs from platform Country_Name
    "Bolivarian Republic of Venezuela": "Venezuela",
    "Cabo Verde": "Cape Verde",
    "Chinese Taipei": "Taiwan (Chinese Taipei)",
    "Cote d'Ivoire": "Cote d'lvoire",
    "Democratic People's Republic of Korea": "North Korea",
    "Democratic Republic of the Congo": "Congo, the Democratic Republic of the",
    "Fiji": "Fiji Islands",
    "Gambia": "The Gambia",
    "Islamic Republic of Iran": "Iran",
    "Kingdom of Eswatini": "Eswatini",
    "Korea": "South Korea",
    "Lao People's Democratic Republic": "Lao",
    "Micronesia (Federated States of)": "Micronesia",
    "Palestinian Authority": "Palestine",
    "People's Republic of China": "China",
    "Plurinational State of Bolivia": "Bolivia",
    "Republic of Moldova": "Moldova",
    "Republic of North Macedonia": "North Macedonia",
    "Republic of T\x83\xfcrkiye": "Turkiye",
    "Republic of Türkiye": "Turkiye",
    "Russian Federation": "Russia",
    "Slovak Republic": "Slovakia",
    "Syrian Arab Republic": "Syria",
    "United Kingdom": "United Kingdom of Great Britain and Northern Ireland",
    "United Republic of Tanzania": "Tanzania",
    "United States": "United States of America",
    "Viet Nam": "Vietnam",
    # Non-aggregate geos where the platform publishes combustion data under
    # these exact labels; mirror them so downstream joins can use country.
    "Gibraltar": "Gibraltar",
    "Greenland": "Greenland",
    "Hong Kong (China)": "Hong Kong",
    "Curacao/Netherlands Antilles": "Netherlands Antilles",
    "Czech Republic": "Czechia",
    "Netherlands": "Netherlands, Kingdom of the",
    "Other Africa": "Other Africa",
    "Other non-OECD Americas": "Other non-OECD Americas",
    # Platform has no standalone entry for these
    "Republic of the Congo": "",
    # Regional aggregates -> blank
    "ASEAN": "",
    "Africa": "",
    "Americas (UN)": "",
    "Annex B Countries (Kyoto Protocol)": "",
    "Annex I Countries (UNFCCC)": "",
    "Annex I EIT (UNFCCC)": "",
    "Annex II Asia Oceania (UNFCCC)": "",
    "Annex II Countries (UNFCCC)": "",
    "Annex II Europe (UNFCCC)": "",
    "Annex II North America (UNFCCC)": "",
    "Asia (UN)": "",
    "China (PR of China and Hong Kong China)": "",
    "Europe (UN)": "",
    "European Union": "",
    "European Union (with UK)": "",
    "Former Yugoslavia": "",
    "G20": "",
    "G7": "",
    "G8": "",
    "Global": "",
    "IEA Total": "",
    "IEA and Accession/Association countries": "",
    "Memo: Former Soviet Union": "",
    "Middle East": "",
    "Non-OECD Americas": "",
    "Non-OECD Asia (excluding China)": "",
    "Non-OECD Europe and Eurasia": "",
    "Non-OECD Total": "",
    "Non-annex I Countries (UNFCCC)": "",
    "OECD Americas": "",
    "OECD Asia Oceania": "",
    "OECD Europe": "",
    "OECD Total": "",
    "OPEC": "",
    "Oceania (UN)": "",
    "Other non-OECD Asia": "",
    "World": "",
}

KEEP_COMBUSTION_UNITS = {
    "kgCO2eq/kgfuel": "kg",
    "kgCO2 per m3 fuel": "m^3",
}

COMBUSTION_EF_NAME_OVERRIDES = {
    "Oil shale and oil sands": "Oilshale and oil sands",
}


def load_platform_names() -> set[str]:
    with open(EMISSION_FACTORS_CSV, newline="", encoding="utf-8-sig") as handle:
        return {row["Name"].strip() for row in csv.DictReader(handle) if row["Name"].strip()}


def load_platform_country_names() -> set[str]:
    """Load canonical country names from Country_State.csv (Country_Name column)."""
    names: set[str] = set()
    with open(COUNTRY_STATE_CSV, newline="", encoding="utf-8-sig") as handle:
        for row in csv.DictReader(handle):
            country = (row.get("Country_Name") or "").strip()
            if country:
                names.add(country)
    return names


def load_taxonomy_ests() -> set[str]:
    ests: set[str] = set()
    with open(TAXONOMY_CSV, newline="", encoding="utf-8-sig") as handle:
        reader = csv.reader(handle)
        for row in reader:
            if not row or row[0] == "Level 0":
                continue
            parts = [normalize_taxonomy_part(part) for part in row if part.strip()]
            if parts:
                ests.add("_".join(parts))
    return ests


def normalize_taxonomy_part(value: str) -> str:
    return value.replace(" ", "")


def load_est_mapping() -> dict[str, str]:
    mapping: dict[str, str] = {}
    with open(EST_MAPPING_CSV, newline="", encoding="utf-8-sig") as handle:
        for row in csv.DictReader(handle):
            mapping[(row.get("Normalized Activity Name") or "").strip()] = (row.get("EST") or "").strip()
    return mapping


def resolve_platform_geo_name(source_geo: str) -> str:
    return PLATFORM_GEO_OVERRIDES.get(source_geo, source_geo)


def resolve_country_name(
    source_geo: str,
    platform_country_names: set[str],
) -> str:
    """Resolve an IEA source geography to a platform Country_Name value.

    Uses Country_Name from Country_State.csv as the canonical reference.
    Never uses State_Name, which is reserved for subnational data.
    Returns "" for regional aggregates and geographies with no platform entry.
    """
    clean = source_geo.rstrip("*")

    # Explicit mapping table covers all known differences and aggregates
    if clean in IEA_GEO_TO_PLATFORM_COUNTRY:
        return IEA_GEO_TO_PLATFORM_COUNTRY[clean]

    # Direct match against platform country names
    if clean in platform_country_names:
        return clean

    return ""


def parse_optional_float(value: str) -> float | None:
    text = (value or "").strip()
    if not text:
        return None
    return float(text)


def compute_combustion_total_kgco2e(row: dict[str, str]) -> float | None:
    co2 = parse_optional_float(row.get("CO2 (CO2eq)", ""))
    ch4 = parse_optional_float(row.get("CH4 (CO2eq)", ""))
    n2o = parse_optional_float(row.get("N2O (CO2eq)", ""))

    if co2 is None and ch4 is None and n2o is None:
        return None

    return (co2 or 0.0) + ((ch4 or 0.0) / 1000.0) + ((n2o or 0.0) / 1000.0)


def write_csv(path: Path, columns: list[str], rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def finalize_row(row: dict[str, str]) -> dict[str, str]:
    scope, scope_3_category = derive_scope(canonical_est_root(row.get("EST", "")))
    row["scope"] = scope
    row["scope_3_category"] = scope_3_category
    finalized, _ = apply_lifecycle_mutex(row)
    if "decision_point_fuel_combustion_lifecycle" in finalized:
        finalized["decision_point_Fuel Combustion Lifecycle"] = finalized.pop(
            "decision_point_fuel_combustion_lifecycle"
        )
    if "decision_point_lifecycle_coverage_profile" in finalized:
        finalized["decision_point_Lifecycle Coverage Profile"] = finalized.pop(
            "decision_point_lifecycle_coverage_profile"
        )
    return finalized


def dedupe_rows(columns: list[str], rows: list[dict[str, str]]) -> list[dict[str, str]]:
    seen: set[tuple[str, ...]] = set()
    deduped: list[dict[str, str]] = []

    for row in rows:
        key = tuple(row.get(column, "") for column in columns)
        if key in seen:
            continue
        seen.add(key)
        deduped.append(row)

    return deduped


def process_electric_rows(
    platform_names: set[str],
    platform_country_names: set[str],
) -> tuple[list[dict[str, str]], dict[str, object]]:
    rows: list[dict[str, str]] = []
    stats: dict[str, object] = {
        "source_rows": 0,
        "blank_value_rows": 0,
        "blank_country_geos": Counter(),
        "missing_platform_names": Counter(),
    }

    usage_uom = get_uom_code("kWh")
    if usage_uom != "kWh":
        raise ValueError(f"Expected kWh UOM code, got: {usage_uom}")

    for spec in ELECTRIC_SOURCES:
        with open(spec["path"], newline="", encoding="utf-8-sig") as handle:
            for row in csv.DictReader(handle):
                stats["source_rows"] += 1

                if not (row.get("CO2 (CO2eq)") or "").strip():
                    stats["blank_value_rows"] += 1
                    continue

                source_geo = (row.get("Country/Geography") or "").strip()
                platform_geo = resolve_platform_geo_name(source_geo)
                country_name = resolve_country_name(source_geo, platform_country_names)

                if not country_name:
                    blank_counter: Counter = stats["blank_country_geos"]  # type: ignore[assignment]
                    blank_counter[platform_geo] += 1

                ef_name = f"Electric Power - {platform_geo} - {(row.get('Year') or '').strip()}"
                if ef_name not in platform_names:
                    missing_counter: Counter = stats["missing_platform_names"]  # type: ignore[assignment]
                    missing_counter[ef_name] += 1

                rows.append(
                    finalize_row(
                        {
                            "Emission Factor Name": ef_name,
                            "EST": "OffSitePurchasedPower_ElectricPower",
                            "Usage UOM": usage_uom,
                            "platform_ef_year": (row.get("Year") or "").strip(),
                            "decision_point_fuel_combustion_lifecycle": spec["fuel_combustion_lifecycle"],
                            "decision_point_lifecycle_coverage_profile": spec["lifecycle_coverage_profile"],
                            "data_asset_Business Entity_Location_Country": country_name,
                        }
                    )
                )

    rows = dedupe_rows(ELECTRIC_COLUMNS, rows)
    rows.sort(
        key=lambda row: (
            row["Emission Factor Name"],
            row["platform_ef_year"],
            row["decision_point_Fuel Combustion Lifecycle"],
            row["decision_point_Lifecycle Coverage Profile"],
            row["data_asset_Business Entity_Location_Country"],
        )
    )
    return rows, stats


def process_combustion_rows(
    platform_names: set[str],
    est_mapping: dict[str, str],
    taxonomy_ests: set[str],
    platform_country_names: set[str],
) -> tuple[list[dict[str, str]], dict[str, object]]:
    rows: list[dict[str, str]] = []
    stats: dict[str, object] = {
        "source_rows": 0,
        "dropped_duplicate_prc_rows": 0,
        "filtered_duplicate_unit_rows": 0,
        "blank_factor_rows": 0,
        "unmapped_est_rows": 0,
        "invalid_taxonomy_ests": Counter(),
        "unmapped_activities": Counter(),
        "blank_country_geos": Counter(),
        "missing_platform_names": Counter(),
    }

    with open(DIRECT_COMBUSTION_SOURCE, newline="", encoding="utf-8-sig") as handle:
        for row in csv.DictReader(handle):
            stats["source_rows"] += 1

            source_geo = (row.get("Country/Geography") or "").strip()
            if source_geo == "People's Republic of China":
                stats["dropped_duplicate_prc_rows"] += 1
                continue

            source_unit = (row.get("Unit") or "").strip()
            if source_unit not in KEEP_COMBUSTION_UNITS:
                stats["filtered_duplicate_unit_rows"] += 1
                continue

            total_co2e = compute_combustion_total_kgco2e(row)
            if total_co2e is None:
                stats["blank_factor_rows"] += 1
                continue

            normalized_activity = (row.get("Normalized Activity Name") or "").strip()
            est = est_mapping.get(normalized_activity, "")
            if not est:
                stats["unmapped_est_rows"] += 1
                unmapped_counter: Counter = stats["unmapped_activities"]  # type: ignore[assignment]
                unmapped_counter[normalized_activity] += 1
                continue

            if est not in taxonomy_ests:
                invalid_counter: Counter = stats["invalid_taxonomy_ests"]  # type: ignore[assignment]
                invalid_counter[est] += 1
                continue

            usage_uom = KEEP_COMBUSTION_UNITS[source_unit]
            usage_uom = get_uom_code(usage_uom)
            if usage_uom not in {"kg", "m^3"}:
                raise ValueError(f"Unexpected Usage UOM code for {source_unit}: {usage_uom}")

            country_name = resolve_country_name(source_geo, platform_country_names)
            if not country_name:
                blank_counter: Counter = stats["blank_country_geos"]  # type: ignore[assignment]
                blank_counter[source_geo] += 1

            ef_name = (row.get("Product") or "").strip()
            ef_name = COMBUSTION_EF_NAME_OVERRIDES.get(ef_name, ef_name)
            if ef_name not in platform_names:
                missing_counter: Counter = stats["missing_platform_names"]  # type: ignore[assignment]
                missing_counter[ef_name] += 1

            rows.append(
                finalize_row(
                    {
                        "Emission Factor Name": ef_name,
                        "EST": est,
                        "Usage UOM": usage_uom,
                        "platform_ef_year": (row.get("Year") or "").strip(),
                        "decision_point_fuel_combustion_lifecycle": "TTW",
                        "data_asset_Business Entity_Location_Country": country_name,
                    }
                )
            )

    rows = dedupe_rows(COMBUSTION_COLUMNS, rows)
    rows.sort(
        key=lambda row: (
            row["Emission Factor Name"],
            row["platform_ef_year"],
            row["Usage UOM"],
            row["data_asset_Business Entity_Location_Country"],
        )
    )
    return rows, stats


def format_counter(counter: Counter, limit: int = 50) -> list[str]:
    if not counter:
        return ["- none"]
    lines: list[str] = []
    for key, count in counter.most_common(limit):
        lines.append(f"- `{key}`: {count}")
    if len(counter) > limit:
        lines.append(f"- ... and {len(counter) - limit} more")
    return lines


def write_gap_report(
    electric_rows: list[dict[str, str]],
    combustion_rows: list[dict[str, str]],
    electric_stats: dict[str, object],
    combustion_stats: dict[str, object],
) -> None:
    VALIDATION_DIR.mkdir(parents=True, exist_ok=True)

    electric_missing: Counter = electric_stats["missing_platform_names"]  # type: ignore[assignment]
    electric_blank_country: Counter = electric_stats["blank_country_geos"]  # type: ignore[assignment]
    combustion_missing: Counter = combustion_stats["missing_platform_names"]  # type: ignore[assignment]
    combustion_blank_country: Counter = combustion_stats["blank_country_geos"]  # type: ignore[assignment]
    unmapped_activities: Counter = combustion_stats["unmapped_activities"]  # type: ignore[assignment]
    invalid_ests: Counter = combustion_stats["invalid_taxonomy_ests"]  # type: ignore[assignment]

    lines = [
        "# IEA Gap Report",
        "",
        "## Output Summary",
        "",
        f"- Electric Power rows written: {len(electric_rows)}",
        f"- Stationary Combustion rows written: {len(combustion_rows)}",
        "",
        "## Electric Power",
        "",
        f"- Source rows read: {electric_stats['source_rows']}",
        f"- Rows skipped because factor value was blank: {electric_stats['blank_value_rows']}",
        f"- Rows with blank `data_asset_Business Entity_Location_Country`: {sum(electric_blank_country.values())}",
        f"- Missing platform EF names: {len(electric_missing)} unique names",
        "",
        "Missing platform EF names:",
        *format_counter(electric_missing),
        "",
        "Blank country-name geographies:",
        *format_counter(electric_blank_country),
        "",
        "## Stationary Combustion",
        "",
        f"- Source rows read: {combustion_stats['source_rows']}",
        f"- Dropped `People's Republic of China` duplicate rows: {combustion_stats['dropped_duplicate_prc_rows']}",
        f"- Filtered duplicate source-unit rows (`gCO2 per kg fuel` / `gCO2eq/m3`): {combustion_stats['filtered_duplicate_unit_rows']}",
        f"- Rows skipped because all factor values were blank: {combustion_stats['blank_factor_rows']}",
        f"- Rows skipped because EST mapping was blank: {combustion_stats['unmapped_est_rows']}",
        f"- Rows with blank `data_asset_Business Entity_Location_Country`: {sum(combustion_blank_country.values())}",
        f"- Missing platform EF names: {len(combustion_missing)} unique names",
        "",
        "Missing platform EF names:",
        *format_counter(combustion_missing),
        "",
        "Unmapped normalized activities:",
        *format_counter(unmapped_activities),
        "",
        "Invalid EST values not found in taxonomy reference:",
        *format_counter(invalid_ests),
        "",
        "Blank country-name geographies:",
        *format_counter(combustion_blank_country),
        "",
    ]

    GAP_REPORT.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    VALIDATION_DIR.mkdir(parents=True, exist_ok=True)

    platform_names = load_platform_names()
    platform_country_names = load_platform_country_names()
    taxonomy_ests = load_taxonomy_ests()
    est_mapping = load_est_mapping()

    electric_rows, electric_stats = process_electric_rows(
        platform_names,
        platform_country_names,
    )
    combustion_rows, combustion_stats = process_combustion_rows(
        platform_names,
        est_mapping,
        taxonomy_ests,
        platform_country_names,
    )

    write_csv(ELECTRIC_OUTPUT, ELECTRIC_COLUMNS, electric_rows)
    write_csv(COMBUSTION_OUTPUT, COMBUSTION_COLUMNS, combustion_rows)
    write_gap_report(electric_rows, combustion_rows, electric_stats, combustion_stats)

    print(f"Wrote {len(electric_rows)} electric rows to {ELECTRIC_OUTPUT}")
    print(f"Wrote {len(combustion_rows)} combustion rows to {COMBUSTION_OUTPUT}")
    print(f"Wrote gap report to {GAP_REPORT}")


if __name__ == "__main__":
    main()
