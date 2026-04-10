"""
Tests for sea transport decision point rules.
Covers: Ferry Passenger Type (rule 9).
"""

import sys
from pathlib import Path
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from rules.rule_09_ferry_passenger_type import apply_ferry_passenger_type


def make_row(**kwargs) -> pd.Series:
    defaults = {
        "Level 1": "", "Level 2": "", "Level 3": "", "Level 4": "",
        "Column Text": "", "UOM (Simple)": "",
    }
    defaults.update(kwargs)
    return pd.Series(defaults)


class TestFerryPassengerType:
    def test_foot_passenger(self):
        row = make_row(**{
            "Level 1": "Business travel- sea",
            "Level 2": "Ferry",
            "Level 3": "Foot passenger",
        })
        assert apply_ferry_passenger_type(row) == "Foot passenger"

    def test_passenger_with_vehicle(self):
        row = make_row(**{
            "Level 1": "Business travel- sea",
            "Level 2": "Ferry",
            "Level 3": "Passenger with vehicle",
        })
        assert apply_ferry_passenger_type(row) == "Passenger with vehicle"

    def test_average_passenger(self):
        row = make_row(**{
            "Level 1": "Business travel- sea",
            "Level 2": "Ferry",
            "Level 3": "",
        })
        assert apply_ferry_passenger_type(row) == "Average passenger"

    def test_non_sea_returns_na(self):
        row = make_row(**{
            "Level 1": "Business travel- air",
            "Level 2": "Flights",
        })
        assert apply_ferry_passenger_type(row) == "N/A"

    def test_wtt_sea(self):
        row = make_row(**{
            "Level 1": "WTT- business travel- sea",
            "Level 2": "WTT- ferry",
            "Level 3": "Foot passenger",
        })
        assert apply_ferry_passenger_type(row) == "Foot passenger"
