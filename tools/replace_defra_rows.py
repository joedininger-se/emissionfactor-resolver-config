from __future__ import annotations

import csv
from pathlib import Path


DEFRA_SET_NAME = "UK DESZN (ex-DEFRA)"
WORKSPACE_ROOT = Path(__file__).resolve().parents[1]
TARGET_FILE = WORKSPACE_ROOT / "reference_documentation" / "EmissionFactors.csv"
SOURCE_FILE = Path(r"C:\Users\jdininger\Downloads\EmissionFactorTree.csv")
FIELDNAMES = ["Set_Name", "Version_Name", "Name", "Year_Number"]


def read_csv_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def main() -> None:
    existing_rows = read_csv_rows(TARGET_FILE)
    replacement_rows = read_csv_rows(SOURCE_FILE)

    kept_rows: list[dict[str, str]] = []
    removed_count = 0

    for row in existing_rows:
        if row.get("Set_Name") == DEFRA_SET_NAME:
            removed_count += 1
            continue

        kept_rows.append(
            {
                "Set_Name": row.get("Set_Name", ""),
                "Version_Name": row.get("Version_Name", ""),
                "Name": row.get("Name", ""),
                "Year_Number": "",
            }
        )

    normalized_replacement_rows: list[dict[str, str]] = []
    for row in replacement_rows:
        normalized_replacement_rows.append(
            {
                "Set_Name": row.get("Set_Name", ""),
                "Version_Name": row.get("Version_Name", ""),
                "Name": row.get("Name", ""),
                "Year_Number": row.get("Year_Number", ""),
            }
        )

    merged_rows = kept_rows + normalized_replacement_rows

    with TARGET_FILE.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(merged_rows)

    print(f"Removed DEFRA rows: {removed_count}")
    print(f"Added DEFRA rows: {len(normalized_replacement_rows)}")
    print(f"Output rows: {len(merged_rows)}")


if __name__ == "__main__":
    main()
