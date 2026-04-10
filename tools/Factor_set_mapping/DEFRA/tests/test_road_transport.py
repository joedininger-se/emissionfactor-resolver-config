"""
Tests for road transport decision point rules.
Covers: Vehicle Type (rule 3), Car/Rail/Bus sub-type (rule 10).
"""

import sys
from pathlib import Path
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from rules.rule_03_vehicle_type import apply_vehicle_type, apply_vehicle_type_api
from rules.rule_10_car_rail_bus_type import apply_sub_type


def make_row(**kwargs) -> pd.Series:
    defaults = {
        "Level 1": "", "Level 2": "", "Level 3": "", "Level 4": "",
        "Column Text": "", "UOM (Simple)": "",
    }
    defaults.update(kwargs)
    return pd.Series(defaults)


class TestVehicleTypeRoad:
    def test_car(self):
        row = make_row(**{"Level 1": "Business travel- land", "Level 2": "Cars (by size)"})
        assert apply_vehicle_type(row) == "Car"

    def test_van(self):
        row = make_row(**{"Level 1": "Business travel- land", "Level 2": "Vans"})
        assert apply_vehicle_type(row) == "Van / LGV"

    def test_hgv(self):
        row = make_row(**{"Level 1": "Freighting goods", "Level 2": "HGV"})
        assert apply_vehicle_type(row) == "HGV"

    def test_bus(self):
        row = make_row(**{"Level 1": "Business travel- land", "Level 2": "Bus"})
        assert apply_vehicle_type(row) == "Bus"

    def test_motorcycle(self):
        row = make_row(**{"Level 1": "Business travel- land", "Level 2": "Motorbike"})
        assert apply_vehicle_type(row) == "Motorcycle"

    def test_taxi(self):
        row = make_row(**{"Level 1": "Business travel- land", "Level 2": "Taxi"})
        assert apply_vehicle_type(row) == "Taxi"

    def test_rail(self):
        row = make_row(**{"Level 1": "Business travel- land", "Level 2": "Rail"})
        assert apply_vehicle_type(row) == "Rail"

    def test_fuel_na(self):
        row = make_row(**{"Level 1": "Fuel", "Level 2": "Natural Gas"})
        assert apply_vehicle_type(row) == "N/A"

    def test_car_api_normalization(self):
        row = make_row(**{"Level 1": "Business travel- land", "Level 2": "Cars (by size)"})
        assert apply_vehicle_type_api(row) == "PassengerCar"

    def test_hgv_api_normalization(self):
        row = make_row(**{"Level 1": "Freighting goods", "Level 2": "HGV"})
        assert apply_vehicle_type_api(row) == "HeavyDutyTruck"


class TestCarSubType:
    def test_small_car(self):
        row = make_row(**{"Level 1": "Business travel- land", "Level 2": "Cars (by size)", "Level 3": "Small car"})
        assert apply_sub_type(row, "Car") == "Small"

    def test_medium_car(self):
        row = make_row(**{"Level 1": "Business travel- land", "Level 2": "Cars (by size)", "Level 3": "Medium car"})
        assert apply_sub_type(row, "Car") == "Medium"

    def test_large_car(self):
        row = make_row(**{"Level 1": "Business travel- land", "Level 2": "Cars (by size)", "Level 3": "Large car"})
        assert apply_sub_type(row, "Car") == "Large"

    def test_luxury_car(self):
        row = make_row(**{"Level 1": "Business travel- land", "Level 2": "Cars (by market segment)", "Level 3": "Luxury"})
        assert apply_sub_type(row, "Car") == "Luxury"

    def test_executive_car(self):
        row = make_row(**{"Level 1": "Business travel- land", "Level 2": "Cars (by market segment)", "Level 3": "Executive"})
        assert apply_sub_type(row, "Car") == "Executive"

    def test_average_car(self):
        row = make_row(**{"Level 1": "Business travel- land", "Level 2": "Cars (by size)", "Level 3": "Average car"})
        assert apply_sub_type(row, "Car") == "Average"

    def test_supermini(self):
        row = make_row(**{"Level 1": "Business travel- land", "Level 2": "Cars (by market segment)", "Level 3": "Supermini"})
        assert apply_sub_type(row, "Car") == "Supermini"

    def test_4x4(self):
        row = make_row(**{"Level 1": "Business travel- land", "Level 2": "Cars (by market segment)", "Level 3": "Dual purpose 4x4"})
        assert apply_sub_type(row, "Car") == "Dual purpose 4x4"


class TestRailSubType:
    def test_national_rail(self):
        row = make_row(**{"Level 2": "National Rail", "Level 3": ""})
        assert apply_sub_type(row, "Rail") == "National Rail"

    def test_light_rail(self):
        row = make_row(**{"Level 2": "Light rail and tram", "Level 3": ""})
        assert apply_sub_type(row, "Rail") == "Light Rail"

    def test_underground(self):
        row = make_row(**{"Level 2": "London Underground", "Level 3": ""})
        assert apply_sub_type(row, "Rail") == "London Underground"

    def test_international_rail(self):
        row = make_row(**{"Level 2": "International rail", "Level 3": ""})
        assert apply_sub_type(row, "Rail") == "International Rail"


class TestBusSubType:
    def test_local_bus(self):
        row = make_row(**{"Level 2": "Local bus", "Level 3": ""})
        assert apply_sub_type(row, "Bus") == "Local bus"

    def test_coach(self):
        row = make_row(**{"Level 2": "Coach", "Level 3": ""})
        assert apply_sub_type(row, "Bus") == "Coach"


class TestHGVSubType:
    def test_hgv_weight_band(self):
        row = make_row(**{"Level 2": "HGV", "Level 3": "Rigid (>3.5 - 7.5 tonnes)"})
        assert apply_sub_type(row, "HGV") == "Rigid (>3.5 - 7.5 tonnes)"

    def test_all_hgvs(self):
        row = make_row(**{"Level 2": "HGV", "Level 3": "All HGVs"})
        assert apply_sub_type(row, "HGV") == "All HGVs"


class TestVanSubType:
    def test_small_van(self):
        row = make_row(**{"Level 2": "Vans", "Level 3": "Small van"})
        assert apply_sub_type(row, "Van / LGV") == "Small van"

    def test_average_van(self):
        row = make_row(**{"Level 2": "Vans", "Level 3": "Average van"})
        assert apply_sub_type(row, "Van / LGV") == "Average van"
