# EPAEFHUB Cleanup Needed

Target file:
- `tools/Factor_set_mapping/EPAEFHUB/output/EPAEFHUB_2025_Full.csv`

## Summary

- Rows: `336`
- Duplicate unique-key groups by `Emission Factor Name` + `EST` + `Usage UOM`: `0`
- Extra duplicate rows to condense: `0`
- Non-platform `Usage UOM` values detected: `0`
- Emission factor names not found in `reference_documentation/EmissionFactors.csv`: `3`

## Columns To Remove

Remove these columns from the final deliverable:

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
- `Activity Name`
- `Country`
- `platform_ef_source`
- `da_level_0`
- `da_level_1`
- `da_level_2`
- `da_level_3`
- `business_entity_location_country`

## Columns To Rename Or Create

Rename these headers to the standard decision point form:

- `fuel_combustion_lifecycle` -> `decision_point_fuel_combustion_lifecycle`
- `lifecycle_coverage_profile` -> `decision_point_lifecycle_coverage_profile`

Create:

- Keep `platform_ef_year` as the standard year column
- `data_asset_Business Entity_Location_Country` from normalized country
  - keep platform country values such as `USA`
  - leave blank for global factors

Keep as-is:

- `decision_point_heating_value_type`
- `decision_point_vehicle_type`
- `decision_point_vehicle_sub_type`
- `decision_point_material`
- `decision_point_disposal_route`
- `decision_point_haul_length`
- `decision_point_cabin_class`
- `decision_point_homeworking`
- `decision_point_radiative_forcing`
- `decision_point_fuel_type`

## Values To Change

This file does not appear to contain literal `N/A` values.

Country normalization still needs to happen for final output:

- keep `USA` in `data_asset_Business Entity_Location_Country`
- remove legacy country columns after normalization

## Emission Factor Name Gaps

These EPAEFHUB names were not found in `reference_documentation/EmissionFactors.csv` and should be treated as platform gaps or reviewed for name normalization:

- `EPAEFHub - 2025 - Personal Transport - Air Travel - Long Haul (>= 2300 miles)`
- `EPAEFHub - 2025 - Personal Transport - Air Travel - Medium Haul (>= 300 miles, < 2300 miles)`
- `EPAEFHub - 2025 - Personal Transport - Air Travel - Short Haul (< 300 miles)`

## Rows To Condense

No duplicate unique-key groups were found. No row condensation is needed.

## Final Output Expectations

The cleaned EPAEFHUB final file should:

- start with `Emission Factor Name,EST,Usage UOM,platform_ef_year`
- use standardized decision point headers
- use `data_asset_Business Entity_Location_Country` instead of legacy country columns
- contain no helper columns
- contain one row per unique key
