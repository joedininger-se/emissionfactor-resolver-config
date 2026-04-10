import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from update_defra_2025_full import dedupe_rows, map_gap_row_to_output, upgrade_full_row_name


def test_upgrade_full_row_name_appends_hhv_suffix_when_platform_has_candidate():
    row = {
        "Emission Factor Name": "Fuels - Gaseous fuels - Butane",
        "decision_point_heating_value_type": "HHV",
    }

    platform_names = {
        "Fuels - Gaseous fuels - Butane",
        "Fuels - Gaseous fuels - Butane - HHV",
    }

    assert upgrade_full_row_name(row, platform_names) == "Fuels - Gaseous fuels - Butane - HHV"


def test_upgrade_full_row_name_leaves_base_name_when_suffix_missing():
    row = {
        "Emission Factor Name": "Bioenergy - Biofuel - Bioethanol",
        "decision_point_heating_value_type": "HHV",
    }

    platform_names = {
        "Bioenergy - Biofuel - Bioethanol",
    }

    assert upgrade_full_row_name(row, platform_names) == "Bioenergy - Biofuel - Bioethanol"


def test_map_gap_row_to_output_keeps_only_template_columns():
    gap_row = {
        "Emission Factor Name": "Passenger vehicles - Cars (by market segment) - Mini - Diesel",
        "EST": "PersonTravel_Automobile_Sedan",
        "Usage UOM": "km",
        "platform_ef_year": "2025",
        "decision_point_lifecycle": "TTW",
        "decision_point_vehicle_type": "PassengerCar",
        "decision_point_vehicle_sub_type": "Mini - Diesel",
        "decision_point_fuel_type": "Diesel",
        "decision_point_cabin_class": "",
        "decision_point_haul_length": "",
        "decision_point_radiative_forcing": "",
        "decision_point_disposal_route": "",
        "decision_point_material": "",
        "decision_point_homeworking": "",
        "Country": "Global",
        "ID": "ignore-me",
    }

    mapped = map_gap_row_to_output(gap_row)

    assert mapped == {
        "Emission Factor Name": "Passenger vehicles - Cars (by market segment) - Mini - Diesel",
        "EST": "PersonTravel_Automobile_Sedan",
        "Usage UOM": "km",
        "platform_ef_year": "2025",
        "decision_point_fuel_combustion_lifecycle": "TTW",
        "decision_point_lifecycle_coverage_profile": "",
        "decision_point_fuel_type": "Diesel",
        "decision_point_heating_value_type": "",
        "decision_point_vehicle_sub_type": "Mini - Diesel",
        "decision_point_vehicle_type": "PassengerCar",
        "decision_point_cabin_class": "",
        "decision_point_haul_length": "",
        "decision_point_radiative_forcing": "",
        "decision_point_disposal_route": "",
        "decision_point_material": "",
        "decision_point_homeworking": "",
        "data_asset_Business Entity_Location_Country": "",
    }


def test_dedupe_rows_uses_emission_factor_name_est_and_uom():
    rows = [
        {
            "Emission Factor Name": "Fuels - Gaseous fuels - Butane",
            "EST": "StationaryCombustion_Butane",
            "Usage UOM": "t",
        },
        {
            "Emission Factor Name": "Fuels - Gaseous fuels - Butane",
            "EST": "StationaryCombustion_Butane",
            "Usage UOM": "t",
            "decision_point_fuel_combustion_lifecycle": "TTW",
        },
        {
            "Emission Factor Name": "Fuels - Gaseous fuels - Butane",
            "EST": "StationaryCombustion_Butane",
            "Usage UOM": "L",
        },
    ]

    deduped = dedupe_rows(rows)

    assert deduped == [
        {
            "Emission Factor Name": "Fuels - Gaseous fuels - Butane",
            "EST": "StationaryCombustion_Butane",
            "Usage UOM": "t",
        },
        {
            "Emission Factor Name": "Fuels - Gaseous fuels - Butane",
            "EST": "StationaryCombustion_Butane",
            "Usage UOM": "L",
        },
    ]
