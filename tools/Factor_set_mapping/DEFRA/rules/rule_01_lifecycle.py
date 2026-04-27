"""
Rule 01: Lifecycle
Splits the legacy DEFRA lifecycle signal into the platform's two lifecycle
decision points:

  - decision_point_fuel_combustion_lifecycle (TTW/WTT)
  - decision_point_lifecycle_coverage_profile (Standard/WTT/TDLoss)

We also retain a generic TTW/WTT detector for downstream logic such as
radiative forcing, which still needs to know whether a DEFRA row is WTT.
"""

from pathlib import Path
import sys

import pandas as pd

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR.parent.parent) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR.parent.parent))

from cleanup_csv_to_template import apply_lifecycle_mutex


GHG_UNITS = {
    "KG CO2E",
    "KG CO2",
    "KG CH4",
    "KG N2O",
    "KG HFC",
    "KG SF6",
    "KG PFC",
    "TONNE CO2E",
}


def _norm(value) -> str:
    return str(value or "").strip().lower()


def _combined_text(row: pd.Series) -> str:
    col_text = str(row.get("Column Text", "") or "").strip()
    ghg_unit = str(row.get("GHG/Unit", "") or "").strip()
    return f"{col_text} {ghg_unit}".upper()


def detect_defra_lifecycle_signal(row: pd.Series) -> str:
    """Return the legacy DEFRA TTW/WTT signal, or empty string if not applicable."""
    l1 = str(row.get("Level 1", "") or "").strip()

    if l1.lower().startswith("wtt-"):
        return "WTT"

    combined = _combined_text(row)

    if "WTT" in combined:
        return "WTT"

    for unit in GHG_UNITS:
        if unit in combined:
            return "TTW"

    return ""


def is_power_activity(row: pd.Series) -> bool:
    l1 = _norm(row.get("Level 1", ""))
    return l1 in {
        "uk electricity",
        "uk electricity for evs",
        "uk electricity t&d for evs",
        "transmission and distribution",
        "heat and steam",
        "wtt- uk electricity",
        "wtt- heat and steam",
    }


def is_combustion_activity(row: pd.Series) -> bool:
    activity_fields = " ".join(
        [
            _norm(row.get("da_level_0", "")),
            _norm(row.get("Activity Type", "")),
            _norm(row.get("EST", "")),
            _norm(row.get("Context_Key", "")),
        ]
    )
    if any(
        marker in activity_fields
        for marker in (
            "stationary combustion",
            "stationarycombustion",
            "mobile combustion",
            "mobilecombustion",
            "freight and transportation",
            "freightandtransportation",
        )
    ):
        return True

    l1 = _norm(row.get("Level 1", ""))
    return (
        l1 == "fuels"
        or l1.startswith("wtt- fuels")
        or "delivery vehs & freight" in l1
        or "freighting goods" in l1
    )


def apply_fuel_combustion_lifecycle(row: pd.Series) -> str:
    """
    Lifecycle decision point for combustion activities only.
    Returns TTW/WTT for combustion activities, else empty string.
    """
    if is_power_activity(row) or not is_combustion_activity(row):
        return ""

    lifecycle = detect_defra_lifecycle_signal(row)
    return lifecycle if lifecycle in {"TTW", "WTT"} else ""


def apply_lifecycle_coverage_profile(row: pd.Series) -> str:
    """
    Lifecycle coverage profile for electricity / purchased energy activities.
    Returns Standard/WTT/TDLoss, else empty string.
    """
    if not is_power_activity(row):
        return ""

    l1 = _norm(row.get("Level 1", ""))

    if l1 in {"transmission and distribution", "uk electricity t&d for evs"}:
        return "TDLoss"

    if l1.startswith("wtt-"):
        return "WTT"

    if l1 in {"uk electricity", "uk electricity for evs", "heat and steam"}:
        return "Standard"

    return ""


def apply_platform_lifecycle_columns(row: pd.Series) -> tuple[str, str]:
    """Return the final lifecycle column pair after applying the shared mutex rule."""
    lifecycle_row = {
        "EST": str(row.get("EST", "") or "").strip(),
        "decision_point_fuel_combustion_lifecycle": apply_fuel_combustion_lifecycle(row),
        "decision_point_lifecycle_coverage_profile": apply_lifecycle_coverage_profile(row),
    }
    finalized, _ = apply_lifecycle_mutex(lifecycle_row)
    return (
        finalized["decision_point_fuel_combustion_lifecycle"],
        finalized["decision_point_lifecycle_coverage_profile"],
    )


def apply_lifecycle(row: pd.Series) -> str:
    """Backward-compatible wrapper for tests and rules that still expect the legacy lifecycle signal."""
    return detect_defra_lifecycle_signal(row)
