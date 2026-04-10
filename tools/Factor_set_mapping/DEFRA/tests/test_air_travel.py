"""
Tests for air travel decision point rules.
Covers: Lifecycle (rule 1), Haul Length (rule 7), Cabin Class (rule 8),
        Radiative Forcing (rule 13), Vehicle Type (rule 3).
"""

import sys
from pathlib import Path
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from rules.rule_01_lifecycle import apply_lifecycle
from rules.rule_03_vehicle_type import apply_vehicle_type
from rules.rule_07_haul_length import apply_haul_length
from rules.rule_08_cabin_class import apply_cabin_class
from rules.rule_13_radiative_forcing import apply_radiative_forcing


def make_row(**kwargs) -> pd.Series:
    defaults = {
        "Level 1": "", "Level 2": "", "Level 3": "", "Level 4": "",
        "Column Text": "", "UOM (Simple)": "", "Scope": "",
    }
    defaults.update(kwargs)
    return pd.Series(defaults)


# ---------------------------------------------------------------------------
# Lifecycle
# ---------------------------------------------------------------------------

class TestLifecycle:
    def test_wtt_row(self):
        row = make_row(**{"Column Text": "WTT- kg CO2e"})
        assert apply_lifecycle(row) == "WTT"

    def test_ttw_co2e(self):
        row = make_row(**{"Column Text": "kg CO2e"})
        assert apply_lifecycle(row) == "TTW"

    def test_ttw_co2(self):
        row = make_row(**{"Column Text": "kg CO2"})
        assert apply_lifecycle(row) == "TTW"

    def test_ttw_ch4(self):
        row = make_row(**{"Column Text": "kg CH4"})
        assert apply_lifecycle(row) == "TTW"

    def test_ttw_n2o(self):
        row = make_row(**{"Column Text": "kg N2O"})
        assert apply_lifecycle(row) == "TTW"

    def test_wtt_prefix_in_level1(self):
        # WTT prefix in Level 1 does NOT affect lifecycle — it's Column Text that matters
        row = make_row(**{
            "Level 1": "WTT- business travel- air",
            "Column Text": "WTT- kg CO2e"
        })
        assert apply_lifecycle(row) == "WTT"


# ---------------------------------------------------------------------------
# Vehicle Type — Air
# ---------------------------------------------------------------------------

class TestVehicleTypeAir:
    def test_business_travel_air(self):
        row = make_row(**{"Level 1": "Business travel- air", "Level 2": "Flights"})
        assert apply_vehicle_type(row) == "Aircraft"

    def test_wtt_business_travel_air(self):
        row = make_row(**{"Level 1": "WTT- business travel- air", "Level 2": "WTT- flights"})
        assert apply_vehicle_type(row) == "Aircraft"

    def test_air_freight(self):
        row = make_row(**{"Level 1": "Freighting goods", "Level 2": "Air freight"})
        assert apply_vehicle_type(row) == "Aircraft"


# ---------------------------------------------------------------------------
# Haul Length
# ---------------------------------------------------------------------------

class TestHaulLength:
    def test_domestic(self):
        row = make_row(**{"Level 1": "Business travel- air", "Level 2": "Flights", "Level 3": "Domestic"})
        assert apply_haul_length(row) == "Domestic"

    def test_short_haul(self):
        row = make_row(**{"Level 1": "Business travel- air", "Level 2": "Flights", "Level 3": "Short-haul, to/from UK"})
        assert apply_haul_length(row) == "Short-haul"

    def test_long_haul(self):
        row = make_row(**{"Level 1": "Business travel- air", "Level 2": "Flights", "Level 3": "Long-haul, to/from UK"})
        assert apply_haul_length(row) == "Long-haul"

    def test_international(self):
        row = make_row(**{"Level 1": "Business travel- air", "Level 2": "Flights", "Level 3": "International, to/from non-UK"})
        assert apply_haul_length(row) == "International (non-UK)"

    def test_non_air_returns_na(self):
        row = make_row(**{"Level 1": "Business travel- land", "Level 2": "Cars (by size)", "Level 3": "Medium car"})
        assert apply_haul_length(row) == "N/A"

    def test_wtt_air_haul_length(self):
        row = make_row(**{"Level 1": "WTT- business travel- air", "Level 2": "WTT- flights", "Level 3": "Domestic"})
        assert apply_haul_length(row) == "Domestic"


# ---------------------------------------------------------------------------
# Cabin Class
# ---------------------------------------------------------------------------

class TestCabinClass:
    def test_domestic_average_passenger(self):
        row = make_row(**{"Level 1": "Business travel- air", "Level 2": "Flights", "Level 3": "Domestic", "Level 4": ""})
        assert apply_cabin_class(row) == "Average passenger"

    def test_economy(self):
        row = make_row(**{"Level 1": "Business travel- air", "Level 2": "Flights", "Level 3": "Short-haul, to/from UK", "Level 4": "Economy class"})
        assert apply_cabin_class(row) == "Economy"

    def test_economy_plus(self):
        row = make_row(**{"Level 1": "Business travel- air", "Level 2": "Flights", "Level 3": "Long-haul, to/from UK", "Level 4": "Economy+ class"})
        assert apply_cabin_class(row) == "Economy+"

    def test_business(self):
        row = make_row(**{"Level 1": "Business travel- air", "Level 2": "Flights", "Level 3": "Long-haul, to/from UK", "Level 4": "Business class"})
        assert apply_cabin_class(row) == "Business"

    def test_first(self):
        row = make_row(**{"Level 1": "Business travel- air", "Level 2": "Flights", "Level 3": "Long-haul, to/from UK", "Level 4": "First class"})
        assert apply_cabin_class(row) == "First"

    def test_average_passenger_level4(self):
        row = make_row(**{"Level 1": "Business travel- air", "Level 2": "Flights", "Level 3": "Short-haul, to/from UK", "Level 4": "Average passenger"})
        assert apply_cabin_class(row) == "Average passenger"

    def test_non_air_returns_na(self):
        row = make_row(**{"Level 1": "Business travel- land", "Level 2": "Cars (by size)", "Level 3": "Medium car"})
        assert apply_cabin_class(row) == "N/A"

    def test_air_freight_returns_na(self):
        row = make_row(**{"Level 1": "Freighting goods", "Level 2": "Air freight", "Level 3": "Domestic"})
        assert apply_cabin_class(row) == "N/A"


# ---------------------------------------------------------------------------
# Radiative Forcing
# ---------------------------------------------------------------------------

class TestRadiativeForcing:
    def test_with_rf_yes(self):
        row = make_row(**{
            "Level 1": "Business travel- air", "Level 2": "Flights",
            "Level 3": "Short-haul, to/from UK", "Level 4": "Economy class, with RF"
        })
        assert apply_radiative_forcing(row, "TTW") == "Yes"

    def test_without_rf_no(self):
        row = make_row(**{
            "Level 1": "Business travel- air", "Level 2": "Flights",
            "Level 3": "Short-haul, to/from UK", "Level 4": "Economy class"
        })
        assert apply_radiative_forcing(row, "TTW") == "No"

    def test_wtt_always_no(self):
        """WTT rows NEVER carry the RF uplift per DEFRA methodology."""
        row = make_row(**{
            "Level 1": "WTT- business travel- air", "Level 2": "WTT- flights",
            "Level 3": "Short-haul, to/from UK", "Level 4": "Economy class, with RF"
        })
        assert apply_radiative_forcing(row, "WTT") == "No"

    def test_non_air_returns_na(self):
        row = make_row(**{"Level 1": "Business travel- land", "Level 2": "Cars (by size)"})
        assert apply_radiative_forcing(row, "TTW") == "N/A"

    def test_canonical_ef_22_912_3160_11_1(self):
        """
        Canonical test case from the plan:
        EF 22_912_3160_11_1 — WTT domestic air, average passenger
        Expected: Lifecycle=WTT, Haul=Domestic, Cabin=Average passenger, RF=No
        """
        row = make_row(**{
            "Level 1": "WTT- business travel- air",
            "Level 2": "WTT- flights",
            "Level 3": "Domestic",
            "Level 4": "Average passenger",
            "Column Text": "WTT- kg CO2e",
            "UOM (Simple)": "passenger.km",
        })
        assert apply_lifecycle(row) == "WTT"
        assert apply_vehicle_type(row) == "Aircraft"
        assert apply_haul_length(row) == "Domestic"
        assert apply_cabin_class(row) == "Average passenger"
        assert apply_radiative_forcing(row, "WTT") == "No"
