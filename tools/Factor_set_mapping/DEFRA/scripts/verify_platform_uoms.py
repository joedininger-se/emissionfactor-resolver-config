"""
Verify DEFRA emission factor names and usage UOMs against the platform UI.

Usage:
    python verify_platform_uoms.py --input failing_efs.txt --output uom_report.csv

Input file format:
    One emission factor name per line, for example:
      Fuels - Gaseous fuels - Natural gas
      Passenger vehicles - Cars (by market segment) - Mini - Diesel

Notes:
    - This script targets the Resource Advisor Plus pre-prod EFL UI.
    - It expects the user to complete SSO manually in the launched browser.
    - The script also expects the user to select an organization if prompted.
"""

from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import sync_playwright


APP_URL = "https://resourceadvisorplus-pre.se.com/emission-factors/"
SEARCH_URL = (
    "https://resourceadvisorplus-pre.se.com/emission-factors/factors"
    "?setId=ef_efs_39a57e7ae8ed4327a0a84f1692ff4579"
    "&versionId=ef_efsv_1795df98ae44412e99a97215bd544439"
)


@dataclass
class MatchRow:
    queried_name: str
    matched_name: str
    usage_uom: str
    emissions_uom: str
    regionality: str
    year: str
    status: str


def read_names(path: Path) -> list[str]:
    return [line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def ensure_ready(page) -> None:
    page.goto(APP_URL, wait_until="domcontentloaded")
    page.wait_for_timeout(1500)
    if "login" in page.url.lower() or "identity" in page.url.lower():
        input("Complete SSO login in the browser, then press Enter here...")
    page.goto(SEARCH_URL, wait_until="domcontentloaded")
    page.wait_for_selector('input[placeholder="Search by name..."]', timeout=30000)


def search_factor(page, ef_name: str) -> list[MatchRow]:
    search = page.locator('input[placeholder="Search by name..."]')
    search.fill(ef_name)
    page.wait_for_timeout(1200)

    rows = page.locator("table tbody tr")
    count = rows.count()
    results: list[MatchRow] = []

    for idx in range(min(count, 20)):
        cols = rows.nth(idx).locator("td")
        if cols.count() < 5:
            continue
        name_text = cols.nth(0).inner_text().split("\n")[0].strip()
        usage_uom = cols.nth(1).inner_text().strip()
        emissions_uom = cols.nth(2).inner_text().strip()
        regionality = cols.nth(3).inner_text().strip()
        year = cols.nth(4).inner_text().strip()
        status = "exact" if name_text == ef_name else "partial"
        results.append(
            MatchRow(
                queried_name=ef_name,
                matched_name=name_text,
                usage_uom=usage_uom,
                emissions_uom=emissions_uom,
                regionality=regionality,
                year=year,
                status=status,
            )
        )

    return results


def write_report(path: Path, rows: Iterable[MatchRow]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "queried_name",
                "matched_name",
                "usage_uom",
                "emissions_uom",
                "regionality",
                "year",
                "status",
            ],
        )
        writer.writeheader()
        for row in rows:
            writer.writerow(row.__dict__)


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify DEFRA platform UOMs in the EFL UI.")
    parser.add_argument("--input", required=True, help="Path to newline-delimited EF names")
    parser.add_argument("--output", required=True, help="CSV path for verification output")
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)
    ef_names = read_names(input_path)

    all_rows: list[MatchRow] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        page = browser.new_page()
        try:
            ensure_ready(page)
            for ef_name in ef_names:
                try:
                    matches = search_factor(page, ef_name)
                except PlaywrightTimeoutError:
                    matches = []

                if matches:
                    all_rows.extend(matches)
                else:
                    all_rows.append(
                        MatchRow(
                            queried_name=ef_name,
                            matched_name="",
                            usage_uom="",
                            emissions_uom="",
                            regionality="",
                            year="",
                            status="not_found",
                        )
                    )
        finally:
            browser.close()

    write_report(output_path, all_rows)
    print(f"Wrote {len(all_rows)} rows to {output_path}")


if __name__ == "__main__":
    main()
