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
5. `scope`
6. `scope_3_category`
7. `decision_point_*` columns
8. `data_asset_*` columns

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
- `scope`
- `scope_3_category`

### Scope derivation

Populate `scope` and `scope_3_category` from the `EST` root whenever the taxonomy makes the mapping unambiguous.

Standard derivation table:

- `StationaryCombustion_*` -> `scope=1`, `scope_3_category=`
- `MobileCombustion_*` -> `scope=1`, `scope_3_category=`
- `IndustrialProcessEmissions_*` -> `scope=1`, `scope_3_category=`
- `RefrigerantsAndFugitiveGases_*` -> `scope=1`, `scope_3_category=`
- `RefrigerantsandFugitiveGases_*` -> `scope=1`, `scope_3_category=`
- `OffSitePurchasedPower_*` -> `scope=2`, `scope_3_category=`
- `BusinessTravel_*` -> `scope=3`, `scope_3_category=6`
- `EmployeeCommuting_*` -> `scope=3`, `scope_3_category=7`
- `Waste_*` -> `scope=3`, `scope_3_category=5`
- `FreightAndTransportation_*` -> `scope=3`, `scope_3_category=` (ambiguous; backfill manually if upstream vs downstream is known)
- `FreightandTransportation_*` -> `scope=3`, `scope_3_category=` (ambiguous; backfill manually if upstream vs downstream is known)
- `Water_*` -> `scope=3`, `scope_3_category=` (ambiguous; backfill manually if water supply vs treatment is known)
- `Outsideofscopes_*` -> `scope=`, `scope_3_category=`

Lifecycle-aware overrides (apply to all providers after the standard EST-root mapping):

- `StationaryCombustion_*`, `MobileCombustion_*`, and `IndustrialProcessEmissions_*` with `decision_point_fuel_combustion_lifecycle=WTT` -> `scope=3`, `scope_3_category=3`
- `OffSitePurchasedPower_*` with `decision_point_lifecycle_coverage_profile=WTT` or `TDLoss` -> `scope=3`, `scope_3_category=3`
- `FreightAndTransportation_*` and `FreightandTransportation_*` -> `scope=3`, `scope_3_category=4`
- `BusinessTravel_*` stays `scope=3`, `scope_3_category=6`, `EmployeeCommuting_*` stays `scope=3`, `scope_3_category=7`, and `Waste_*` stays `scope=3`, `scope_3_category=5` even when `decision_point_fuel_combustion_lifecycle=WTT`

### Scope allowed values

For `scope`:

- `1`
- `2`
- `3`
- blank

For `scope_3_category`:

- `1` through `15`
- blank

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

Parsing rule for API compatibility:
- after the `data_asset_` prefix, the header must split into exactly 3 underscore-delimited parts: `<TypeName>_<AssetName>_<FieldLabel>`
- `data_asset_Business Entity_Location_Country` works because it parses as `Business Entity` / `Location` / `Country`
- `data_asset_location_country` does not work because it parses as only `location` / `country`, so the API ignores the column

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

Allowed values:

- `Location`
- `Market`
- blank

Rule:

- use this column when a provider intentionally ships paired Scope 2 methodology variants
- for the IEA 2025 ElectricPower pilot, every final row must have exactly one of the two non-blank values above
- the IEA 2025 ElectricPower pilot emits one `Location` row and one `Market` row for each factor, including rows whose lifecycle override moves them to Scope 3 Category 3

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

Usage:
- use this column for combustion rows only
- each row may populate at most one of `decision_point_fuel_combustion_lifecycle` and `decision_point_lifecycle_coverage_profile`
- combustion roots (`StationaryCombustion`, `MobileCombustion`, `BusinessTravel`, `EmployeeCommuting`, `FreightAndTransportation`, `FreightandTransportation`) use this column

### `decision_point_lifecycle_coverage_profile`

Allowed values:
- `Standard`
- `WTT`
- `TDLoss`
- blank

Forbidden:
- combined values such as `Standard+WTT`
- `N/A`

Usage:
- use this column for electricity rows only
- each row may populate at most one of `decision_point_fuel_combustion_lifecycle` and `decision_point_lifecycle_coverage_profile`
- electricity rows (`OffSitePurchasedPower_*`) use this column
- non-combustion, non-electricity rows should leave both lifecycle columns blank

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

### Forbidden EST roots

- `PersonTravel` must not appear in final outputs
- remap fleet-vehicle rows to `MobileCombustion_<Fuel>`
- remap hotel rows to `BusinessTravel_Hotel`
- remap passenger travel rows to `BusinessTravel_<Level1>` and `EmployeeCommuting_<Level1>`
- for remapped travel rows, push sub-type, haul-length, and cabin-class detail into `decision_point_*` columns instead of leaving them in the EST path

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

Exception:

- if `decision_point_scope_2_methodology` is intentionally used to express `Location` versus `Market` variants, uniqueness expands to `Emission Factor Name` + `EST` + `Usage UOM` + `decision_point_scope_2_methodology`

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

When a downstream loader resolves the EF set from the filename, `<Provider>` must match the platform EF set name exactly.

Examples:
- `DEFRA_2025_StationaryCombustion.csv`
- `DEFRA_2025_Full.csv`
- `IEA - Emission Factors_2024_ElectricPower.csv`

## Required Folder Structure

Each provider folder under `tools/Factor_set_mapping/<Provider>/` must include:

- `output/`
- `output/Validation/`
- `rules/`

## Example Header

Example compliant header with common optional columns present:

```csv
Emission Factor Name,EST,Usage UOM,platform_ef_year,scope,scope_3_category,decision_point_fuel_combustion_lifecycle,decision_point_lifecycle_coverage_profile,decision_point_fuel_type,decision_point_heating_value_type,decision_point_biogenic_treatment,decision_point_vehicle_sub_type,decision_point_vehicle_type,decision_point_cabin_class,decision_point_haul_length,decision_point_radiative_forcing,decision_point_disposal_route,decision_point_material,decision_point_homeworking,decision_point_scope_2_methodology,decision_point_refrigerant_type,data_asset_Business Entity_Location_Country,data_asset_Business Entity_Location_State
```

## Example Rows

Stationary combustion, DEFRA:

```csv
Fuels - Gaseous fuels - Butane,StationaryCombustion_Butane,t,2025,1,,TTW,,,,,,,,,,,,,
```

Stationary combustion, EPAEFHUB:

```csv
EPAEFHub - 2025 - Coal and Coke - Anthracite,StationaryCombustion_Coal_Anthracite,MMBtu,2025,1,,TTW,,,HHV,,,,,,,,,USA,
```

Business travel with vehicle typing:

```csv
Business travel- land - Cars (by size) - Medium car - Diesel,BusinessTravel_Automobile,km,2025,3,6,,,Diesel,,Sedan,PassengerCar,,,,,,,,,
```

## Deterministic Cleanup Procedure

When converting an existing provider file into the final standard:

1. Load the source CSV.
2. Remove all excluded helper/source columns.
3. Rename any source `Year` column to `platform_ef_year`.
3a. Insert `scope` and `scope_3_category` after `platform_ef_year` and derive them from the `EST` root when the mapping is known.
3b. Apply the lifecycle-aware scope overrides described above after the EST-root derivation.
3c. Apply the lifecycle mutual-exclusion rule so each row uses only the lifecycle column appropriate for its `EST` root.
3d. For the IEA 2025 ElectricPower file only, duplicate each factor into `Location` and `Market` methodology variants.
4. Rename any nonstandard decision point column to the standard `decision_point_*` form.
5. Create `data_asset_Business Entity_Location_Country` from normalized country data if country is required.
6. Create `data_asset_Business Entity_Location_State` from normalized state/province data if subnational geography is required.
7. Replace all literal `N/A`, `null`, and `-` values with blank.
8. Normalize `Usage UOM` to the platform `Uom_Code`.
9. Validate `Emission Factor Name` against platform references.
10. Validate `EST` against the taxonomy reference.
11. Condense duplicate rows using the unique key.
12. Reorder columns into the exact final order.

## Pilot Rollout Notes

Current follow-ups after the IEA-only pilot:

- (done) lifecycle-aware scope overrides now apply to all providers via the cleanup script; follow up by inlining the same logic into the per-provider create/update scripts
- decide whether DEFRA `WTT- pass vehs` rows should stay at Scope 3 Category 3 or move into BusinessTravel / EmployeeCommuting
- revisit `Water_*`, `OnSiteEnergyGeneration`, refrigerant leased-asset handling, and downstream freight Category 9 handling
- deduplicate EST spelling variants such as `FreightAndTransportation` versus `FreightandTransportation`
- clean up BaseCarbone rows with blank `EST`
- decide whether to re-enable IEA 2023/2024 files in the automated cleanup set

