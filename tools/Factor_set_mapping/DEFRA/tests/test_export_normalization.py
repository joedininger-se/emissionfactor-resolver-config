"""
Tests for targeted export-time normalization helpers.
"""

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent.parent))

from add_data_asset_activity_hierarchy import enrich
from rules.ef_name_normalization import normalize_emission_factor_name
from rules.uom_conversion import normalize_usage_uom_and_factor


def make_row(**kwargs) -> pd.Series:
    defaults = {
        "Level 1": "",
        "Level 2": "",
        "Level 3": "",
        "Level 4": "",
        "Column Text": "",
        "Disposal Route": "",
        "Platform Name": "",
        "Usage UOM": "",
        "GHG Conversion Factor 2025": "",
        "Country": "",
        "Vehicle Type": "",
        "Vehicle Sub-type": "",
    }
    defaults.update(kwargs)
    return pd.Series(defaults)


class TestEfNameNormalization:
    def test_appends_waste_route_suffix(self):
        row = make_row(
            **{
                "Level 1": "Waste disposal",
                "Column Text": "Landfill",
            }
        )
        assert (
            normalize_emission_factor_name(row, "Waste disposal - Construction - Aggregates")
            == "Waste disposal - Construction - Aggregates - Landfill"
        )

    def test_appends_air_rf_suffix_from_column_text(self):
        row = make_row(
            **{
                "Level 1": "Business travel- air",
                "Column Text": "With RF",
            }
        )
        assert (
            normalize_emission_factor_name(
                row,
                "Business travel- air - Flights - Short-haul, to/from UK - Average passenger",
            )
            == "Business travel- air - Flights - Short-haul, to/from UK - Average passenger - With RF"
        )

    def test_appends_freight_flight_rf_suffix(self):
        row = make_row(
            **{
                "Level 1": "Freighting goods",
                "Level 2": "Freight flights",
                "Column Text": "With RF",
            }
        )
        assert (
            normalize_emission_factor_name(row, "Freighting goods - Freight flights - Domestic, to/from UK")
            == "Freighting goods - Freight flights - Domestic, to/from UK - With RF"
        )

    def test_upgrades_ev_prefix_and_appends_powertrain(self):
        row = make_row(
            **{
                "Level 1": "UK electricity for EVs",
                "Column Text": "Battery Electric Vehicle",
            }
        )
        assert (
            normalize_emission_factor_name(row, "UK electricity for EVs - Cars (by market segment) - Mini")
            == "SECR kWh UK electricity for EVs - Cars (by market segment) - Mini - Battery Electric Vehicle"
        )

    def test_appends_freight_loading_suffix(self):
        row = make_row(
            **{
                "Level 1": "Freighting goods",
                "Column Text": "Average laden",
            }
        )
        assert (
            normalize_emission_factor_name(row, "Freighting goods - HGV (all diesel) - Rigid (>17 tonnes)")
            == "Freighting goods - HGV (all diesel) - Rigid (>17 tonnes) - Average laden"
        )

    def test_appends_material_use_source_suffix(self):
        row = make_row(
            **{
                "Level 1": "Material use",
                "Column Text": "Primary material production",
            }
        )
        assert (
            normalize_emission_factor_name(row, "Material use - Construction - Aggregates")
            == "Material use - Construction - Aggregates - Primary material production"
        )

    def test_appends_refrigerant_emissions_suffix(self):
        row = make_row(
            **{
                "Level 1": "Refrigerant & other",
                "Column Text": "Emissions including only Kyoto products",
            }
        )
        assert (
            normalize_emission_factor_name(row, "Refrigerant & other - Kyoto protocol products - Carbon dioxide")
            == "Refrigerant & other - Kyoto protocol products - Carbon dioxide - Emissions including only Kyoto products"
        )


class TestUomConversion:
    def test_converts_tonnes_to_kg(self):
        assert normalize_usage_uom_and_factor("tonnes", "3033.38067") == ("kg", "3.03338067")

    def test_maps_natural_gas_energy_rows_to_cubic_metres(self):
        assert (
            normalize_usage_uom_and_factor(
                "kWh (Net CV)",
                "0.20270",
                fuel_name="Natural gas",
            )
            == ("m^3", "0.20270")
        )

    def test_maps_vehicle_miles_to_km(self):
        assert (
            normalize_usage_uom_and_factor(
                "miles",
                "0.17696",
                level_1="Passenger vehicles",
            )
            == ("km", "0.17696")
        )

    def test_maps_secr_vehicle_miles_to_km(self):
        assert (
            normalize_usage_uom_and_factor(
                "miles",
                "0.35254",
                level_1="SECR kWh pass & delivery vehs",
            )
            == ("km", "0.35254")
        )

    def test_maps_freight_tonne_km_to_kg_km(self):
        assert (
            normalize_usage_uom_and_factor(
                "tonne.km",
                "0.87423",
                level_1="Freighting goods",
            )
            == ("kg.km", "0.87423")
        )


class TestHomeworkingHierarchy:
    def test_maps_homeworking_to_employee_commuting(self):
        df = pd.DataFrame(
            [
                {
                    "Level 1": "Homeworking",
                    "Level 2": "Office Equipment",
                    "Level 3": "",
                    "Level 4": "",
                    "Column Text": "",
                    "Country": "Global",
                    "Usage UOM": "per FTE Working Hour",
                    "GHG Conversion Factor 2025": "0.03144",
                    "Platform Name": "Homeworking - Office Equipment",
                    "Vehicle Type": "N/A",
                    "Vehicle Sub-type": "N/A",
                }
            ]
        )

        enriched, _ = enrich(df)

        assert enriched.loc[0, "da_level_0"] == "EmployeeCommuting"
        assert enriched.loc[0, "da_level_1"] == "Homeworking"
        assert enriched.loc[0, "da_level_2"] == "OfficeEquipment"
        assert enriched.loc[0, "EST"] == "EmployeeCommuting_Homeworking_OfficeEquipment"
