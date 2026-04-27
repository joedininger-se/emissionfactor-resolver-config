from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlencode, urlparse
from urllib.request import Request, urlopen

from playwright.sync_api import Page, Response, TimeoutError as PlaywrightTimeoutError, sync_playwright


SCRIPT_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = SCRIPT_DIR / "output"
VALIDATION_DIR = OUTPUT_DIR / "Validation"
RULES_DIR = SCRIPT_DIR / "rules"
PROFILE_DIR = SCRIPT_DIR / ".pw_profile"
NETWORK_SUMMARY = VALIDATION_DIR / "platform_name_network_summary.json"
CACHE_PATH = RULES_DIR / "platform_ef_name_cache.csv"
API_VERSION = "2025-07-17"
DEFAULT_PAGE_SIZE = 500

DEFAULT_START_URL = (
    "https://resourceadvisorplus-pre.se.com/emission-factors/factors"
    "?setId=ef_efs_415f5ff83e2844baba693ac8f643c126"
    "&versionId=ef_efsv_4af357ccc5214e12b4149cce2110a2bc"
)

CACHE_COLUMNS = [
    "set_id",
    "version_id",
    "factor_type",
    "platform_name",
    "old_name_if_shown",
    "est",
    "platform_ef_year",
    "country",
    "decision_point_Lifecycle Coverage Profile",
    "decision_point_Fuel Combustion Lifecycle",
    "source",
    "raw_row_json",
]

FIELD_ALIASES = {
    "platform_name": {
        "name",
        "emissionfactorname",
        "emission factor name",
        "factorname",
        "factor name",
    },
    "old_name_if_shown": {
        "oldname",
        "old name",
        "previousname",
        "previous name",
        "legacyname",
        "legacy name",
    },
    "est": {
        "est",
        "taxonomy",
        "activity",
        "activityname",
        "normalizedactivityname",
        "normalized activity name",
    },
    "platform_ef_year": {
        "year",
        "platform_ef_year",
        "platform ef year",
        "emissionfactoryear",
        "emission factor year",
    },
    "country": {
        "country",
        "country/geography",
        "country / geography",
        "geography",
        "location",
        "business entity location country",
    },
    "decision_point_Lifecycle Coverage Profile": {
        "lifecyclecoverageprofile",
        "lifecycle coverage profile",
        "coverageprofile",
        "coverage profile",
        "profile",
    },
    "decision_point_Fuel Combustion Lifecycle": {
        "fuelcombustionlifecycle",
        "fuel combustion lifecycle",
        "combustionlifecycle",
        "combustion lifecycle",
        "lifecycle",
    },
}


@dataclass
class NetworkSummary:
    url: str
    status: int
    content_type: str
    row_candidates: int
    sample_keys: list[str]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Interactively scrape platform EF names for IEA. "
            "Launches a headed browser, lets you log in, then captures rows from "
            "the grid and any JSON/XHR responses it can understand."
        )
    )
    parser.add_argument(
        "--url",
        action="append",
        dest="urls",
        help="Platform URL(s) to scrape. If omitted, starts from the default ElectricPower URL.",
    )
    parser.add_argument(
        "--page-limit",
        type=int,
        default=0,
        help="Optional safety limit for paginated scraping. 0 means no explicit limit.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Re-scrape URLs even if their set/version pair already exists in the cache.",
    )
    parser.add_argument(
        "--auth-token",
        help="Bearer token for the emission factors API.",
    )
    parser.add_argument(
        "--org-id",
        help="Organization id for the emission factors API headers.",
    )
    parser.add_argument(
        "--page-size",
        type=int,
        default=DEFAULT_PAGE_SIZE,
        help="API page size when scraping through the emission factors BFF endpoint.",
    )
    return parser.parse_args()


def parse_set_and_version(url: str) -> tuple[str, str]:
    query = parse_qs(urlparse(url).query)
    set_id = (query.get("setId") or query.get("setIds") or [""])[0]
    version_id = (query.get("versionId") or query.get("versionIds") or [""])[0]
    if not set_id or not version_id:
        raise ValueError(f"URL is missing setId/versionId: {url}")
    return set_id, version_id


def normalize_key(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", (value or "").strip().lower())


def stringify(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return str(value)
    return str(value).strip()


def ensure_cache_exists() -> None:
    RULES_DIR.mkdir(parents=True, exist_ok=True)
    if CACHE_PATH.exists():
        return
    with open(CACHE_PATH, "w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=CACHE_COLUMNS)
        writer.writeheader()


def load_cached_pairs() -> set[tuple[str, str]]:
    ensure_cache_exists()
    pairs: set[tuple[str, str]] = set()
    with open(CACHE_PATH, newline="", encoding="utf-8-sig") as handle:
        for row in csv.DictReader(handle):
            pairs.add(((row.get("set_id") or "").strip(), (row.get("version_id") or "").strip()))
    return pairs


def append_cache_rows(rows: list[dict[str, str]]) -> None:
    if not rows:
        return
    ensure_cache_exists()
    with open(CACHE_PATH, "a", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=CACHE_COLUMNS, extrasaction="ignore")
        writer.writerows(rows)


def prompt(message: str, default: str = "") -> str:
    suffix = f" [{default}]" if default else ""
    response = input(f"{message}{suffix}: ").strip()
    return response or default


def infer_factor_type(url: str, title: str, headers: list[str]) -> str:
    combined = " ".join([url, title, *headers]).lower()
    if "electric" in combined and "combust" in combined:
        return "both"
    if "electric" in combined or "power" in combined:
        return "electric"
    if "combust" in combined or "stationary" in combined:
        return "combustion"
    return ""


def infer_factor_type_from_name(name: str) -> str:
    lowered = (name or "").strip().lower()
    if lowered.startswith("direct combustion - "):
        return "combustion"
    if lowered.startswith("electric power - "):
        return "electric"
    return ""


def infer_old_name_from_platform_name(name: str) -> str:
    text = (name or "").strip()
    combustion_match = re.match(r"^Direct combustion - (.+) - .+ - (\d{4})$", text)
    if combustion_match:
        return combustion_match.group(1).strip()

    electric_match = re.match(r"^Electric power - (.+) - (\d{4})$", text)
    if electric_match:
        return f"Electric Power - {electric_match.group(1).strip()} - {electric_match.group(2).strip()}"

    return ""


def extract_visible_table(page: Page) -> dict[str, Any]:
    script = """
() => {
  const cleanText = (value) => (value || '').replace(/\\s+/g, ' ').trim();
  const tables = Array.from(document.querySelectorAll('table'));
  for (const table of tables) {
    const headerCells = Array.from(table.querySelectorAll('thead th'));
    const bodyRows = Array.from(table.querySelectorAll('tbody tr'));
    if (!bodyRows.length) continue;
    const headers = headerCells.map((cell, idx) => cleanText(cell.innerText) || `Column ${idx + 1}`);
    const rows = bodyRows.map((row) => {
      const cells = Array.from(row.querySelectorAll('td, th'));
      const record = {};
      cells.forEach((cell, idx) => {
        const key = headers[idx] || `Column ${idx + 1}`;
        record[key] = cleanText(cell.innerText);
      });
      return record;
    }).filter((row) => Object.values(row).some(Boolean));
    if (rows.length) {
      return {kind: 'table', headers, rows};
    }
  }

  const grid = document.querySelector('[role="grid"], [role="table"]');
  if (grid) {
    const headerCells = Array.from(grid.querySelectorAll('[role="columnheader"]'));
    const headers = headerCells.map((cell, idx) => cleanText(cell.innerText) || `Column ${idx + 1}`);
    const rows = Array.from(grid.querySelectorAll('[role="row"]')).map((row) => {
      const cells = Array.from(row.querySelectorAll('[role="gridcell"], [role="cell"]'));
      const record = {};
      cells.forEach((cell, idx) => {
        const key = headers[idx] || `Column ${idx + 1}`;
        record[key] = cleanText(cell.innerText);
      });
      return record;
    }).filter((row) => Object.values(row).some(Boolean));
    if (rows.length) {
      return {kind: 'grid', headers, rows};
    }
  }

  return {kind: '', headers: [], rows: []};
}
"""
    result = page.evaluate(script)
    return {
        "kind": result.get("kind", ""),
        "headers": [stringify(value) for value in result.get("headers", [])],
        "rows": [
            {stringify(key): stringify(value) for key, value in row.items()}
            for row in result.get("rows", [])
        ],
    }


def flatten_dict(record: dict[str, Any], prefix: str = "") -> dict[str, str]:
    flat: dict[str, str] = {}
    for key, value in record.items():
        joined_key = f"{prefix}.{key}" if prefix else str(key)
        if isinstance(value, dict):
            flat.update(flatten_dict(value, joined_key))
        else:
            flat[joined_key] = stringify(value)
    return flat


def iter_row_like_dicts(payload: Any) -> list[dict[str, Any]]:
    candidates: list[dict[str, Any]] = []

    def visit(node: Any) -> None:
        if isinstance(node, list):
            if node and all(isinstance(item, dict) for item in node):
                for item in node:
                    normalized_keys = {normalize_key(str(key)) for key in item}
                    if normalized_keys & {
                        "name",
                        "factorname",
                        "emissionfactorname",
                        "country",
                        "countrygeography",
                        "year",
                        "est",
                    }:
                        candidates.append(item)
            for item in node:
                visit(item)
        elif isinstance(node, dict):
            for item in node.values():
                visit(item)

    visit(payload)
    return candidates


def normalize_row(
    raw_row: dict[str, Any],
    *,
    set_id: str,
    version_id: str,
    factor_type: str,
    source: str,
) -> dict[str, str] | None:
    flat = flatten_dict(raw_row)
    normalized_lookup = {normalize_key(key): value for key, value in flat.items()}

    def pick(field_name: str) -> str:
        for alias in FIELD_ALIASES[field_name]:
            value = normalized_lookup.get(normalize_key(alias), "")
            if value:
                return value
        return ""

    platform_name = pick("platform_name")
    if not platform_name:
        return None

    return {
        "set_id": set_id,
        "version_id": version_id,
        "factor_type": factor_type,
        "platform_name": platform_name,
        "old_name_if_shown": pick("old_name_if_shown"),
        "est": pick("est"),
        "platform_ef_year": pick("platform_ef_year"),
        "country": pick("country"),
        "decision_point_Lifecycle Coverage Profile": pick("decision_point_Lifecycle Coverage Profile"),
        "decision_point_Fuel Combustion Lifecycle": pick("decision_point_Fuel Combustion Lifecycle"),
        "source": source,
        "raw_row_json": json.dumps(raw_row, ensure_ascii=True, sort_keys=True),
    }


def dedupe_cache_rows(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    seen: set[tuple[str, ...]] = set()
    deduped: list[dict[str, str]] = []
    for row in rows:
        key = tuple(row.get(column, "") for column in CACHE_COLUMNS)
        if key in seen:
            continue
        seen.add(key)
        deduped.append(row)
    return deduped


def api_endpoint(version_id: str, page: int, page_size: int) -> str:
    query = urlencode(
        {
            "versionIds": version_id,
            "versionStatus": "Published",
            "sortOrder": "asc",
            "page": page,
            "pageSize": page_size,
            "api-version": API_VERSION,
        }
    )
    return f"https://resourceadvisorplus-pre.se.com/bff/emission-factors/EmissionFactors?{query}"


def fetch_api_page(*, token: str, org_id: str, version_id: str, page: int, page_size: int) -> dict[str, Any]:
    request = Request(
        api_endpoint(version_id, page, page_size),
        headers={
            "authorization": f"Bearer {token}",
            "x-orgid": org_id,
            "v-vertex-org": org_id,
            "accept": "application/json, text/plain, */*",
            "user-agent": "Mozilla/5.0",
        },
    )
    try:
        with urlopen(request) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Emission factors API request failed for page {page}: {exc.code} {body}") from exc


def normalize_api_row(raw_row: dict[str, Any], *, set_id: str, version_id: str) -> dict[str, str] | None:
    platform_name = stringify(raw_row.get("name"))
    if not platform_name:
        return None

    lifecycle_name = stringify((raw_row.get("lifecycleStage") or {}).get("lifecycleName"))
    factor_type = infer_factor_type_from_name(platform_name)
    if factor_type == "combustion":
        fuel_lifecycle = "TTW"
        lifecycle_profile = ""
    else:
        fuel_lifecycle = ""
        lifecycle_profile = lifecycle_name

    return {
        "set_id": set_id,
        "version_id": version_id,
        "factor_type": factor_type,
        "platform_name": platform_name,
        "old_name_if_shown": infer_old_name_from_platform_name(platform_name),
        "est": "",
        "platform_ef_year": stringify(raw_row.get("year")),
        "country": stringify(raw_row.get("regionalityEntity")),
        "decision_point_Lifecycle Coverage Profile": lifecycle_profile,
        "decision_point_Fuel Combustion Lifecycle": fuel_lifecycle,
        "source": "api",
        "raw_row_json": json.dumps(raw_row, ensure_ascii=True, sort_keys=True),
    }


def scrape_api_rows(
    *,
    token: str,
    org_id: str,
    set_id: str,
    version_id: str,
    page_size: int,
) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    page = 1
    total_pages = 1

    while page <= total_pages:
        payload = fetch_api_page(
            token=token,
            org_id=org_id,
            version_id=version_id,
            page=page,
            page_size=page_size,
        )
        data = payload.get("data") or []
        pagination = payload.get("pagination") or {}
        total_pages = int(pagination.get("totalPages") or 1)
        print(f"Fetched API page {page}/{total_pages} ({len(data)} rows)")

        normalized_rows = [
            normalize_api_row(raw_row, set_id=set_id, version_id=version_id)
            for raw_row in data
        ]
        rows.extend([row for row in normalized_rows if row])
        page += 1

    return rows


def find_next_button(page: Page):
    candidates = [
        page.get_by_role("button", name=re.compile(r"next", re.IGNORECASE)),
        page.locator("button[aria-label*='Next' i]"),
        page.locator("[role='button'][aria-label*='Next' i]"),
        page.locator("button:has-text('Next')"),
        page.locator("[role='button']:has-text('Next')"),
        page.locator("li[title='Next Page'] button"),
    ]
    for locator in candidates:
        try:
            if locator.count() == 0:
                continue
            button = locator.first
            if button.is_visible() and button.is_enabled():
                return button
        except Exception:
            continue
    return None


def wait_for_grid_to_settle(page: Page) -> None:
    try:
        page.wait_for_load_state("networkidle", timeout=3_000)
    except PlaywrightTimeoutError:
        pass
    page.wait_for_timeout(1_000)


def scrape_grid_rows(page: Page, *, set_id: str, version_id: str, factor_type: str, page_limit: int) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    page_index = 0
    seen_page_signatures: set[tuple[str, ...]] = set()

    while True:
        page_index += 1
        snapshot = extract_visible_table(page)
        visible_rows = snapshot["rows"]
        headers = snapshot["headers"]

        print(f"\nVisible table kind: {snapshot['kind'] or 'none'}")
        print(f"Visible headers: {headers}")
        print(f"Visible row count on current page: {len(visible_rows)}")

        signature = tuple(json.dumps(row, sort_keys=True) for row in visible_rows[:5])
        if signature in seen_page_signatures:
            print("Detected repeated page signature; stopping pagination to avoid looping.")
            break
        seen_page_signatures.add(signature)

        normalized = [
            normalize_row(
                row,
                set_id=set_id,
                version_id=version_id,
                factor_type=factor_type,
                source="dom",
            )
            for row in visible_rows
        ]
        rows.extend([row for row in normalized if row])

        if page_limit and page_index >= page_limit:
            print(f"Reached page limit ({page_limit}); stopping early.")
            break

        next_button = find_next_button(page)
        if next_button is None:
            print("No enabled Next button found; pagination complete.")
            break

        print("Advancing to the next page...")
        try:
            next_button.click()
        except Exception as exc:
            print(f"Failed to click next page button: {exc}")
            break
        wait_for_grid_to_settle(page)

    return rows


def save_network_summaries(summaries: list[NetworkSummary]) -> None:
    VALIDATION_DIR.mkdir(parents=True, exist_ok=True)
    payload = [
        {
            "url": summary.url,
            "status": summary.status,
            "content_type": summary.content_type,
            "row_candidates": summary.row_candidates,
            "sample_keys": summary.sample_keys,
        }
        for summary in summaries
    ]
    NETWORK_SUMMARY.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def main() -> None:
    args = parse_args()
    urls = args.urls or [DEFAULT_START_URL]
    cached_pairs = load_cached_pairs()

    all_rows: list[dict[str, str]] = []
    network_summaries: list[NetworkSummary] = []

    if args.auth_token and args.org_id:
        for url in urls:
            set_id, version_id = parse_set_and_version(url)
            if not args.force and (set_id, version_id) in cached_pairs:
                print(f"Skipping {set_id}/{version_id}; already present in cache.")
                continue
            rows = scrape_api_rows(
                token=args.auth_token,
                org_id=args.org_id,
                set_id=set_id,
                version_id=version_id,
                page_size=args.page_size,
            )
            all_rows.extend(rows)
            scraped_pairs = {(set_id, version_id)}
            deduped_rows = dedupe_cache_rows(all_rows)
            cache_rows = [row for row in deduped_rows if (row["set_id"], row["version_id"]) in scraped_pairs]
            append_cache_rows(cache_rows)
            print(f"Cached rows written: {len(cache_rows)}")
        print(f"Cache path: {CACHE_PATH}")
        return

    scraped_pairs: set[tuple[str, str]] = set()

    with sync_playwright() as playwright:
        context = playwright.chromium.launch_persistent_context(
            user_data_dir=str(PROFILE_DIR),
            headless=False,
        )
        page = context.new_page()

        def on_response(response: Response) -> None:
            content_type = response.headers.get("content-type", "")
            if "json" not in content_type.lower():
                return
            try:
                payload = response.json()
            except Exception:
                return
            candidates = iter_row_like_dicts(payload)
            sample_keys = sorted({key for row in candidates[:10] for key in row.keys()})[:20]
            network_summaries.append(
                NetworkSummary(
                    url=response.url,
                    status=response.status,
                    content_type=content_type,
                    row_candidates=len(candidates),
                    sample_keys=sample_keys,
                )
            )
            if not candidates:
                return

            current_set = page.url
            try:
                set_id, version_id = parse_set_and_version(current_set)
            except ValueError:
                return
            title = ""
            try:
                title = page.title()
            except Exception:
                pass
            factor_type = infer_factor_type(current_set, title, sample_keys)
            normalized_rows = [
                normalize_row(
                    row,
                    set_id=set_id,
                    version_id=version_id,
                    factor_type=factor_type,
                    source="network",
                )
                for row in candidates
            ]
            all_rows.extend([row for row in normalized_rows if row])

        page.on("response", on_response)

        url_queue = list(urls)
        while url_queue:
            url = url_queue.pop(0)
            set_id, version_id = parse_set_and_version(url)

            if not args.force and (set_id, version_id) in cached_pairs:
                print(f"Skipping {set_id}/{version_id}; already present in cache.")
                continue

            print(f"\nOpening: {url}")
            page.goto(url, wait_until="domcontentloaded")
            print("Browser opened. Log in if needed, navigate to the correct table, then return here.")
            prompt("Press Enter after the grid is visible")
            wait_for_grid_to_settle(page)

            title = page.title()
            snapshot = extract_visible_table(page)
            factor_type_default = infer_factor_type(page.url, title, snapshot["headers"])
            factor_type = prompt(
                "What factor type is visible for this URL? Use electric, combustion, or both",
                factor_type_default,
            ).lower()
            if factor_type not in {"electric", "combustion", "both"}:
                factor_type = factor_type_default or ""

            print(f"Page title: {title}")
            print(f"Detected headers before scraping: {snapshot['headers']}")
            print(
                "If you want extra network activity captured, paginate/filter once in the browser now. "
                "Then return here."
            )
            prompt("Press Enter to start scraping this view")

            rows = scrape_grid_rows(
                page,
                set_id=set_id,
                version_id=version_id,
                factor_type=factor_type,
                page_limit=args.page_limit,
            )
            all_rows.extend(rows)
            scraped_pairs.add((set_id, version_id))

            if factor_type != "both":
                another_url = prompt("Paste another Set/Version URL to scrape, or leave blank to continue", "")
                if another_url:
                    url_queue.append(another_url)

        context.close()

    deduped_rows = dedupe_cache_rows(all_rows)
    cache_rows = [row for row in deduped_rows if (row["set_id"], row["version_id"]) in scraped_pairs]
    append_cache_rows(cache_rows)
    save_network_summaries(network_summaries)

    print(f"\nCached rows written: {len(cache_rows)}")
    print(f"Network summary written: {NETWORK_SUMMARY}")
    print(f"Cache path: {CACHE_PATH}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit("\nInterrupted by user.")
