# Template Standards

This file defines the required final CSV shape for provider outputs under `tools/Factor_set_mapping/`.

## Purpose

Use this standard when creating or cleaning any final provider output CSV.

Goals:
- produce one consistent schema across providers
- remove helper/source columns that should not ship in final outputs
- ensure exact platform matching for emission factor names and usage UOMs
- make outputs simple enough for deterministic generation by low-capability models

## Required Final Schema

Final output files must contain columns in this exact order:

1. `Emission Factor Name`
2. `EST`
3. `Usage UOM`
4. `platform_ef_year`
5. `decision_point_*` columns
6. `data_asset_*` columns

Rules:
- `decision_point_*` columns come before all `data_asset_*` columns.
- Omit any `decision_point_*` or `data_asset_*` column that is completely blank for the provider file.
- Do not include any other columns in final deliverables.

## Exact Column Naming

### Core columns

- `Emission Factor Name`
- `EST`
- `Usage UOM`
- `platform_ef_year`

### Decision point columns

Prefix:
- `decision_point_`

Format:
- lowercase
- snake_case

Good examples:
- `decision_point_fuel_combustion_lifecycle`
- `decision_point_lifecycle_coverage_profile`
- `decision_point_heating_value_type`
- `decision_point_vehicle_type`

Bad examples:
- `fuel_combustion_lifecycle`
- `decisionPoint_vehicle_type`
- `decision_point_VehicleType`

### Data asset columns

Prefix:
- `data_asset_`

Format:
- lowercase
- snake_case

Good examples:
- `data_asset_Business Entity_Location_Country`
- `data_asset_Business Entity_Location_State`

Bad examples:
- `data_asset_location_country`
- `data_asset_location_state`

## Decision Point Column Order

When present, decision point columns must appear in this order:

### Lifecycle

- `decision_point_fuel_combustion_lifecycle`
- `decision_point_lifecycle_coverage_profile`

### Fuel And Heating

- `decision_point_fuel_blend_profile`
- `decision_point_fuel_type`
- `decision_point_heating_value_type`
- `decision_point_biogenic_treatment`

### Vehicle

- `decision_point_vehicle_sub_type`
- `decision_point_vehicle_type`

### Transport

- `decision_point_cabin_class`
- `decision_point_haul_length`
- `decision_point_radiative_forcing`

### Waste

- `decision_point_disposal_route` (required for Waste because disposal route is no longer encoded in `EST`)
- `decision_point_material`

### Location

- `decision_point_homeworking`

### Electricity

- `decision_point_scope_2_methodology`

### Refrigerants

- `decision_point_refrigerant_type`

### Other

- any new `decision_point_*` columns not listed above
- sort new columns alphabetically after the grouped standard columns

## Decision Points To Exclude From Standardization

Do not add these UI concepts as standardized `decision_point_*` columns in provider templates:

- `fuel_phase` because it is derivable from the taxonomy / `EST` path
- `is_renewable` because renewable claim handling should be modeled through EST sub-activities rather than a boolean
- `grid_region` because it describes EF granularity, not factor selection; use location data assets for routing instead
- `data_quality_tier` because it describes activity-data quality, not emission-factor selection
- `investment_type` because it belongs to financed-emissions attribution / calculation method configuration
- `supplier_specific` because EF-set preference belongs in calculation method configuration, not provider template rows

## Allowed Values

### `decision_point_fuel_combustion_lifecycle`

Allowed values:
- `TTW`
- `WTT`
- blank

Forbidden:
- `TTW+WTT`
- `N/A`

### `decision_point_lifecycle_coverage_profile`

Allowed values:
- `Standard`
- `WTT`
- `TDLoss`
- blank

Forbidden:
- combined values such as `Standard+WTT`
- `N/A`

### `decision_point_heating_value_type`

Allowed values:
- `HHV`
- `LHV`
- blank

### `decision_point_biogenic_treatment`

Allowed values:
- `Included`
- `Excluded`
- `ReportedSeparately`
- blank

Rule:
- use this only when the provider / factor set truly distinguishes rows by biogenic treatment
- prefer blank when the factor set does not differentiate biogenic handling

### `decision_point_vehicle_type`

Rule:
- must match platform API values exactly

Examples:
- `PassengerCar`
- `HeavyDutyTruck`
- `Rail`
- `LightDutyTruck`

### `decision_point_vehicle_sub_type`

Allowed values (automobile):

- `Minivan`
- `Moped`
- `Motorcycle`
- `Other`
- `Scooter`
- `Sedan`
- `Taxi`
- `Truck`
- `Van`

Allowed values (bus):

- `IntercityBus`
- `LocalBus`

Allowed values (rail):

- `InternationalRail`
- `LightRailAndTram`
- `NationalRail`
- `Subway`

Allowed values (ferry):

- `Pedestrian Passenger`
- `Vehicle Passenger`

Allowed values (human powered):

- `Bicycle`
- `Walking`

Rule:

- must match the values listed above for **BusinessTravel** and **EmployeeCommuting** categories
- for other categories (e.g. Mobile Combustion, Freight), values are provider/set-specific
- blank when not applicable

### `decision_point_cabin_class`

Allowed values:

- `AveragePassenger`
- `Business`
- `Economy`
- `FirstClass`
- `PremiumEconomy`
- blank

Rule:

- applies to air travel only (`BusinessTravel_Air`, `EmployeeCommuting_Air`)
- blank for non-air travel

### `decision_point_haul_length`

Allowed values:

- `ShortHaul`
- `MediumHaul`
- `LongHaul`
- blank

Rule:

- applies to air travel only (`BusinessTravel_Air`, `EmployeeCommuting_Air`)
- blank for non-air travel

### `decision_point_disposal_route`

Preferred values:
- `Landfill`
- `Incineration`
- `Open-loop recycling`
- `Closed-loop recycling`
- `Composting`
- `AnaerobicDigestion`
- `WasteToEnergy`
- `WastewaterTreatment`

Rule:
- use the preferred list when possible
- if a real new value is required, add it as a new normalized value instead of inventing spelling variants of an existing one

### `decision_point_fuel_type`

Rule:
- flexible value set
- must be consistent within the provider

Examples:
- `Diesel`
- `Petrol`
- `CNG`
- `BEV`
- `PHEV`
- `Hybrid`
- `Unknown`

### `decision_point_material`

Rule:
- flexible value set
- keep naming consistent within the provider

### `decision_point_homeworking`

Allowed values:

- `OfficeEquipment`
- `Heating`
- `Combined`
- blank

Rule:

- applies only to `EmployeeCommuting_Homeworking` EST rows
- blank for all non-homeworking rows

### `decision_point_refrigerant_type`

Allowed values:
- `HFC-134a`
- `HFC-410A`
- `R-404A`
- `R-407C`
- `R-22`
- `CO2`
- `Ammonia`
- `Other`
- blank

Rule:
- use the refrigerant identifier that matches the source factor set
- for blends, use the blend name rather than decomposing into components

## Data Asset Rules

### `data_asset_Business Entity_Location_Country`

Rules:
- use the platform `Country_Name` value from `reference_documentation/Country_State.csv`
- examples: `Germany`, `France`, `USA`, `United Kingdom`
- leave blank for regional aggregates and global factors
- do not use ISO codes like `US`, `GB`, `AU`
- do not use `Global`

### `data_asset_Business Entity_Location_State`

Rules:
- use the platform `State_Name` value from `reference_documentation/Country_State.csv` for subnational geography
- leave blank when the factor is only defined at country or broader geography
- do not populate this field with country names or ISO codes

### Geography Source Field Selection

Rules:
- if a source or reference file contains both `Country_Name` and `State_Name`, use `Country_Name` for country-level fields
- use `State_Name` only for state, province, or other subnational fields
- never populate `data_asset_Business Entity_Location_Country` from `State_Name`

## EST Rules

`EST` is the canonical taxonomy field.

Rules:
- build `EST` from the taxonomy path
- use underscores between all included levels
- do not add trailing underscores for missing levels
- do not use spaces
- preserve the platform taxonomy casing from `reference_documentation/Data_Asset_list_with_levels.csv` (keep in sync with `reference_documentation/Copy of Data Asset list with levels.csv`; run `reference_documentation/apply_flattened_taxonomy.bat` if the latter was locked during an update)

Good examples:

- `StationaryCombustion_Coal_Anthracite`
- `StationaryCombustion_Butane`
- `BusinessTravel_Automobile`
- `BusinessTravel_Air`
- `EmployeeCommuting_Automobile`
- `EmployeeCommuting_HumanPowered`
- `Waste_MixedMunicipalSolidWaste`

Note: for **BusinessTravel** and **EmployeeCommuting**, EST stops at Level 1 (transport mode). Further specificity (vehicle sub-type, haul length, cabin class, homeworking type) is captured via `decision_point_*` columns, not in the EST path.

## Missing Values

Use blank cells for every missing or not-applicable value.

Do not use:
- `N/A`
- `null`
- `-`

Python generation rule:
- emit `""` for missing values

## Unique Row Key

Each final row must be unique by:

1. `Emission Factor Name`
2. `EST`
3. `Usage UOM`

If the source contains multiple rows with the same unique key because of gas-specific values or other helper splits, condense those source rows into one final row.

## Validation Sources

Validate against these reference files:

- `Emission Factor Name` -> `reference_documentation/EmissionFactors.csv`, column `Name`
- `Usage UOM` -> `reference_documentation/UOMs 1.csv`, column `Uom_Code`
- `EST` path segments -> `reference_documentation/Data_Asset_list_with_levels.csv` (or `reference_documentation/Copy of Data Asset list with levels.csv` once synced — see `reference_documentation/apply_flattened_taxonomy.bat`)

Rules:
- if an emission factor does not exist in the platform yet, it may remain in the file
- if a UOM is ambiguous, verify it against the live platform

## Columns To Exclude

These columns must not appear in final outputs:

- `ID`
- `Scope`
- `Level 1`
- `Level 2`
- `Level 3`
- `Level 4`
- `Column Text`
- `UOM (Simple)`
- `GHG/Unit`
- `GHG Conversion Factor 2025`
- `CO2 EF Value`
- `CH4 EF Value`
- `N2O EF Value`
- `Activity Name`
- `Context_Key`
- `Activity Type`
- `da_level_0`
- `da_level_1`
- `da_level_2`
- `da_level_3`
- `mapping_confidence`
- `mapping_notes`
- `platform_ef_source`
- `Platform Name`
- `Vehicle Type`
- `Vehicle Type API`
- `Material`
- `Disposal Route`
- `Haul Length`
- `Cabin Class`
- `Vehicle Sub-type`
- `Homeworking`
- `Radiative Forcing`
- `Country`
- `business_entity_location_country`

Also exclude:
- any duplicate helper column whose meaning is already represented by a standardized `decision_point_*` or `data_asset_*` column

## Output File Naming

Use one of these patterns:

- category-specific: `<Provider>_<Year>_<Category>.csv`
- complete provider output: `<Provider>_<Year>_Full.csv`

Examples:
- `DEFRA_2025_StationaryCombustion.csv`
- `DEFRA_2025_Full.csv`

## Required Folder Structure

Each provider folder under `tools/Factor_set_mapping/<Provider>/` must include:

- `output/`
- `output/Validation/`
- `rules/`

## Example Header

Example compliant header with common optional columns present:

```csv
Emission Factor Name,EST,Usage UOM,platform_ef_year,decision_point_fuel_combustion_lifecycle,decision_point_lifecycle_coverage_profile,decision_point_fuel_type,decision_point_heating_value_type,decision_point_biogenic_treatment,decision_point_vehicle_sub_type,decision_point_vehicle_type,decision_point_cabin_class,decision_point_haul_length,decision_point_radiative_forcing,decision_point_disposal_route,decision_point_material,decision_point_homeworking,decision_point_scope_2_methodology,decision_point_refrigerant_type,data_asset_Business Entity_Location_Country,data_asset_Business Entity_Location_State
```

## Example Rows

Stationary combustion, DEFRA:

```csv
Fuels - Gaseous fuels - Butane,StationaryCombustion_Butane,t,2025,TTW,,,,,,,,,,,
```

Stationary combustion, EPAEFHUB:

```csv
EPAEFHub - 2025 - Coal and Coke - Anthracite,StationaryCombustion_Coal_Anthracite,MMBtu,2025,TTW,,,HHV,,,,,,,,USA,
```

Person travel with vehicle typing:

```csv
Business travel- land - Cars (by size) - Medium car - Diesel,BusinessTravel_Automobile,km,2025,,,Diesel,,Sedan,PassengerCar,,,,,,,,
```

## Deterministic Cleanup Procedure

When converting an existing provider file into the final standard:

1. Load the source CSV.
2. Remove all excluded helper/source columns.
3. Rename any source `Year` column to `platform_ef_year`.
4. Rename any nonstandard decision point column to the standard `decision_point_*` form.
5. Create `data_asset_Business Entity_Location_Country` from normalized country data if country is required.
6. Create `data_asset_Business Entity_Location_State` from normalized state/province data if subnational geography is required.
7. Replace all literal `N/A`, `null`, and `-` values with blank.
8. Normalize `Usage UOM` to the platform `Uom_Code`.
9. Validate `Emission Factor Name` against platform references.
10. Validate `EST` against the taxonomy reference.
11. Condense duplicate rows using the unique key.
12. Reorder columns into the exact final order.

