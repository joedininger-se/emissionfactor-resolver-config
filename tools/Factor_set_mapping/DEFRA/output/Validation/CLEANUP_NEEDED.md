# DEFRA Cleanup Needed

Target file:
- `tools/Factor_set_mapping/DEFRA/output/UK DESZN (ex-DEFRA)_2025_Full.csv`

## Summary

- Rows: `2629`
- Duplicate unique-key groups by `Emission Factor Name` + `EST` + `Usage UOM`: `4`
- Extra duplicate rows to condense: `8`
- Non-platform `Usage UOM` values detected: `11`
- Emission factor names not found in `reference_documentation/EmissionFactors.csv`: `15`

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
- `Context_Key`
- `Activity Type`
- `Country`
- `platform_ef_source`
- `mapping_confidence`
- `mapping_notes`
- `da_level_0`
- `da_level_1`
- `da_level_2`
- `da_level_3`
- `business_entity_location_country`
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

## Columns To Rename Or Create

- Keep `platform_ef_year` as the standard year column
- Create `decision_point_heating_value_type` from `Context_Key`
  - map `HHV` -> `HHV`
  - map `LHV` -> `LHV`
  - map all other values, including `N/A`, to blank
- Create `data_asset_Business Entity_Location_Country` from normalized geography
  - if current geography is `Global`, output blank
  - otherwise use the platform country value

No existing DEFRA decision point headers need to be renamed if they are kept.

## Values To Change

Replace all literal `N/A` values with blank in any kept column.

Current literal `N/A` usage is concentrated in these columns:

- `Activity Type` = `2629`
- `Homeworking` = `2626`
- `Cabin Class` = `2573`
- `Radiative Forcing` = `2565`
- `Material` = `2559`
- `Haul Length` = `2557`
- `Disposal Route` = `2495`
- `Context_Key` = `2457`
- `Vehicle Sub-type` = `1150`
- `Vehicle Type` = `964`
- `Vehicle Type API` = `964`
- `Country` = `359`

Normalize `Usage UOM` values to platform `Uom_Code`.

Nonstandard current values:

- `cubic metres`
- `kWh (Gross CV)`
- `kWh (Net CV)`
- `litres`
- `miles`
- `million litres`
- `passenger.km`
- `per FTE Working Hour`
- `Room per night`
- `tonne.km`
- `tonnes`

Known/likely UOM normalizations:

- `cubic metres` -> `m^3`
- `litres` -> `L`
- `miles` -> `mi`
- `tonne.km` -> `ton-km`
- `tonnes` -> `t`
- `kWh (Gross CV)` -> `kWh` with `decision_point_heating_value_type=HHV`
- `kWh (Net CV)` -> `kWh` with `decision_point_heating_value_type=LHV`
- `Room per night` -> likely `room_night`

These values still need platform confirmation because they are not present in `UOMs 1.csv` as exact codes:

- `million litres`
- `passenger.km`
- `per FTE Working Hour`

## Emission Factor Name Gaps

These DEFRA names were not found in `reference_documentation/EmissionFactors.csv` and should be treated as platform gaps or reviewed for name normalization:

- `Freighting goods - Sea tanker - Chemical tanker - 0-4999 dwt`
- `Freighting goods - Sea tanker - Chemical tanker - 10,000-19,999 dwt`
- `Freighting goods - Sea tanker - Chemical tanker - 20,000+ dwt`
- `Freighting goods - Sea tanker - Chemical tanker - 5000-9999 dwt`
- `Freighting goods - Sea tanker - Chemical tanker - Average`
- `Freighting goods - Sea tanker - Products tanker - 0-4999 dwt`
- `Freighting goods - Sea tanker - Products tanker - 10,000-19,999 dwt`
- `Freighting goods - Sea tanker - Products tanker - 20,000-59,999 dwt`
- `Freighting goods - Sea tanker - Products tanker - 5000-9999 dwt`
- `Freighting goods - Sea tanker - Products tanker - 60,000+ dwt`
- `Freighting goods - Sea tanker - Products tanker - Average`
- `WTT- delivery vehs & freight - WTT- sea tanker - Chemical tanker - 0-4999 dwt`
- `WTT- delivery vehs & freight - WTT- sea tanker - Chemical tanker - 10,000-19,999 dwt`
- `WTT- delivery vehs & freight - WTT- sea tanker - Chemical tanker - 20,000+ dwt`
- `WTT- delivery vehs & freight - WTT- sea tanker - Chemical tanker - 5000-9999 dwt`

## Rows To Condense

Condense these duplicate unique-key groups to one final row each:

- `Fuels - Gaseous fuels - Natural gas` + `StationaryCombustion_NaturalGas` + `cubic metres` (`count=3`)
- `Fuels - Gaseous fuels - Natural gas (100% mineral blend)` + `StationaryCombustion_NaturalGas` + `cubic metres` (`count=3`)
- `WTT- fuels - Gaseous fuels - Natural gas` + `StationaryCombustion_NaturalGas` + `cubic metres` (`count=3`)
- `WTT- fuels - Gaseous fuels - Natural gas (100% mineral blend)` + `StationaryCombustion_NaturalGas` + `cubic metres` (`count=3`)

## Final Output Expectations

The cleaned DEFRA final file should:

- start with `Emission Factor Name,EST,Usage UOM,platform_ef_year`
- include only non-empty applicable `decision_point_*` columns
- include `data_asset_Business Entity_Location_Country` only if any row actually needs a country value
- contain no helper columns
- contain no literal `N/A`
- contain one row per unique key
