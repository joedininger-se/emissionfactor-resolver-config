## DEFRA 2025 Correction Report

Source log: `c:\vertex-emission-factor-api\.ops\resolver-mappings\resolver_mapping_run_20260312_084322.log`

### What Was Fixed

The resolver-facing UOM normalization was corrected in the DEFRA enrichment pipeline and the live-load CSV was rebuilt from that corrected output.

Files updated:
- `tools/Factor_set_mapping/DEFRA/rules/uom_conversion.py`
- `tools/Factor_set_mapping/DEFRA/add_data_asset_activity_hierarchy.py`
- `tools/Factor_set_mapping/DEFRA/add_data_asset_activity_hierarchy.ps1`
- `tools/Factor_set_mapping/DEFRA/tests/test_export_normalization.py`
- `tools/Factor_set_mapping/DEFRA/scripts/verify_platform_uoms.py`
- `tools/Factor_set_mapping/DEFRA/output/UK DESZN (ex-DEFRA)_2025_Full.csv`

### Corrected UOM Mapping Behavior

- Natural gas now maps to `m^3` for the base DEFRA rows that previously loaded as `L`.
- Passenger vehicle travel rows now map to `km` instead of `kg`.
- Delivery vehicle travel rows now map to `km` instead of `kg`.
- Freight van tonne-distance rows now map to `kg.km` instead of `kg`.

### Platform Verification Findings

Saved sample verification output:
- `tools/Factor_set_mapping/DEFRA/output/defra_2025_platform_verification_samples.csv`

Verified exact matches:
- `Fuels - Gaseous fuels - Natural gas` exists with `kg` and `m^3`
- `Passenger vehicles - Cars (by market segment) - Mini - Diesel` exists with `km`
- `Freighting goods - Vans - Class I (up to 1.305 tonnes) - Diesel` exists with `km` and `kg.km`
- `Delivery vehicles - Vans - Average (up to 3.5 tonnes) - CNG` exists with `km`

Verified missing exact factors:
- `Passenger vehicles - Cars (by market segment) - Mini - Hybrid`
- `Passenger vehicles - Cars (by market segment) - Mini - CNG`
- `Passenger vehicles - Cars (by market segment) - Mini - Plug-in Hybrid Electric Vehicle`
- `Delivery vehicles - Vans - Class I (up to 1.305 tonnes) - Battery Electric Vehicle`
- `Refrigerant & other - Kyoto protocol products - HFC-41 - Emissions including only non-Kyoto products`
- `Refrigerant & other - Kyoto protocol products - Carbon dioxide - Emissions including only non-Kyoto products`
- `Refrigerant & other - Blends - R410A - Emissions including only non-Kyoto products`
- `Waste disposal - Construction - Aggregates - Re-use`
- `Waste disposal - Construction - Aggregates - Composting`
- `Waste disposal - Construction - Average construction - Landfill`

Verified partial / nearby variants:
- `Fuels - Gaseous fuels - Natural gas - HHV` exists with `kWh`, which explains why energy-based natural gas rows are represented as a different EF name variant in the platform.
- `Waste disposal - Construction - Asbestos - Landfill` exists, but `Asbestos - Re-use` does not.

### Interpretation

The original 1,756 mapping errors were not a single issue.

Resolved by the UOM fix:
- Natural gas UOM mismatches
- Passenger vehicle UOM mismatches
- Delivery vehicle UOM mismatches where the factor actually exists
- Freight van UOM mismatches where the factor actually exists

Still unresolved after the UOM fix:
- Exact EF names that do not exist in the platform
- DEFRA names that only exist as different platform variants
- Waste and refrigerant routes/variants that appear to be true platform gaps

### Recommended Next Load Strategy

1. Re-run the resolver with the rebuilt `UK DESZN (ex-DEFRA)_2025_Full.csv`.
2. Expect a meaningful drop in UOM-related errors for natural gas, passenger vehicles, delivery vehicles, freight vans, and the sea-tanker family.
3. Treat the remaining failures as name-remap or platform-gap work, not as generic UOM problems.
4. Use `tools/Factor_set_mapping/DEFRA/scripts/verify_platform_uoms.py` to batch-check additional failing EF names in the UI before the next load.

## Additional Filtering Applied

After verifying the remaining failure families, the load file was filtered to remove rows whose factor names still do not exist in the 2025 DEFRA factor inventory after normalizing string formatting.

Filtered outputs:
- Active load file: `tools/Factor_set_mapping/DEFRA/output/UK DESZN (ex-DEFRA)_2025_Full.csv`
- Parked platform gaps: `tools/Factor_set_mapping/DEFRA/output/UK DESZN (ex-DEFRA)_2025_Full_removed_platform_gaps.csv`
- Removal summary: `tools/Factor_set_mapping/DEFRA/output/defra_2025_removed_platform_gaps_summary.txt`

Counts:
- Kept rows: `6,983`
- Removed rows: `1,777`
- Removed unique factor names: `632`

Examples removed from the active load file:
- `Business travel- land - Cars (by market segment) - Mini - CNG`
- `Hotel stay - Hotel stay - Argentina`
- `Refrigerant & other - Kyoto protocol products - HFC-41 - Emissions including only non-Kyoto products`

Examples intentionally kept in the active load file:
- `Freighting goods - Sea tanker - Chemical tanker - 0–4999 dwt`
- other sea-tanker/product-tanker rows that were verified as formatting mismatches rather than true platform gaps
