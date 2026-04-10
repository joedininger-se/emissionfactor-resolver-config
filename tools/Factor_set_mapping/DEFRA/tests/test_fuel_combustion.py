"""
Tests for fuel combustion decision point rules.
Covers: Lifecycle (rule 1), Activity Name (rule 2), Vehicle Type (rule 3).
"""

import sys
from pathlib import Path
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from rules.rule_01_lifecycle import apply_lifecycle
from rules.rule_02_activity_name import apply_activity_name
from rules.rule_03_vehicle_type import apply_vehicle_type
from rules.rule_11_country import apply_country


def make_row(**kwargs) -> pd.Series:
    defaults = {
        "Level 1": "", "Level 2": "", "Level 3": "", "Level 4": "",
        "Column Text": "", "UOM (Simple)": "",
    }
    defaults.update(kwargs)
    return pd.Series(defaults)


class TestFuelCombustion:
    def test_natural_gas_ttw(self):
        row = make_row(**{
            "Level 1": "Fuel",
            "Level 2": "Natural Gas",
            "Column Text": "kg CO2e",
        })
        assert apply_lifecycle(row) == "TTW"
        assert apply_activity_name(row) == "Natural Gas Combustion"
        assert apply_vehicle_type(row) == "N/A"

    def test_diesel_ttw(self):
        row = make_row(**{
            "Level 1": "Fuel",
            "Level 2": "Diesel",
            "Column Text": "kg CO2e",
        })
        assert apply_lifecycle(row) == "TTW"
        assert apply_activity_name(row) == "Diesel Combustion"

    def test_fuel_wtt(self):
        row = make_row(**{
            "Level 1": "Fuel",
            "Level 2": "Natural Gas",
            "Column Text": "WTT- kg CO2e",
        })
        assert apply_lifecycle(row) == "WTT"

    def test_uk_electricity(self):
        row = make_row(**{
            "Level 1": "UK electricity",
            "Level 2": "UK",
            "Column Text": "kg CO2e",
        })
        assert apply_activity_name(row) == "UK Grid Electricity"
        assert apply_vehicle_type(row) == "N/A"
        assert apply_country(row) == "UK"

    def test_overseas_electricity(self):
        row = make_row(**{
            "Level 1": "Overseas electricity",
            "Level 2": "France",
            "Column Text": "kg CO2e",
        })
        assert apply_activity_name(row) == "Overseas Grid Electricity"
        assert apply_country(row) == "France"

    def test_refrigerant_na_country(self):
        row = make_row(**{
            "Level 1": "Refrigerants",
            "Level 2": "HFC-134a",
            "Column Text": "kg CO2e",
        })
        assert apply_country(row) == "N/A"

    def test_homeworking(self):
        row = make_row(**{
            "Level 1": "Homeworking",
            "Level 2": "Office at home",
            "Column Text": "kg CO2e",
        })
        assert apply_activity_name(row) == "Homeworking"

    def test_hotel_stay(self):
        row = make_row(**{
            "Level 1": "Hotel stay",
            "Level 2": "UK",
            "Column Text": "kg CO2e",
        })
        assert apply_activity_name(row) == "Hotel Stay"
