from __future__ import annotations

import csv
import re
from collections import Counter, defaultdict
from pathlib import Path

from create_iea_output import IEA_GEO_TO_PLATFORM_COUNTRY, PLATFORM_GEO_OVERRIDES


SCRIPT_DIR = Path(__file__).resolve().parent
RULES_DIR = SCRIPT_DIR / "rules"
OUTPUT_DIR = SCRIPT_DIR / "output"
VALIDATION_DIR = OUTPUT_DIR / "Validation"

CACHE_PATH = RULES_DIR / "platform_ef_name_cache.csv"
GAP_REPORT_PATH = VALIDATION_DIR / "platform_name_gap_report.md"

COMBUSTION_OUTPUT = OUTPUT_DIR / "IEA - Emission Factors_2025_StationaryCombustion.csv"
ELECTRIC_OUTPUT = OUTPUT_DIR / "IEA - Emission Factors_2025_ElectricPower.csv"

COUNTRY_COLUMN = "data_asset_Business Entity_Location_Country"
LIFECYCLE_PROFILE_COLUMN = "decision_point_Lifecycle Coverage Profile"

# Map our historical combustion EF names (as produced by create_iea_output.py)
# to the current platform names. Needed when the upstream EF naming convention
# drifts but we aren't allowed to modify create_iea_output.py.
COMBUSTION_NAME_FIX: dict[str, str] = {
    "Oilshale and oil sands": "Oil shale and oil sands",
}


def canonicalize_combustion_name(name: str) -> str:
    # Only rewrites the fuel segment when the full name follows
    # "Direct combustion - <fuel> - <country> - <year>". Leaves short names
    # (e.g. the legacy "Oilshale and oil sands" used before platform renames)
    # untouched so they can still match via the (old_name, year, country) index.
    text = (name or "").strip()
    prefix = "Direct combustion - "
    if text.startswith(prefix):
        remainder = text[len(prefix) :]
        parts = remainder.rsplit(" - ", 2)
        if len(parts) == 3:
            fuel, country, year = parts
            fixed_fuel = COMBUSTION_NAME_FIX.get(fuel, fuel)
            if fixed_fuel != fuel:
                return f"{prefix}{fixed_fuel} - {country} - {year}"
    return text


def normalize_text(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", (value or "").strip().lower())


def normalize_profile(value: str) -> str:
    text = (value or "").strip()
    return "T&D Loss" if text == "TDLoss" else text


def parse_electric_old_name(old_name: str) -> tuple[str, str]:
    # Handles both the legacy "Electric Power - X - YYYY" name and the
    # newer platform-normalized electric prefixes so we can always recover
    # a region/year from the Emission Factor Name when other columns
    # (notably the country column) are blank.
    patterns = (
        r"^Electric [pP]ower - (.+) - (\d{4})$",
        r"^FuelCycle WTT - (.+) - (\d{4})$",
        r"^Life cycle T&D Loss - (.+) - (\d{4})$",
        r"^T&D losses adjustment - (.+) - (\d{4})$",
        r"^Total upstream WTT - (.+) - (\d{4})$",
    )
    text = (old_name or "").strip()
    for pattern in patterns:
        match = re.match(pattern, text)
        if match:
            return match.group(1).strip(), match.group(2).strip()
    return "", ""


def parse_cache_geo_name(platform_name: str) -> str:
    for pattern in (
        r"^Electric power - (.+) - (\d{4})$",
        r"^FuelCycle WTT - (.+) - (\d{4})$",
        r"^Life cycle T&D Loss - (.+) - (\d{4})$",
        r"^T&D losses adjustment - (.+) - (\d{4})$",
        r"^Total upstream WTT - (.+) - (\d{4})$",
    ):
        match = re.match(pattern, (platform_name or "").strip())
        if match:
            return match.group(1).strip()
    return ""


def parse_combustion_country_name(platform_name: str) -> str:
    text = (platform_name or "").strip()
    prefix = "Direct combustion - "
    if not text.startswith(prefix):
        return ""
    remainder = text[len(prefix) :]
    parts = remainder.rsplit(" - ", 2)
    if len(parts) != 3:
        return ""
    _, country, _ = parts
    return country.strip()


def normalize_country_segments(name: str) -> str:
    return (name or "").strip()


def build_alias_lookup() -> dict[str, set[str]]:
    aliases: dict[str, set[str]] = defaultdict(set)
    for iea_geo, platform_country in IEA_GEO_TO_PLATFORM_COUNTRY.items():
        clean_iea = iea_geo.rstrip("*")
        clean_platform = platform_country.rstrip("*")
        aliases[clean_iea].add(clean_iea)
        if clean_platform:
            aliases[clean_iea].add(clean_platform)
            aliases[clean_platform].add(clean_iea)
            aliases[clean_platform].add(clean_platform)
    for source_geo, platform_geo in PLATFORM_GEO_OVERRIDES.items():
        clean_platform = platform_geo.rstrip("*")
        aliases[source_geo].add(source_geo)
        aliases[source_geo].add(clean_platform)
        aliases[clean_platform].add(source_geo)
        aliases[clean_platform].add(clean_platform)

    # Platform display names do not always match Country_State.csv country names.
    # Add explicit bi-directional aliases for the platform's longer "formal" labels
    # and for local variants used in our output CSVs.
    explicit_pairs: list[tuple[str, str]] = [
        ("Czech Republic", "Czechia"),
        ("Venezuela", "Bolivarian Republic of Venezuela"),
        ("Venezuela", "Venezuela, Bolivarian Republic of"),
        ("Bolivarian Republic of Venezuela", "Venezuela, Bolivarian Republic of"),
        ("Iran", "Islamic Republic of Iran"),
        ("Iran", "Iran, Islamic Republic of"),
        ("Islamic Republic of Iran", "Iran, Islamic Republic of"),
        ("Bolivia", "Plurinational State of Bolivia"),
        ("Bolivia", "Bolivia, Plurinational State of"),
        ("Plurinational State of Bolivia", "Bolivia, Plurinational State of"),
        ("Moldova", "Republic of Moldova"),
        ("Moldova", "Moldova, Republic of"),
        ("Republic of Moldova", "Moldova, Republic of"),
        ("North Korea", "Democratic People's Republic of Korea"),
        ("North Korea", "Korea, Democratic People's Republic of"),
        ("Democratic People's Republic of Korea", "Korea, Democratic People's Republic of"),
        ("South Korea", "Republic of Korea"),
        ("South Korea", "Korea, Republic of"),
        ("Republic of Korea", "Korea, Republic of"),
        ("Russia", "Russian Federation"),
        ("Netherlands", "Kingdom of the Netherlands"),
        ("Netherlands", "Netherlands, Kingdom of the"),
        ("Kingdom of the Netherlands", "Netherlands, Kingdom of the"),
        ("United States of America", "USA"),
        ("United States of America", "United States"),
        ("United States", "United States of America"),
        ("United Kingdom of Great Britain and Northern Ireland", "UK"),
        ("United Kingdom of Great Britain and Northern Ireland", "United Kingdom"),
        ("United Kingdom", "United Kingdom of Great Britain and Northern Ireland"),
        ("Eswatini", "Kingdom of Eswatini"),
        ("Lao", "Lao People's Democratic Republic"),
        ("Laos", "Lao People's Democratic Republic"),
        ("Syria", "Syrian Arab Republic"),
        ("Tanzania", "United Republic of Tanzania"),
        ("Tanzania", "Tanzania, United Republic of"),
        ("United Republic of Tanzania", "Tanzania, United Republic of"),
        ("Vietnam", "Viet Nam"),
        ("Turkey", "Türkiye"),
        ("Turkey", "Turkiye"),
        ("Türkiye", "Turkiye"),
        ("Palestine", "State of Palestine"),
        ("Palestine", "Palestine, State of"),
        ("State of Palestine", "Palestine, State of"),
        ("Congo (DRC)", "Democratic Republic of the Congo"),
        ("Congo (DRC)", "Congo, Democratic Republic of the"),
        ("Democratic Republic of the Congo", "Congo, Democratic Republic of the"),
        ("Taiwan", "Chinese Taipei"),
        ("Taiwan", "Taiwan, Province of China"),
        ("Taiwan (Chinese Taipei)", "Chinese Taipei"),
        ("Taiwan (Chinese Taipei)", "Taiwan, Province of China"),
        ("Chinese Taipei", "Taiwan, Province of China"),
        ("Cote d'Ivoire", "Côte d'Ivoire"),
        ("Cote d'Ivoire", "Cote d'lvoire"),
        ("Côte d'Ivoire", "Cote d'lvoire"),
        # Netherlands Antilles is the platform's label; our local data uses the
        # "Curacao/Netherlands Antilles" legacy label.
        ("Curacao/Netherlands Antilles", "Netherlands Antilles"),
        # Platform groups PRC and Hong Kong under regionality "Hong Kong"; expose
        # both China variants so lookup by "China" or "Hong Kong" finds them.
        ("China", "Hong Kong"),
        ("People's Republic of China", "Hong Kong"),
        ("China (PR of China and Hong Kong China)", "Hong Kong"),
        ("Hong Kong (China)", "Hong Kong"),
    ]
    for left, right in explicit_pairs:
        aliases[left].add(left)
        aliases[left].add(right)
        aliases[right].add(left)
        aliases[right].add(right)

    return aliases


ALIASES = build_alias_lookup()


def geo_candidates(value: str) -> set[str]:
    clean = (value or "").strip().rstrip("*")
    if not clean:
        return {""}
    values = {clean}
    values.update(ALIASES.get(clean, set()))
    return {normalize_text(item) for item in values if item or clean == ""}


def load_output_rows(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with open(path, newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        rows = [{key: (value or "") for key, value in row.items()} for row in reader]
        return list(reader.fieldnames or []), rows


def write_output_rows(path: Path, fieldnames: list[str], rows: list[dict[str, str]]) -> None:
    with open(path, "w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def build_indexes() -> tuple[
    dict[tuple[str, str, str], set[str]],
    dict[tuple[str, str, str], set[str]],
    dict[tuple[str, str], set[str]],
    list[str],
    list[str],
]:
    combustion: dict[tuple[str, str, str], set[str]] = defaultdict(set)
    electric: dict[tuple[str, str, str], set[str]] = defaultdict(set)
    combustion_exact: dict[tuple[str, str], set[str]] = defaultdict(set)
    electric_names: set[str] = set()
    combustion_names: set[str] = set()

    with open(CACHE_PATH, newline="", encoding="utf-8-sig") as handle:
        for idx, row in enumerate(csv.DictReader(handle), start=1):
            factor_type = (row.get("factor_type") or "").strip().lower()
            platform_name = (row.get("platform_name") or "").strip()
            year = (row.get("platform_ef_year") or "").strip()
            country = (row.get("country") or "").strip()
            old_name = (row.get("old_name_if_shown") or "").strip()
            profile = normalize_profile(
                row.get("decision_point_Lifecycle Coverage Profile")
                or row.get("decision_point_lifecycle_coverage_profile")
                or ""
            )

            if factor_type == "combustion" and old_name:
                combustion_names.add(platform_name)
                country_in_name = parse_combustion_country_name(platform_name) or country
                for key_country in geo_candidates(country_in_name):
                    combustion_exact[(year, key_country)].add(platform_name)
                country_in_name = parse_combustion_country_name(platform_name) or country
                for key_country in geo_candidates(country_in_name):
                    combustion[(normalize_text(old_name), year, key_country)].add(platform_name)
            elif factor_type in {"", "electric", "both"} and profile:
                if profile == "WTT" and not platform_name.startswith("FuelCycle WTT - "):
                    continue
                electric_names.add(platform_name)
                geo_name = parse_cache_geo_name(platform_name) or country
                for key_geo in geo_candidates(geo_name):
                    electric[(profile, year, key_geo)].add(platform_name)

            if idx % 5000 == 0:
                print(f"Indexed cache rows: {idx}")

    return combustion, electric, combustion_exact, sorted(combustion_names), sorted(electric_names)


def resolve_combustion(
    row: dict[str, str],
    combustion_index: dict[tuple[str, str, str], set[str]],
    combustion_exact_index: dict[tuple[str, str], set[str]],
) -> tuple[str, str, bool]:
    current_name = row["Emission Factor Name"]
    canonical_name = canonicalize_combustion_name(current_name)
    year = row["platform_ef_year"]
    country = row.get(COUNTRY_COLUMN, "")
    for candidate_country in geo_candidates(country):
        exact_names = combustion_exact_index.get((year, candidate_country), set())
        if canonical_name in exact_names:
            return canonical_name, "", True
        if current_name in exact_names:
            return current_name, "", True
        matches = combustion_index.get((normalize_text(current_name), year, candidate_country), set())
        if canonical_name in matches:
            return canonical_name, "", True
        if current_name in matches:
            return current_name, "", True
        if len(matches) == 1:
            return next(iter(matches)), "", True
        if len(matches) > 1:
            return current_name, sorted(matches)[0], False
    return current_name, "", False


def pick_preferred_electric(matches: set[str], profile: str) -> str:
    # Deterministic disambiguation for 1-to-many cache keys.
    # Per business decision (2026-04):
    #   * Prefer "T&D losses adjustment" over "Life cycle T&D Loss" for TDLoss rows.
    #   * Prefer "China (PR of China and Hong Kong China)" over "People's Republic of China"
    #     for Standard electric rows where the platform exposes both China variants.
    if profile == "T&D Loss":
        preferred = next((name for name in matches if name.startswith("T&D losses adjustment - ")), "")
        if preferred:
            return preferred
    if profile == "Standard":
        preferred = next(
            (
                name
                for name in matches
                if name.startswith("Electric power - China (PR of China and Hong Kong China) - ")
            ),
            "",
        )
        if preferred:
            return preferred
    return ""


def resolve_electric(row: dict[str, str], electric_index: dict[tuple[str, str, str], set[str]]) -> tuple[str, str, bool]:
    current_name = row["Emission Factor Name"]
    geo_from_name, year_from_name = parse_electric_old_name(current_name)
    year = row["platform_ef_year"] or year_from_name
    profile = normalize_profile(row.get(LIFECYCLE_PROFILE_COLUMN, ""))
    geo_name = row.get(COUNTRY_COLUMN, "") or geo_from_name
    for candidate_geo in geo_candidates(geo_name):
        matches = electric_index.get((profile, year, candidate_geo), set())
        if current_name in matches:
            return current_name, "", True
        if len(matches) == 1:
            return next(iter(matches)), "", True
        if len(matches) > 1:
            preferred = pick_preferred_electric(matches, profile)
            if preferred:
                return preferred, "", True
            return current_name, sorted(matches)[0], False
    return current_name, "", False


def update_file(
    path: Path,
    resolver,
    index: dict[tuple[str, str, str], set[str]],
    exact_index: dict[tuple[str, str], set[str]] | None = None,
) -> tuple[list[str], list[dict[str, str]], dict[str, object]]:
    # Unresolved rows are dropped from the output per business decision:
    # if we cannot map a local row to a platform EF name, we do not ship it.
    # Categories this covers today:
    #   - Electric WTT 2023 (platform publishes FuelCycle WTT only through 2022)
    #   - Electric platform gaps (e.g. Albania, Nepal, Paraguay, Ethiopia 2020)
    #   - Combustion rows for geos the platform does not cover (e.g. Afghanistan,
    #     true regional aggregates like ASEAN / Africa / OECD Total)
    fieldnames, rows = load_output_rows(path)
    updated_rows: list[dict[str, str]] = []
    renamed = 0
    already_matching = 0
    dropped = 0
    unresolved_rows: list[dict[str, str]] = []

    for idx, row in enumerate(rows, start=1):
        if exact_index is None:
            new_name, suggestion, resolved = resolver(row, index)
        else:
            new_name, suggestion, resolved = resolver(row, index, exact_index)
        old_name = row["Emission Factor Name"]
        normalized_name = normalize_country_segments(new_name)
        if resolved and normalized_name != old_name:
            row["Emission Factor Name"] = normalized_name
            renamed += 1
            updated_rows.append(row)
        elif resolved:
            already_matching += 1
            updated_rows.append(row)
        else:
            dropped += 1
            unresolved_rows.append(
                {
                    "old_name": old_name,
                    "est": row.get("EST", ""),
                    "year": row.get("platform_ef_year", ""),
                    "country": row.get(COUNTRY_COLUMN, ""),
                    "suggestion": suggestion,
                }
            )
        if idx % 5000 == 0:
            print(f"Processed {path.name}: {idx} rows")

    return fieldnames, updated_rows, {
        "row_count": len(rows),
        "matched": renamed,
        "resolved_without_change": already_matching,
        "dropped": dropped,
        "unresolved": len(unresolved_rows),
        "unresolved_rows": unresolved_rows,
    }


def format_unresolved(items: list[dict[str, str]], limit: int = 50) -> list[str]:
    if not items:
        return ["- none"]
    grouped: Counter[tuple[str, str, str, str, str]] = Counter()
    for item in items:
        grouped[(item["old_name"], item["est"], item["year"], item["country"], item["suggestion"])] += 1
    lines: list[str] = []
    for (old_name, est, year, country, suggestion), count in grouped.most_common(limit):
        lines.append(
            f"- `{old_name}` | EST=`{est}` | year=`{year}` | country=`{country}` "
            f"| best_guess=`{suggestion or 'none'}` | rows={count}"
        )
    if len(grouped) > limit:
        lines.append(f"- ... and {len(grouped) - limit} more")
    return lines


def write_gap_report(electric_stats: dict[str, object], combustion_stats: dict[str, object], duplicate_keys: list[str]) -> None:
    VALIDATION_DIR.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Platform Name Gap Report",
        "",
        "## Summary",
        "",
        f"- Electric rows processed: {electric_stats['row_count']}",
        f"- Electric rows renamed: {electric_stats['matched']}",
        f"- Electric rows already matching platform name: {electric_stats['resolved_without_change']}",
        f"- Electric rows dropped (unresolved): {electric_stats['dropped']}",
        f"- Combustion rows processed: {combustion_stats['row_count']}",
        f"- Combustion rows renamed: {combustion_stats['matched']}",
        f"- Combustion rows already matching platform name: {combustion_stats['resolved_without_change']}",
        f"- Combustion rows dropped (unresolved): {combustion_stats['dropped']}",
        "",
        "## Duplicate Cache Keys",
        "",
        *(["- none"] if not duplicate_keys else [f"- `{item}`" for item in duplicate_keys[:50]]),
        "",
        "## Electric Dropped (unresolved)",
        "",
        *format_unresolved(electric_stats["unresolved_rows"]),
        "",
        "## Combustion Dropped (unresolved)",
        "",
        *format_unresolved(combustion_stats["unresolved_rows"]),
        "",
    ]
    GAP_REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")


def detect_duplicate_keys(index: dict[tuple[str, str, str], set[str]], label: str) -> list[str]:
    return [f"{label} {key} -> {sorted(values)}" for key, values in index.items() if len(values) > 1]


def main() -> None:
    print("Building direct lookup indexes from cache...")
    combustion_index, electric_index, combustion_exact_index, combustion_names, electric_names = build_indexes()
    duplicate_keys = detect_duplicate_keys(combustion_index, "combustion") + detect_duplicate_keys(electric_index, "electric")

    print("Updating electric output...")
    electric_fieldnames, electric_rows, electric_stats = update_file(
        ELECTRIC_OUTPUT,
        resolve_electric,
        electric_index,
    )
    print("Updating combustion output...")
    combustion_fieldnames, combustion_rows, combustion_stats = update_file(
        COMBUSTION_OUTPUT,
        resolve_combustion,
        combustion_index,
        combustion_exact_index,
    )

    write_output_rows(ELECTRIC_OUTPUT, electric_fieldnames, electric_rows)
    write_output_rows(COMBUSTION_OUTPUT, combustion_fieldnames, combustion_rows)
    write_gap_report(electric_stats, combustion_stats, sorted(duplicate_keys))

    print(
        f"Updated {ELECTRIC_OUTPUT} - renamed: {electric_stats['matched']}, "
        f"dropped: {electric_stats['dropped']}, "
        f"final rows: {electric_stats['matched'] + electric_stats['resolved_without_change']}"
    )
    print(
        f"Updated {COMBUSTION_OUTPUT} - renamed: {combustion_stats['matched']}, "
        f"dropped: {combustion_stats['dropped']}, "
        f"final rows: {combustion_stats['matched'] + combustion_stats['resolved_without_change']}"
    )
    print(f"Wrote gap report: {GAP_REPORT_PATH}")


if __name__ == "__main__":
    main()
