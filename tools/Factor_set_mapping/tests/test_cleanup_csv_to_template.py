import shutil
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import cleanup_csv_to_template as cleanup


def test_derive_scope_known_and_unknown_roots():
    assert cleanup.derive_scope("StationaryCombustion") == ("1", "")
    assert cleanup.derive_scope("BusinessTravel") == ("3", "6")
    assert cleanup.derive_scope("EmployeeCommuting") == ("3", "7")
    assert cleanup.derive_scope("MissingRoot") == ("", "")


def test_derive_scope_with_lifecycle_iea_overrides():
    assert cleanup.derive_scope_with_lifecycle("StationaryCombustion", "WTT", "") == ("3", "3")
    assert cleanup.derive_scope_with_lifecycle("StationaryCombustion", "TTW", "") == ("1", "")
    assert cleanup.derive_scope_with_lifecycle("OffSitePurchasedPower", "", "Standard") == ("2", "")
    assert cleanup.derive_scope_with_lifecycle("OffSitePurchasedPower", "", "WTT") == ("3", "3")
    assert cleanup.derive_scope_with_lifecycle("OffSitePurchasedPower", "", "TDLoss") == ("3", "3")
    assert cleanup.derive_scope_with_lifecycle("FreightAndTransportation", "", "") == ("3", "4")
    assert cleanup.derive_scope_with_lifecycle("BusinessTravel", "WTT", "") == ("3", "6")
    assert cleanup.derive_scope_with_lifecycle("Waste", "WTT", "") == ("3", "5")


def test_classify_est_root_known_and_unknown_roots():
    assert cleanup.classify_est_root("OffSitePurchasedPower") == "electricity"
    assert cleanup.classify_est_root("StationaryCombustion") == "combustion"
    assert cleanup.classify_est_root("Waste") == "non_combustion"
    assert cleanup.classify_est_root("MissingRoot") == "non_combustion"


def test_parse_fuel_token_covers_observed_defra_tokens():
    cases = {
        "Passenger vehicles - Cars - Diesel": "Diesel",
        "Passenger vehicles - Cars - Petrol": "Petrol",
        "Passenger vehicles - Cars - Unknown": "Petrol",
        "Passenger vehicles - Cars - Hybrid": "Petrol",
        "Passenger vehicles - Cars - Plug-in Hybrid Electric Vehicle": "PlugInHybridWithPetrol",
        "Passenger vehicles - Cars - Battery Electric Vehicle": "BatteryElectricVehicle",
        "Passenger vehicles - Cars - BEV": "BatteryElectricVehicle",
        "Passenger vehicles - Cars - CNG": "CompressedNaturalGas",
        "Passenger vehicles - Cars - Compressed Natural Gas": "CompressedNaturalGas",
        "Passenger vehicles - Cars - LPG": "LiquidPetroleumGas",
        "Passenger vehicles - Cars - LNG": "NaturalGas",
        "Passenger vehicles - Cars - Liquefied Natural Gas": "NaturalGas",
        "Managed assets- vehicles - Managed HGV (all diesel) - 100% Laden": "Diesel",
        "Managed assets- vehicles - Managed motorbikes - Small": "Petrol",
    }

    for ef_name, expected in cases.items():
        assert cleanup.parse_fuel_token(ef_name) == expected

    assert cleanup.parse_fuel_token("Passenger vehicles - Cars - Something Else") is None


def test_route_person_travel_row_routes_fleet_to_mobile_combustion():
    row = {
        "Emission Factor Name": "Passenger vehicles - Cars (by market segment) - Mini - Diesel",
        "EST": "PersonTravel_Automobile_Sedan",
        "decision_point_vehicle_type": "PassengerCar",
        "decision_point_fuel_combustion_lifecycle": "",
    }

    routed, trace = cleanup.route_person_travel_row(
        row["EST"],
        row["Emission Factor Name"],
        row,
        list(row),
    )

    assert [item["EST"] for item in routed] == ["MobileCombustion_Diesel"]
    assert routed[0]["decision_point_fuel_combustion_lifecycle"] == "TTW"
    assert trace["rule_id"] == "fleet"


def test_route_person_travel_row_duplicates_travel_and_moves_vehicle_sub_type():
    row = {
        "Emission Factor Name": "Business travel- land - Taxis - Regular taxi",
        "EST": "PersonTravel_Automobile_Taxi",
        "decision_point_vehicle_sub_type": "",
    }

    routed, trace = cleanup.route_person_travel_row(
        row["EST"],
        row["Emission Factor Name"],
        row,
        list(row),
    )

    assert [item["EST"] for item in routed] == [
        "BusinessTravel_Automobile",
        "EmployeeCommuting_Automobile",
    ]
    assert all(item["decision_point_vehicle_sub_type"] == "Taxi" for item in routed)
    assert trace["rule_id"] == "duplicate"


def test_route_person_travel_row_preserves_existing_cabin_class_on_conflict():
    row = {
        "Emission Factor Name": "Business travel- air - Flights - Long-haul, to/from UK - Business class - With RF",
        "EST": "PersonTravel_Air_LongHaul_Business",
        "decision_point_cabin_class": "AveragePassenger",
        "decision_point_haul_length": "",
    }

    routed, trace = cleanup.route_person_travel_row(
        row["EST"],
        row["Emission Factor Name"],
        row,
        list(row),
    )

    assert [item["EST"] for item in routed] == ["BusinessTravel_Air", "EmployeeCommuting_Air"]
    assert all(item["decision_point_haul_length"] == "LongHaul" for item in routed)
    assert all(item["decision_point_cabin_class"] == "AveragePassenger" for item in routed)
    assert "Business" in trace["segments_dropped_due_to_conflict"]


def test_route_person_travel_row_routes_hotel_to_business_travel_only():
    row = {
        "Emission Factor Name": "Hotel stay - Hotel stay - UK",
        "EST": "PersonTravel_Hotel",
    }

    routed, trace = cleanup.route_person_travel_row(
        row["EST"],
        row["Emission Factor Name"],
        row,
        list(row),
    )

    assert [item["EST"] for item in routed] == ["BusinessTravel_Hotel"]
    assert trace["rule_id"] == "hotel"


def test_route_person_travel_row_returns_unmatched_for_unknown_mode():
    row = {
        "Emission Factor Name": "Unknown travel row",
        "EST": "PersonTravel_Foo",
    }

    routed, trace = cleanup.route_person_travel_row(
        row["EST"],
        row["Emission Factor Name"],
        row,
        list(row),
    )

    assert routed == []
    assert trace["rule_id"] == "unmatched"


def test_route_person_travel_row_sets_wtt_on_wtt_fleet_rows():
    row = {
        "Emission Factor Name": "WTT- pass vehs & travel- land - WTT- cars (by size) - Diesel",
        "EST": "PersonTravel_Automobile_Sedan",
    }

    routed, _ = cleanup.route_person_travel_row(
        row["EST"],
        row["Emission Factor Name"],
        row,
        list(row),
    )

    assert routed[0]["EST"] == "MobileCombustion_Diesel"
    assert routed[0]["decision_point_fuel_combustion_lifecycle"] == "WTT"


def test_apply_lifecycle_mutex_enforces_expected_column_by_root():
    electricity_row = {
        "EST": "OffSitePurchasedPower_Grid",
        "decision_point_fuel_combustion_lifecycle": "TTW",
        "decision_point_lifecycle_coverage_profile": "Standard",
    }
    combustion_row = {
        "EST": "StationaryCombustion_Butane",
        "decision_point_fuel_combustion_lifecycle": "TTW",
        "decision_point_lifecycle_coverage_profile": "Standard",
    }
    waste_row = {
        "EST": "Waste_MixedMunicipalSolidWaste",
        "decision_point_fuel_combustion_lifecycle": "TTW",
        "decision_point_lifecycle_coverage_profile": "Standard",
    }

    electricity_after, _ = cleanup.apply_lifecycle_mutex(electricity_row)
    combustion_after, _ = cleanup.apply_lifecycle_mutex(combustion_row)
    waste_after, _ = cleanup.apply_lifecycle_mutex(waste_row)

    assert electricity_after["decision_point_fuel_combustion_lifecycle"] == ""
    assert electricity_after["decision_point_lifecycle_coverage_profile"] == "Standard"
    assert combustion_after["decision_point_fuel_combustion_lifecycle"] == "TTW"
    assert combustion_after["decision_point_lifecycle_coverage_profile"] == ""
    assert waste_after["decision_point_fuel_combustion_lifecycle"] == ""
    assert waste_after["decision_point_lifecycle_coverage_profile"] == ""
    assert cleanup.apply_lifecycle_mutex(waste_after)[0] == waste_after


def test_apply_scope_to_dataframe_applies_lifecycle_overrides_for_all_providers():
    df = pd.DataFrame(
        [
            {
                "Emission Factor Name": "Electricity WTT",
                "EST": "OffSitePurchasedPower_Grid",
                "Usage UOM": "kWh",
                "platform_ef_year": "2025",
                "scope": "",
                "scope_3_category": "",
                "decision_point_fuel_combustion_lifecycle": "",
                "decision_point_lifecycle_coverage_profile": "WTT",
            }
        ]
    )

    defra_df, _, _ = cleanup.apply_scope_to_dataframe(df.copy(), "DEFRA")
    iea_df, _, _ = cleanup.apply_scope_to_dataframe(df.copy(), "IEA")

    assert tuple(defra_df.loc[0, ["scope", "scope_3_category"]]) == ("3", "3")
    assert tuple(iea_df.loc[0, ["scope", "scope_3_category"]]) == ("3", "3")


def test_apply_scope_to_dataframe_preserves_cradle_to_grave_categories_for_non_iea():
    df = pd.DataFrame(
        [
            {
                "Emission Factor Name": "BT air WTT",
                "EST": "BusinessTravel_Air",
                "Usage UOM": "km",
                "platform_ef_year": "2025",
                "scope": "",
                "scope_3_category": "",
                "decision_point_fuel_combustion_lifecycle": "WTT",
                "decision_point_lifecycle_coverage_profile": "",
            },
            {
                "Emission Factor Name": "EC auto WTT",
                "EST": "EmployeeCommuting_Automobile",
                "Usage UOM": "km",
                "platform_ef_year": "2025",
                "scope": "",
                "scope_3_category": "",
                "decision_point_fuel_combustion_lifecycle": "WTT",
                "decision_point_lifecycle_coverage_profile": "",
            },
            {
                "Emission Factor Name": "Waste WTT",
                "EST": "Waste_Paper",
                "Usage UOM": "t",
                "platform_ef_year": "2025",
                "scope": "",
                "scope_3_category": "",
                "decision_point_fuel_combustion_lifecycle": "WTT",
                "decision_point_lifecycle_coverage_profile": "",
            },
            {
                "Emission Factor Name": "Freight TTW",
                "EST": "FreightAndTransportation_RoadTransport",
                "Usage UOM": "ton-km",
                "platform_ef_year": "2025",
                "scope": "",
                "scope_3_category": "",
                "decision_point_fuel_combustion_lifecycle": "TTW",
                "decision_point_lifecycle_coverage_profile": "",
            },
            {
                "Emission Factor Name": "Freight WTT",
                "EST": "FreightandTransportation_RoadTransport",
                "Usage UOM": "ton-km",
                "platform_ef_year": "2025",
                "scope": "",
                "scope_3_category": "",
                "decision_point_fuel_combustion_lifecycle": "WTT",
                "decision_point_lifecycle_coverage_profile": "",
            },
        ]
    )

    result_df, _, _ = cleanup.apply_scope_to_dataframe(df.copy(), "DEFRA")

    assert tuple(result_df.loc[0, ["scope", "scope_3_category"]]) == ("3", "6")
    assert tuple(result_df.loc[1, ["scope", "scope_3_category"]]) == ("3", "7")
    assert tuple(result_df.loc[2, ["scope", "scope_3_category"]]) == ("3", "5")
    assert tuple(result_df.loc[3, ["scope", "scope_3_category"]]) == ("3", "4")
    assert tuple(result_df.loc[4, ["scope", "scope_3_category"]]) == ("3", "4")


def test_apply_iea_methodology_duplication_doubles_rows_and_is_idempotent():
    df = pd.DataFrame(
        [
            {
                "Emission Factor Name": "IEA electricity standard",
                "EST": "OffSitePurchasedPower_Grid",
                "Usage UOM": "kWh",
                "platform_ef_year": "2025",
                "scope": "2",
                "scope_3_category": "",
                "decision_point_lifecycle_coverage_profile": "Standard",
                "data_asset_Business Entity_Location_Country": "USA",
            },
            {
                "Emission Factor Name": "IEA electricity WTT",
                "EST": "OffSitePurchasedPower_Grid",
                "Usage UOM": "kWh",
                "platform_ef_year": "2025",
                "scope": "3",
                "scope_3_category": "3",
                "decision_point_lifecycle_coverage_profile": "WTT",
                "data_asset_Business Entity_Location_Country": "USA",
            },
        ]
    )

    duplicated_df, duplicated_result, _ = cleanup.apply_iea_methodology_duplication(df)
    duplicated_again_df, duplicated_again_result, _ = cleanup.apply_iea_methodology_duplication(
        duplicated_df.copy()
    )

    assert len(duplicated_df) == 4
    assert duplicated_result.rows_modified == 2
    assert "decision_point_scope_2_methodology" in duplicated_df.columns
    assert duplicated_df["decision_point_scope_2_methodology"].tolist() == [
        "Location",
        "Market",
        "Location",
        "Market",
    ]
    assert duplicated_again_df.equals(duplicated_df)
    assert duplicated_again_result.rows_modified == 0


def test_rename_headers_normalizes_iea_2025_aliases():
    renamed = cleanup.rename_headers(
        [
            "decision_point_Fuel Combustion Lifecycle",
            "decision_point_Lifecycle Coverage Profile",
        ]
    )

    assert renamed == [
        "decision_point_fuel_combustion_lifecycle",
        "decision_point_lifecycle_coverage_profile",
    ]


def test_validate_csv_reports_forbidden_root_scope_and_mutex_violations(tmp_path, monkeypatch):
    root = tmp_path
    monkeypatch.setattr(cleanup, "WORKSPACE_ROOT", root)

    file_path = root / "tools" / "Factor_set_mapping" / "Test" / "output" / "bad.csv"
    file_path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(
        [
            {
                "Emission Factor Name": "Bad row",
                "EST": "PersonTravel_Air_LongHaul_Business",
                "Usage UOM": "km",
                "platform_ef_year": "2025",
                "scope": "4",
                "scope_3_category": "99",
                "decision_point_fuel_combustion_lifecycle": "TTW",
                "decision_point_lifecycle_coverage_profile": "Standard",
            }
        ]
    ).to_csv(file_path, index=False)

    issues = cleanup.validate_csv(file_path)
    assert any("Forbidden EST root" in issue for issue in issues)
    assert any("scope" in issue for issue in issues)
    assert any("Lifecycle mutex violated" in issue for issue in issues)


def test_validate_csv_accepts_iea_scope_override_and_methodology_pairs(tmp_path, monkeypatch):
    root = tmp_path
    monkeypatch.setattr(cleanup, "WORKSPACE_ROOT", root)

    file_path = (
        root
        / "tools"
        / "Factor_set_mapping"
        / "IEA"
        / "output"
        / "IEA - Emission Factors_2025_ElectricPower.csv"
    )
    file_path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(
        [
            {
                "Emission Factor Name": "IEA electricity WTT",
                "EST": "OffSitePurchasedPower_Grid",
                "Usage UOM": "kWh",
                "platform_ef_year": "2025",
                "scope": "3",
                "scope_3_category": "3",
                "decision_point_fuel_combustion_lifecycle": "",
                "decision_point_lifecycle_coverage_profile": "WTT",
                "decision_point_scope_2_methodology": "Location",
                "data_asset_Business Entity_Location_Country": "USA",
            },
            {
                "Emission Factor Name": "IEA electricity WTT",
                "EST": "OffSitePurchasedPower_Grid",
                "Usage UOM": "kWh",
                "platform_ef_year": "2025",
                "scope": "3",
                "scope_3_category": "3",
                "decision_point_fuel_combustion_lifecycle": "",
                "decision_point_lifecycle_coverage_profile": "WTT",
                "decision_point_scope_2_methodology": "Market",
                "data_asset_Business Entity_Location_Country": "USA",
            },
        ]
    ).to_csv(file_path, index=False)

    assert cleanup.validate_csv(file_path) == []


def test_validate_csv_rejects_iea_missing_methodology_pair(tmp_path, monkeypatch):
    root = tmp_path
    monkeypatch.setattr(cleanup, "WORKSPACE_ROOT", root)

    file_path = (
        root
        / "tools"
        / "Factor_set_mapping"
        / "IEA"
        / "output"
        / "IEA - Emission Factors_2025_ElectricPower.csv"
    )
    file_path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(
        [
            {
                "Emission Factor Name": "IEA electricity standard",
                "EST": "OffSitePurchasedPower_Grid",
                "Usage UOM": "kWh",
                "platform_ef_year": "2025",
                "scope": "2",
                "scope_3_category": "",
                "decision_point_fuel_combustion_lifecycle": "",
                "decision_point_lifecycle_coverage_profile": "Standard",
                "decision_point_scope_2_methodology": "Location",
                "data_asset_Business Entity_Location_Country": "USA",
            }
        ]
    ).to_csv(file_path, index=False)

    issues = cleanup.validate_csv(file_path)
    assert any("without both Location and Market variants" in issue for issue in issues)


def test_pass_full_warns_for_blank_est_and_wtt_name_without_lifecycle(tmp_path, monkeypatch):
    root = tmp_path
    monkeypatch.setattr(cleanup, "WORKSPACE_ROOT", root)
    cleanup.BACKED_UP_FILES.clear()

    file_path = (
        root
        / "tools"
        / "Factor_set_mapping"
        / "IEA"
        / "output"
        / "IEA - Emission Factors_2025_ElectricPower.csv"
    )
    file_path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(
        [
            {
                "Emission Factor Name": "WTT- electricity factor",
                "EST": "",
                "Usage UOM": "kWh",
                "platform_ef_year": "2025",
                "scope": "",
                "scope_3_category": "",
                "data_asset_Business Entity_Location_Country": "USA",
            }
        ]
    ).to_csv(file_path, index=False)

    result = cleanup.pass_full(file_path, "IEA", dry_run=True, no_backup=True)

    assert any("blank EST" in warning for warning in result.warnings)
    assert any("WTT-named rows with blank lifecycle columns" in warning for warning in result.warnings)


def test_pass_full_is_idempotent_on_fixture(tmp_path, monkeypatch):
    root = tmp_path
    monkeypatch.setattr(cleanup, "WORKSPACE_ROOT", root)
    cleanup.BACKED_UP_FILES.clear()

    fixture = Path(__file__).parent / "fixtures" / "defra_sample.csv"
    file_path = root / "tools" / "Factor_set_mapping" / "Test" / "output" / "defra_sample.csv"
    file_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(fixture, file_path)

    first_result = cleanup.pass_full(file_path, "Test", dry_run=False, no_backup=True)
    first_bytes = file_path.read_bytes()
    second_result = cleanup.pass_full(file_path, "Test", dry_run=False, no_backup=True)
    second_bytes = file_path.read_bytes()

    assert first_result.rows_modified > 0
    assert second_bytes == first_bytes
    assert second_result.rows_modified == 0
    assert cleanup.validate_csv(file_path) == []

    df = pd.read_csv(file_path, dtype=str, keep_default_na=False)
    assert "PersonTravel_" not in "\n".join(df["EST"].tolist())
    assert list(df.columns[:6]) == [
        "Emission Factor Name",
        "EST",
        "Usage UOM",
        "platform_ef_year",
        "scope",
        "scope_3_category",
    ]
