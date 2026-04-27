import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from update_defra_2025_full import (
    BUSINESS_TRAVEL_EST,
    EMPLOYEE_COMMUTING_EST,
    dedupe_rows,
    duplicate_wtt_pass_veh_rows,
    finalize_output_row,
    map_gap_row_to_output,
    upgrade_full_row_name,
)


def make_output_row(**overrides):
    row = {
        "Emission Factor Name": "",
        "EST": "",
        "Usage UOM": "km",
        "platform_ef_year": "2025",
        "scope": "",
        "scope_3_category": "",
        "decision_point_fuel_combustion_lifecycle": "",
        "decision_point_lifecycle_coverage_profile": "",
        "decision_point_fuel_type": "",
        "decision_point_heating_value_type": "",
        "decision_point_vehicle_sub_type": "",
        "decision_point_vehicle_type": "",
        "decision_point_cabin_class": "",
        "decision_point_haul_length": "",
        "decision_point_radiative_forcing": "",
        "decision_point_disposal_route": "",
        "decision_point_material": "",
        "decision_point_homeworking": "",
        "data_asset_Business Entity_Location_Country": "",
    }
    row.update(overrides)
    return row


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
        "EST": "BusinessTravel_Automobile",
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
        "EST": "BusinessTravel_Automobile",
        "Usage UOM": "km",
        "platform_ef_year": "2025",
        "scope": "3",
        "scope_3_category": "6",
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


def test_finalize_output_row_keeps_mobile_combustion_wtt_at_scope_3_3():
    mobile_row = make_output_row(
        EST="MobileCombustion_Diesel",
        decision_point_fuel_combustion_lifecycle="WTT",
    )
    electricity_row = make_output_row(
        EST="OffSitePurchasedPower_USAverageGrid",
        decision_point_lifecycle_coverage_profile="WTT",
    )

    finalized_mobile_row = finalize_output_row(mobile_row)
    finalized_electricity_row = finalize_output_row(electricity_row)

    assert finalized_mobile_row["scope"] == "3"
    assert finalized_mobile_row["scope_3_category"] == "3"
    assert finalized_electricity_row["scope"] == "3"
    assert finalized_electricity_row["scope_3_category"] == "3"


def test_duplicate_wtt_pass_veh_rows_adds_business_and_commuting_twins():
    source_row = make_output_row(
        **{
            "Emission Factor Name": "WTT- pass vehs & travel- land - WTT- cars (by market segment) - Mini - Diesel",
            "EST": "MobileCombustion_Diesel",
            "Usage UOM": "km",
            "scope": "3",
            "scope_3_category": "3",
            "decision_point_fuel_combustion_lifecycle": "WTT",
            "decision_point_fuel_type": "Diesel",
            "decision_point_vehicle_sub_type": "Mini - Diesel",
            "decision_point_vehicle_type": "PassengerCar",
        }
    )

    duplicated_rows = duplicate_wtt_pass_veh_rows([source_row])

    assert len(duplicated_rows) == 3

    by_est = {row["EST"]: row for row in duplicated_rows}
    assert set(by_est) == {
        "MobileCombustion_Diesel",
        BUSINESS_TRAVEL_EST,
        EMPLOYEE_COMMUTING_EST,
    }

    assert by_est["MobileCombustion_Diesel"]["scope"] == "3"
    assert by_est["MobileCombustion_Diesel"]["scope_3_category"] == "3"
    assert by_est[BUSINESS_TRAVEL_EST]["scope"] == "3"
    assert by_est[BUSINESS_TRAVEL_EST]["scope_3_category"] == "6"
    assert by_est[EMPLOYEE_COMMUTING_EST]["scope"] == "3"
    assert by_est[EMPLOYEE_COMMUTING_EST]["scope_3_category"] == "7"

    for row in duplicated_rows:
        assert row["Emission Factor Name"] == source_row["Emission Factor Name"]
        assert row["Usage UOM"] == "km"
        assert row["decision_point_fuel_combustion_lifecycle"] == "WTT"
        assert row["decision_point_fuel_type"] == "Diesel"
        assert row["decision_point_vehicle_sub_type"] == "Mini - Diesel"
        assert row["decision_point_vehicle_type"] == "PassengerCar"


def test_duplicate_wtt_pass_veh_rows_skips_non_pass_veh_rows():
    rows = [
        make_output_row(
            **{
                "Emission Factor Name": "WTT- fuels - Diesel",
                "EST": "MobileCombustion_Diesel",
                "decision_point_fuel_combustion_lifecycle": "WTT",
            }
        ),
        make_output_row(
            **{
                "Emission Factor Name": "Passenger vehicles - Cars (by market segment) - Mini - Diesel",
                "EST": "MobileCombustion_Diesel",
                "decision_point_fuel_combustion_lifecycle": "TTW",
            }
        ),
    ]

    assert duplicate_wtt_pass_veh_rows(rows) == rows


def test_duplicate_wtt_pass_veh_rows_skips_non_mobile_combustion_est():
    existing_business_travel_row = make_output_row(
        **{
            "Emission Factor Name": "WTT- pass vehs & travel- land - WTT- cars (by market segment) - Mini - Diesel",
            "EST": BUSINESS_TRAVEL_EST,
            "scope": "3",
            "scope_3_category": "6",
            "decision_point_fuel_combustion_lifecycle": "WTT",
            "decision_point_fuel_type": "Diesel",
            "decision_point_vehicle_sub_type": "Mini - Diesel",
            "decision_point_vehicle_type": "PassengerCar",
        }
    )

    assert duplicate_wtt_pass_veh_rows([existing_business_travel_row]) == [
        existing_business_travel_row
    ]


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
