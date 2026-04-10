# Decision Points and Supplemental Data by Factor Set Provider

This document cross-references the platform’s **emission factor (EF) set providers** against:

- **Decision Points**: configuration choices that can change calculation branching, lifecycle stages required, or EF-set eligibility.
- **Supplemental Data**: inputs that affect EF resolution/scoring and calculations, but are not necessarily “forks in the road”.

It is organized around the platform taxonomy’s **Level 0** categories from [`c:\ef_set_mapping\reference_documentation\Data_Asset_list_with_levels.csv`](c:\ef_set_mapping\reference_documentation\Data_Asset_list_with_levels.csv) (authoritative flattened taxonomy; sync to [`Copy of Data Asset list with levels.csv`](c:\ef_set_mapping\reference_documentation\Copy%20of%20Data%20Asset%20list%20with%20levels.csv) via `reference_documentation/apply_flattened_taxonomy.bat` when needed).

---

## Key sources and confidence

- **Platform / architecture sources (high confidence)**:
  - [`c:\vertex-software-architecture-1\docs\product\platform\discoveries\calculation-method\EF-selection-decision-rules.md`](c:\vertex-software-architecture-1\docs\product\platform\discoveries\calculation-method\EF-selection-decision-rules.md)
  - [`c:\vertex-software-architecture-1\docs\architecture\measurement\ghg-normalization\reference\decision-points.md`](c:\vertex-software-architecture-1\docs\architecture\measurement\ghg-normalization\reference\decision-points.md)
  - [`c:\vertex-software-architecture-1\docs\architecture\measurement\ghg-normalization\reference\calculation-methods.md`](c:\vertex-software-architecture-1\docs\architecture\measurement\ghg-normalization\reference\calculation-methods.md)
  - [`c:\vertex-software-architecture-1\docs\architecture\measurement\ghg-normalization\reference\emission-factor-library.md`](c:\vertex-software-architecture-1\docs\architecture\measurement\ghg-normalization\reference\emission-factor-library.md)
  - [`c:\vertex-software-architecture-1\docs\architecture\measurement\ghg-normalization\reference\scope-assignment.md`](c:\vertex-software-architecture-1\docs\architecture\measurement\ghg-normalization\reference\scope-assignment.md)
- **Provider data present in this workspace (verified)**:
  - DEFRA decision-point mapping rules + mapped output:
    - [`c:\vertex-software-architecture-1\docs\product\platform\discoveries\calculation-method\DEFRA-decision-point-mapping-rules.md`](c:\vertex-software-architecture-1\docs\product\platform\discoveries\calculation-method\DEFRA-decision-point-mapping-rules.md)
    - [`c:\ef_set_mapping\tools\Factor_set_mapping\DEFRA\output\defra_2025_mapped.csv`](c:\ef_set_mapping\tools\Factor_set_mapping\DEFRA\output\defra_2025_mapped.csv)
  - EPA EF Hub stationary combustion mapping output:
    - [`c:\ef_set_mapping\tools\Factor_set_mapping\EPAEFHUB\output\epa_efhub_2025_stationary_combustion.csv`](c:\ef_set_mapping\tools\Factor_set_mapping\EPAEFHUB\output\epa_efhub_2025_stationary_combustion.csv)
    - [`c:\ef_set_mapping\tools\Factor_set_mapping\EPAEFHUB\map_epa_stationary_combustion.py`](c:\ef_set_mapping\tools\Factor_set_mapping\EPAEFHUB\map_epa_stationary_combustion.py)
- **External standards / provider methodology (informational)**:
  - GHG Protocol Scope 2 Guidance: `https://ghgprotocol.org/scope-2-guidance`
  - US EPA eGRID overview: `https://www.epa.gov/egrid`
  - Green-e Residual Mix: `https://www.green-e.org/residual-mix`
  - IEA Emissions Factors: `https://www.iea.org/data-and-statistics/data-product/emissions-factors-2025`
  - Australia NGA Factors (DCCEEW): `https://www.dcceew.gov.au/climate-change/publications/national-greenhouse-accounts-factors-2024`
  - Canada NIR: `https://www.canada.ca/en/environment-climate-change/services/climate-change/greenhouse-gas-emissions/inventory.html`

**Important note on “cross reference”:** Many providers listed in the UI are stored/resolved in the **Emission Factor Library (EFL)** service (treated as a black box by the Emissions Hub). For those providers, this document cross-references based on **platform resolver-field discovery + decision point schemas**, plus publicly described provider shapes, rather than raw provider files in this repo.

---

## Provider list (as seen in the UI)

From the platform screenshot, the selectable EF sets include:

- **AIB EU Residual Mixes**
- **Australian Government Greenhouse Account Factors (NGA)**
- **Chunkd Cookies LLC** *(org-specific/custom set; treat as supplier/vendor-provided)*
- **Environment Canada – National Inventory Report**
- **EPAEFHub**
- **Green-e Residuals**
- **IEA**
- **Non-Emission Source**
- **Refrigerants**
- **UK DESNZ (ex-DEFRA)**
- **US eGRID**
- **US EPA EEIO**
- **Vendor Emission Factors**

---

## Decision points (canonical vs proposed)

This is the consolidated list used throughout the platform docs. “Canonical” means it is explicitly modeled in the decision point schema and/or calculation method model; “Proposed” means it appears as a gap item in the EF-selection rules discovery work.

### Canonical decision points (modeled)

| Decision point key | Typical allowed values | Where it primarily affects | Source |
|---|---|---|---|
| `fuel_combustion_lifecycle` | `TTW`, `WTT`, `TTW+WTT` | Lifecycle stage expansion (multiple EF resolves) | [`decision-points.md`](c:\vertex-software-architecture-1\docs\architecture\measurement\ghg-normalization\reference\decision-points.md), [`EF-selection-decision-rules.md`](c:\vertex-software-architecture-1\docs\product\platform\discoveries\calculation-method\EF-selection-decision-rules.md) |
| `heating_value_type` | `LHV`, `HHV`, `NotApplicable` | EF viability/scoring (HVT mismatch penalty) | [`decision-points.md`](c:\vertex-software-architecture-1\docs\architecture\measurement\ghg-normalization\reference\decision-points.md) |
| `scope2_methodology` | `Location`, `Market`, `Both` | EF set viability (LB vs MB) | [`decision-points.md`](c:\vertex-software-architecture-1\docs\architecture\measurement\ghg-normalization\reference\decision-points.md) |
| `lifecycle_coverage_profile` | `StandardOnly`, `Standard+WTT`, `Standard+TDLoss`, `Standard+WTT+TDLoss` | Purchased electricity composition (S2 gen + S3.3 WTT/TDLoss) | [`decision-points.md`](c:\vertex-software-architecture-1\docs\architecture\measurement\ghg-normalization\reference\decision-points.md), [`Decision_Points_Summary.md`](c:\ef_set_mapping\Decision_Points_Summary.md) |
| `transport_lifecycle_coverage` | `TTWOnly`, `TTW+WTT` | Transport lifecycle staging | [`EF-selection-decision-rules.md`](c:\vertex-software-architecture-1\docs\product\platform\discoveries\calculation-method\EF-selection-decision-rules.md) |
| `disposal_route` *(aka `waste_treatment_pathway`)* | (normalized set) e.g. `Landfill`, `Incineration`, `Recycling`, `Composting`, `AnaerobicDigestion`, `WasteToEnergy`, `WastewaterTreatment` | Waste EF routing | [`EF-selection-decision-rules.md`](c:\vertex-software-architecture-1\docs\product\platform\discoveries\calculation-method\EF-selection-decision-rules.md) |
| `refrigerant_type` | refrigerant IDs | EF row selection (GWP identity) | [`EF-selection-decision-rules.md`](c:\vertex-software-architecture-1\docs\product\platform\discoveries\calculation-method\EF-selection-decision-rules.md) |
| `quantity_derivation_method` | `DirectLeak`, `RechargeProxy`, `InventoryBalance` | quantity modeling (not EF viability) | [`EF-selection-decision-rules.md`](c:\vertex-software-architecture-1\docs\product\platform\discoveries\calculation-method\EF-selection-decision-rules.md) |
| `allocation_basis` | `Mass`, `Economic`, `Energy`, `Custom` | post-selection allocation | [`EF-selection-decision-rules.md`](c:\vertex-software-architecture-1\docs\product\platform\discoveries\calculation-method\EF-selection-decision-rules.md) |
| `product_lifecycle_boundary` | `CradleToGate`, `CradleToGrave` | Cat 1/2/10/11/12 lifecycle | [`EF-selection-decision-rules.md`](c:\vertex-software-architecture-1\docs\product\platform\discoveries\calculation-method\EF-selection-decision-rules.md) |
| `capital_goods_boundary` | `CradleToGate_AcquisitionYear` | Cat 2 methodology | [`EF-selection-decision-rules.md`](c:\vertex-software-architecture-1\docs\product\platform\discoveries\calculation-method\EF-selection-decision-rules.md) |
| `upstream_energy_components` | `WTT`, `TDLoss`, `WTT+TDLoss` | Cat 3 composition | [`EF-selection-decision-rules.md`](c:\vertex-software-architecture-1\docs\product\platform\discoveries\calculation-method\EF-selection-decision-rules.md) |
| `use_phase_assumption_profile` | `Lifetime`, `Utilization`, `ScenarioSet` | Cat 11 application | [`EF-selection-decision-rules.md`](c:\vertex-software-architecture-1\docs\product\platform\discoveries\calculation-method\EF-selection-decision-rules.md) |
| `lease_boundary_classification` | `OperationalControl`, `NoControl_Scope3` | scope attribution for lease categories | [`EF-selection-decision-rules.md`](c:\vertex-software-architecture-1\docs\product\platform\discoveries\calculation-method\EF-selection-decision-rules.md) |
| `financed_emissions_attribution_basis` | `EquityShare`, `DebtShare`, `CapitalProvided` | Cat 15 attribution | [`EF-selection-decision-rules.md`](c:\vertex-software-architecture-1\docs\product\platform\discoveries\calculation-method\EF-selection-decision-rules.md) |

### Proposed decision points (gap inventory)

| Proposed key | Example values | Why it matters | Source |
|---|---|---|---|
| `scope2_market_instrument_type` | `SupplierSpecific`, `ResidualMix`, `UnbundledEAC` (REC/GO), `PPA` | Market-based routing/eligibility | [`EF-selection-decision-rules.md`](c:\vertex-software-architecture-1\docs\product\platform\discoveries\calculation-method\EF-selection-decision-rules.md) |
| `aviation_radiative_forcing_profile` | `None`, `DEFRA_Uplift`, `CustomMultiplier` | Air travel uplift treatment | [`EF-selection-decision-rules.md`](c:\vertex-software-architecture-1\docs\product\platform\discoveries\calculation-method\EF-selection-decision-rules.md) |
| `fuel_blend_profile` | `B5`, `B20`, `E10`, `E85`, `CustomFraction` | Blended fuel correctness | [`EF-selection-decision-rules.md`](c:\vertex-software-architecture-1\docs\product\platform\discoveries\calculation-method\EF-selection-decision-rules.md) |
| `biogenic_feedstock_origin` | `ResidueWaste`, `DedicatedCrop`, `ForestBiomass`, `Manure`, `Unknown` | Biofuel comparability + auditability | [`EF-selection-decision-rules.md`](c:\vertex-software-architecture-1\docs\product\platform\discoveries\calculation-method\EF-selection-decision-rules.md) |
| `biogenic_carbon_reporting_profile` | `ReportSeparately`, `IncludeInCO2e`, `ExcludeBiogenicCO2` | Biogenic reporting differences | [`EF-selection-decision-rules.md`](c:\vertex-software-architecture-1\docs\product\platform\discoveries\calculation-method\EF-selection-decision-rules.md) |

---

## Provider cross-reference (decision points + supplemental data)

### What “supplemental data” means in the platform

At runtime, the Hub passes context to the EFL resolve call as `dataAssets[]` (entity properties) plus activity attributes *as needed*, based on resolver-field discovery:

- EFL field discovery: `GET /emission-factor-sets/{setId}/resolvers/fields?...`
- EF resolve: `POST /emission-factors/resolve`

See [`emission-factor-library.md`](c:\vertex-software-architecture-1\docs\architecture\measurement\ghg-normalization\reference\emission-factor-library.md) and [`technical.md`](c:\vertex-software-architecture-1\docs\architecture\measurement\ghg-normalization\reference\technical.md).

### Provider matrix

Legend:

- **Verified**: confirmed by datasets/scripts in this workspace or explicit platform docs.
- **Inferred**: based on publicly described provider behavior + platform design.

| Provider | Decision points it directly participates in | Common supplemental fields / attributes | Verification |
|---|---|---|---|
| **UK DESNZ (ex-DEFRA)** | `fuel_combustion_lifecycle` (TTW vs WTT rows), air travel RF handling, waste pathways, transport lifecycle | Activity attributes used as selectors: `Lifecycle`, `Vehicle Type`, `Vehicle Sub-type`, `Haul Length`, `Cabin Class`, `Ferry Passenger Type`, `Material`, `Disposal Route`, `Homeworking`, `Radiative Forcing`, `Country` | **Verified** via [`defra_2025_mapped.csv`](c:\ef_set_mapping\tools\Factor_set_mapping\DEFRA\output\defra_2025_mapped.csv) + DEFRA mapping rules doc |
| **EPAEFHub** | `heating_value_type` (HHV in the mapping output), `fuel_combustion_lifecycle` (TTW only for stationary combustion table) | Fuel type + unit basis; no WTT in the stationary combustion table output | **Verified** via [`epa_efhub_2025_stationary_combustion.csv`](c:\ef_set_mapping\tools\Factor_set_mapping\EPAEFHUB\output\epa_efhub_2025_stationary_combustion.csv) |
| **US eGRID** | `scope2_methodology=Location` and electricity routing by geography | `da_location` fields: `country=US` plus **`postal_code` or `state`** for subregion mapping | **Verified (platform)**: field requirement is explicit in [`emission-factor-library.md`](c:\vertex-software-architecture-1\docs\architecture\measurement\ghg-normalization\reference\emission-factor-library.md) and [`technical.md`](c:\vertex-software-architecture-1\docs\architecture\measurement\ghg-normalization\reference\technical.md) |
| **Green-e Residuals** | `scope2_methodology=Market` (residual mix for MB fallback) | US region/subregion (typically eGRID subregion); **instrument type = ResidualMix** (MB) | **Inferred** (provider behavior) + **Verified (platform pattern)**: MB residual-mix concept is modeled; provider-specific resolver fields are in EFL |
| **AIB EU Residual Mixes** | `scope2_methodology=Market` (EU residual mix) | `da_location.country` (EU country); **instrument type = ResidualMix** (MB) | **Inferred** (provider behavior) + **Verified (platform pattern)** |
| **IEA** | Global/regional fallback for grid and potentially fuel/energy contexts; often used as `Global` tier | `da_location.country`; *(EF year/version is selected at inventory/CM setup — not collected per activity)* | **Verified (platform)**: included as `em_efs_iea_2024` in [`calculation-methods.md`](c:\vertex-software-architecture-1\docs\architecture\measurement\ghg-normalization\reference\calculation-methods.md) examples; detailed resolver fields live in EFL |
| **Australian NGA** | AU preferred sets for multiple categories (energy, waste, etc.) | `da_location.country=AU`, year, category-specific selectors (fuel type, electricity factor type, etc.) | **Inferred** (provider behavior) + **Verified (platform pattern)** |
| **Environment Canada – NIR** | CA preferred sets for multiple categories | `da_location.country=CA`, year; possible province/region selectors depending on the set | **Inferred** (provider behavior) + **Verified (platform pattern)** |
| **US EPA EEIO** | Spend-based (EEIO) | `currency`, spend amount, sector/industry classification (e.g., NAICS) | **Inferred** (provider behavior) + **Verified (platform pattern)** |
| **Refrigerants** | `refrigerant_type` (identity) and potentially `gwp_assessment_report` | Refrigerant name/type, blend identity | **Inferred** (provider behavior) + **Verified (platform pattern)** |
| **Vendor Emission Factors** | Supplier-specific factors | Supplier-specific IDs/attributes, contract/vendor metadata | **Verified (platform pattern)** |
| **Non-Emission Source** | (no decision points; yields zero emissions / no EF) | N/A | **Verified (platform pattern)** |
| **Chunkd Cookies LLC** | Treated as org-specific provider (like vendor/supplier-specific) | Custom to the organization | **Inferred** from UI name; behavior matches “Vendor EF” pattern |

---

## Category-by-category breakdown (Level 0 taxonomy)

Below, “Decision points” lists the *platform* decision points that apply to the category (regardless of provider). “Provider routing” lists typical preferred sets by geography, consistent with the CM routing model in [`calculation-methods.md`](c:\vertex-software-architecture-1\docs\architecture\measurement\ghg-normalization\reference\calculation-methods.md).

### Stationary Combustion

- **Decision points**
  - **`fuel_combustion_lifecycle`**: TTW vs WTT vs TTW+WTT
  - **`heating_value_type`**: LHV vs HHV vs NotApplicable (activity-origin; used when energy-basis)
  - **(proposed)** `fuel_blend_profile`, `biogenic_*` (where you need finer biofuel/biogenic treatment)
- **Supplemental data**
  - **Activity attributes**: fuel type (taxonomy path), unit basis (kWh/mmBtu/L/etc), optional blend/grade
  - **Entity data assets**: `da_location.country`, reporting year/date
- **Provider routing (typical)**
  - **UK**: UK DESNZ (ex-DEFRA) preferred
  - **US**: EPAEFHub preferred (TTW); WTT requires separate upstream source (see WTT gaps)
  - **AU**: Australian NGA preferred
  - **CA**: Canada NIR preferred
  - **Global fallback**: IEA/IPCC depending on CM configuration

### Mobile Combustion

- **Decision points**
  - `fuel_combustion_lifecycle`
  - `heating_value_type` *(only when energy-basis is used)*
- **Supplemental data**
  - **Vehicle Type** (e.g., Car, Van, HGV, Bus, Rail, Aircraft)
  - **Vehicle Sub-type** (e.g., car size class; HGV weight band; rail type)
  - **Fuel type**: derived from the **activity hierarchy (EST path)**, not a free-text supplemental field
  - **Inputs shape**: distance-based vs fuel-based inputs (distance/tonne-km vs liters/kWh/etc.)
- **Provider routing (typical)**
  - **UK**: DEFRA
  - **US**: EPA EFHub (where available)
  - **Fallback**: IEA / other sets as configured

### OffSitePurchasedPower

- **Decision points**
  - **`scope2_methodology`**: Location / Market / Both
  - **`lifecycle_coverage_profile`**: StandardOnly / +WTT / +TDLoss / +WTT+TDLoss
- **Supplemental data**
  - **Geography** is already available from the **entity** (e.g., `da_location.country`) and is **not an activity field to collect**.
  - **For US location-based**: `postal_code` or `state` (entity location attributes used by the eGRID resolver)
  - **EF year/version**: selected at **inventory setup / CM configuration** (not collected per activity).
  - **Instrument type is modeled as a sub-activity** (recommended): rather than collecting `is_renewable`, model the “renewable claim / contract” as its own **activity type under an electricity category**, with sub-activities such as `ResidualMix`, `EAC` (e.g., REC/GO), `PPA`, `SupplierSpecific`, etc. That makes the instrument explicit in the activity hierarchy (EST path) and avoids overloading a single electricity activity with multiple claim semantics.
  - Other instrument metadata (registry, certificate IDs, hourly matching, etc.) can be deferred until you support supplier/certificate-specific logic.
- **Provider routing (typical)**
  - **US location-based**: eGRID
  - **US market-based**: Green-e Residuals (residual mix) and/or supplier-specific
  - **EU/EEA market-based**: AIB residual mix and/or supplier-specific
  - **Global LB fallback**: IEA

### OnSiteEnergyGeneration

> **Needs review:** This category needs deeper product/design review to confirm the sub-activity breakdown (fuel-fired generators vs renewables vs CHP), which decision points should apply to each, and what supplemental data should be collected vs inferred from the activity hierarchy.

- **Decision points**
  - Usually inherits combustion or electricity decision points based on the underlying generation type (fuel vs renewables vs CHP)
- **Supplemental data**
  - **Generation technology** and **fuel type** should be modeled as **sub-activities in the activity hierarchy (EST path)** (not supplemental fields).
  - export vs self-consumption (and any netting rules) where relevant
- **Provider routing**
  - Typically aligns with local regulatory sources (DEFRA/NGA/NIR) plus fallback sets

### Freight and Transportation

- **Decision points**
  - `transport_lifecycle_coverage`
  - `allocation_basis` (for shared logistics allocation)
- **Supplemental data**
  - transport mode
  - **Vehicle Type** (e.g., Road, Rail, Sea, Air) and **Vehicle Sub-type** (e.g., HGV vs Van; ship class) where applicable
  - distance and/or tonne-km, haul band (air)
  - **(Optional) Origin/Destination**: consider collecting origin + destination (addresses, postal codes, city/region, or lat/long) so ingestion can **derive distance** when the client doesn’t provide it.
    - Recommendation: treat O/D as **ingestion/normalization inputs** (used to compute `distance_km`), not a calculation decision point.
    - **Audit trail needed**: record the derived distance, the derivation method (e.g., “geocoded O/D + routing API”), and the source used, so results are traceable.
- **Provider routing**
  - UK: DEFRA
  - US spend-based: EPA EEIO (when activity data is insufficient)

### Business Travel

- **Decision points**
  - `transport_lifecycle_coverage`
  - `vehicle_sub_type` (`decision_point_vehicle_sub_type`) — selects within a transport mode (e.g., Sedan, IntercityBus, NationalRail, Pedestrian Passenger)
  - `cabin_class` (`decision_point_cabin_class`) — air travel only (`AveragePassenger`, `Economy`, `Business`, `PremiumEconomy`, `FirstClass`)
  - `haul_length` (`decision_point_haul_length`) — air travel only (`ShortHaul`, `MediumHaul`, `LongHaul`)
  - `radiative_forcing` (`decision_point_radiative_forcing`) — air travel only
  - (proposed) `aviation_radiative_forcing_profile`
- **Supplemental data**
  - **Transport mode** is modeled as Level 1 in the **activity hierarchy (EST path)** (e.g., `BusinessTravel_Air`, `BusinessTravel_Rail`, `BusinessTravel_Bus`, `BusinessTravel_Automobile`, `BusinessTravel_Ferry`, `BusinessTravel_Hotel`). EST stops at this level.
  - **Fuel type**: derived from the **activity hierarchy (EST path)** where applicable (e.g., automobile travel by diesel vs petrol; or fuel-based variants).
  - **(Optional) Origin/Destination**: for travel modes where distance isn’t provided, O/D can be used during ingestion to estimate distance (and haul band for air).
    - **Audit trail needed**: store the derived distance + method/source.

### Employee Commuting

- **Decision points**
  - `transport_lifecycle_coverage` *(if you include upstream fuel for commute transport)*
  - `vehicle_sub_type` (`decision_point_vehicle_sub_type`) — selects within a transport mode (e.g., Sedan, LocalBus, Subway, Bicycle, Walking)
  - `cabin_class` (`decision_point_cabin_class`) — air travel only (`AveragePassenger`, `Economy`, `Business`, `PremiumEconomy`, `FirstClass`)
  - `haul_length` (`decision_point_haul_length`) — air travel only (`ShortHaul`, `MediumHaul`, `LongHaul`)
  - `homeworking` (`decision_point_homeworking`) — homeworking sub-type (`OfficeEquipment`, `Heating`, `Combined`); applies only to `EmployeeCommuting_Homeworking` EST
- **Supplemental data**
  - **Transport mode** is modeled as Level 1 in the **activity hierarchy (EST path)** (e.g., `EmployeeCommuting_Automobile`, `EmployeeCommuting_Bus`, `EmployeeCommuting_Rail`, `EmployeeCommuting_HumanPowered`, `EmployeeCommuting_Homeworking`). EST stops at this level.
  - **Fuel type**: for a **distance-based commuting model**, treat fuel type as **supplemental (activity-origin) input** rather than something encoded in the activity hierarchy. (Example: `Automobile` + `fuel_type=Petrol|Diesel|BEV`.)
  - **Commuting “supplemental data” (aggregated inputs)** (often used when you *don’t* have trip-level data):
    - `average_distance`
    - `days_in_office_per_week`
    - `number_of_weeks`
    - `number_of_employees`
  - **(Optional) Origin/Destination**: if you want to estimate commute distance rather than collect `average_distance`, O/D (e.g., home postal code + worksite location) can be ingested to derive distance.
    - **Audit trail needed**: store the derived distance + method/source, and any aggregation assumptions (e.g., “average per-employee commute distance”).

### Waste

- **Decision points**
  - `disposal_route` *(aka `waste_treatment_pathway`; requires value normalization; see waste gap note in EF-selection rules doc)*
  - `allocation_basis` (when allocating)
- **Supplemental data**
  - **Material** is modeled as a **sub-activity in the activity hierarchy (EST path)**.
  - **Disposal route** is a **decision point** (`decision_point_disposal_route`) and is not modeled in the EST path.
  - **treatment_method**: the treatment technology/method used within a disposal route (e.g., wastewater treatment technology, incineration type, AD configuration) when the EF set differentiates by method.
  - **treatment_rounds**: number of treatment steps/rounds applied (or a simplified proxy for multi-stage handling) when needed for calculations and auditability.
  - potential facility/process attributes
  - **hazardous_flag**: whether the waste is hazardous (Yes/No). This can affect which EF rows/sets apply and may drive different regulatory treatments, but it is not necessarily a calculation “fork” unless you explicitly model it as one.

### Refrigerants and Fugitive Gases

- **Decision points**
  - `refrigerant_type`
  - `quantity_derivation_method` *(quantity logic)*
- **Supplemental data**
  - refrigerant identity, blend composition (when applicable), GWP version selection (platform-level setting)

---

## EF set routing rules (how to configure, in platform terms)

Routing is configured at the **Calculation Method** level via:

- **Matching rules** (when the CM applies): scope/category/approach/methodology/EST + CriteriaJson on **entity data assets**
- **EF selection rules** (which EF sets are viable): evaluated per lifecycle stage, using `CriteriaJson` (most commonly geography) and tiering (**Preferred / Regional / Global**)
- **Cross-source selection**: the Hub calls EFL resolve for each viable set, then compares specificity scores and applies override rules.

Concrete examples are in:

- [`calculation-methods.md`](c:\vertex-software-architecture-1\docs\architecture\measurement\ghg-normalization\reference\calculation-methods.md) (e.g., UK→DEFRA, US→eGRID, Global→IEA)
- [`emission-factor-library.md`](c:\vertex-software-architecture-1\docs\architecture\measurement\ghg-normalization\reference\emission-factor-library.md) (resolver-field discovery and scoring)

### Recommended routing tiers by geography (baseline)

| Geography | Preferred tier | Regional tier | Global tier |
|---|---|---|---|
| UK | UK DESNZ (ex-DEFRA) | (optional) IEA | IPCC / IEA |
| US | EPAEFHub (combustion), eGRID (LB electricity) | (optional) IEA | IPCC / IEA |
| EU | (country-specific where available) | IEA + AIB (MB electricity) | IPCC / IEA |
| AU | Australian NGA | IEA | IPCC / IEA |
| CA | Environment Canada NIR | IEA | IPCC / IEA |

### Concrete configuration patterns (platform configuration)

These examples use the platform’s **Calculation Method EF selection rule** shape from [`calculation-methods.md`](c:\vertex-software-architecture-1\docs\architecture\measurement\ghg-normalization\reference\calculation-methods.md).

Notes:

- **`criteriaJson` evaluates against entity data assets** (most commonly `da_location.ef_daf_country`).
- **IDs vary by environment**; where a set ID is not documented in this repo, this document uses a **placeholder** and you should replace it with the real `EmissionFactorSetId` from EFL.

#### Stationary Combustion (Fuel-based) — geography routing

```json
{
  "emissionFactorSetId": "em_efs_defra_fuels_2025",
  "priority": 100,
  "criteriaJson": "[{\"dataAssetId\":\"da_location\",\"fieldConditions\":[{\"dataAssetFieldId\":\"ef_daf_country\",\"operator\":\"eq\",\"value\":\"GB\"}]}]",
  "tier": "Preferred"
}
```

```json
{
  "emissionFactorSetId": "em_efs_epa_efhub_2025_stationary_fuels",
  "priority": 100,
  "criteriaJson": "[{\"dataAssetId\":\"da_location\",\"fieldConditions\":[{\"dataAssetFieldId\":\"ef_daf_country\",\"operator\":\"eq\",\"value\":\"US\"}]}]",
  "tier": "Preferred"
}
```

```json
{
  "emissionFactorSetId": "em_efs_iea_2024",
  "priority": 50,
  "tier": "Global",
  "isDefault": true
}
```

#### Purchased Electricity (Location-based) — geography + resolver fields

Matching rule uses `methodology: "Location"` (a first-class CM matching column).
EF set routing example (UK → DEFRA grid, US → eGRID, fallback → IEA) is shown in [`calculation-methods.md`](c:\vertex-software-architecture-1\docs\architecture\measurement\ghg-normalization\reference\calculation-methods.md).

```json
{
  "emissionFactorSetId": "em_efs_egrid_2024",
  "priority": 100,
  "criteriaJson": "[{\"dataAssetId\":\"da_location\",\"fieldConditions\":[{\"dataAssetFieldId\":\"ef_daf_country\",\"operator\":\"eq\",\"value\":\"US\"}]}]",
  "tier": "Preferred"
}
```

**Supplemental field requirement (eGRID):** EFL resolver field discovery calls out that eGRID needs `postal_code` or `state` in `da_location` to map to a subregion (see [`emission-factor-library.md`](c:\vertex-software-architecture-1\docs\architecture\measurement\ghg-normalization\reference\emission-factor-library.md)).

#### Purchased Electricity (Market-based) — residual mix routing

Matching rule uses `methodology: "Market"`. EF set routing is then primarily geography + **instrument type**. If instrument type is modeled as a **sub-activity** in the EST hierarchy, you can route by EST node rather than by an additional boolean field.

```json
{
  "emissionFactorSetId": "em_efs_green_e_residual_mix_2024",
  "priority": 100,
  "criteriaJson": "[{\"dataAssetId\":\"da_location\",\"fieldConditions\":[{\"dataAssetFieldId\":\"ef_daf_country\",\"operator\":\"eq\",\"value\":\"US\"}]}]",
  "tier": "Preferred"
}
```

```json
{
  "emissionFactorSetId": "em_efs_aib_residual_mix_2024",
  "priority": 100,
  "criteriaJson": "[{\"dataAssetId\":\"da_location\",\"fieldConditions\":[{\"dataAssetFieldId\":\"ef_daf_country\",\"operator\":\"in\",\"values\":[\"DE\",\"FR\",\"IT\",\"ES\",\"NL\",\"BE\",\"AT\",\"PL\",\"SE\",\"DK\"]}]}]",
  "tier": "Preferred"
}
```

If you introduce `scope2_market_instrument_type`, you typically model it as either:

- an **activity-origin attribute** used by EFL resolvers (preferred for auditability), or
- a split of Market-based sets into separate set IDs (residual mix vs supplier-specific) and let **resolver fields** drive required data collection.

---

## WTT gaps (where you will need additional data or explicit design choices)

The platform design expects lifecycle staging to be explicit (select **one EF per stage**), and therefore any region/provider that does not provide WTT (upstream) components creates a gap.

### Quick stage-coverage view (by provider)

This is a **stage availability** view, not a statement about scope/category (scope assignment can still map stages to different scopes/categories per [`scope-assignment.md`](c:\vertex-software-architecture-1\docs\architecture\measurement\ghg-normalization\reference\scope-assignment.md)).

| Provider | Combustion_TTW (fuels) | Upstream_WTT (fuels) | Electricity_Generation (S2) | Electricity_TDLoss (S3.3) |
|---|---:|---:|---:|---:|
| UK DESNZ (ex-DEFRA) | Yes | Yes | Yes (UK grid factors) | Yes (where modeled) |
| EPAEFHub | Yes | No (in stationary combustion mapping output) | (separate EPA electricity tables may exist) | (separate) |
| US eGRID | No | No | Yes | Loss % exists (used for T&D loss modeling) |
| Green-e Residuals | No | No | Yes (MB residual mix) | No |
| AIB EU Residual Mixes | No | No | Yes (MB residual mix) | No |
| IEA | (varies by set) | (varies) | Yes | (varies) |
| Australian NGA | Yes | (confirm per EFL set) | Yes | (confirm per EFL set) |
| Environment Canada NIR | Yes | (confirm per EFL set) | Yes | (confirm per EFL set) |

### 1) US fuels WTT (common gap)

- **Observed in workspace**: EPAEFHub stationary combustion mapping output is **TTW** only (see `decision_point_fuel_combustion_lifecycle=TTW` in the output file).
- **Impact**: If `fuel_combustion_lifecycle = TTW+WTT`, you need a WTT EF set for US fuels.
- **Recommended options**
  - **Option A (short-term, pragmatic)**: Use DEFRA WTT as a global fallback for WTT components when no US WTT set exists (flagged as lower specificity).
  - **Option B (more defensible, US-specific)**: add a US WTT provider (e.g., a GREET-based upstream set) to EFL and route WTT stage to it for `country=US`.
  - **Option C (policy-driven)**: restrict `fuel_combustion_lifecycle` defaults by geography/provider (e.g., US default TTW only) and require explicit override to include WTT.

**Configuration implication:** if a CM expands to include a `WTT` lifecycle stage, you must ensure there is at least one viable EF set for that stage, or the Hub will either:

- fall back to global tiers (if configured), or
- skip/flag the stage (depending on implementation policy).

Example EF selection rule (placeholder set id) for a US WTT set:

```json
{
  "emissionFactorSetId": "em_efs_us_upstream_wtt_fuels_2024",
  "priority": 100,
  "criteriaJson": "[{\"dataAssetId\":\"da_location\",\"fieldConditions\":[{\"dataAssetFieldId\":\"ef_daf_country\",\"operator\":\"eq\",\"value\":\"US\"}]}]",
  "tier": "Preferred"
}
```

### 2) AU and CA WTT (varies by provider)

- **Australia NGA**: often includes scope 3 / upstream components; confirm per the actual NGA EF set resolver fields in EFL.
- **Canada NIR**: typically focuses on national inventory and may not include upstream fuel lifecycle as a separately routable WTT EF set; confirm per EFL.

### 3) Market-based Scope 2 outside US/EU

- You have explicit market-based residual mix sources for **US (Green-e)** and **EU (AIB)**.
- For other regions, you will likely need:
  - supplier-specific / contractual instrument sets, and
  - a decision point / attribute for **market instrument type** (proposed `scope2_market_instrument_type`) to keep routing auditable.

---

## Supplemental data → platform “data asset” mapping (practical)

### Entity data assets (already standardized)

From [`scope-assignment.md`](c:\vertex-software-architecture-1\docs\architecture\measurement\ghg-normalization\reference\scope-assignment.md):

- `da_location.ef_daf_country` (Value): `"GB"`, `"US"`, `"FR"`, …
- `da_entity_ownership.ef_daf_ownership_model` (Option): owned/leased/franchised/etc.
- `da_entity_control.ef_daf_is_controlled` (Value): `"true"` / `"false"`
- `da_entity_consolidation.ef_daf_consolidation_approach` (Option): operational/financial/equity_share

From [`emission-factor-library.md`](c:\vertex-software-architecture-1\docs\architecture\measurement\ghg-normalization\reference\emission-factor-library.md):

- For **eGRID**, `da_location` also includes **`postal_code`** (optional) and/or **`state`** (optional) to map to subregions.

### Decision point value origins (so we collect data in the right place)

From [`decision-points.md`](c:\vertex-software-architecture-1\docs\architecture\measurement\ghg-normalization\reference\decision-points.md):

| Decision point | Where the value comes from (typical) | Collection implication |
|---|---|---|
| `scope2_methodology` | **CM matching rule** (`MatchingRule.Methodology`) and/or CM ActivityType decisionPointValuesJson | Configurable in CM; can be overridden at inventory level |
| `fuel_combustion_lifecycle` | **CM config** (and can be overridden at inventory) | Decide whether to require WTT stage + configure WTT EF sets |
| `lifecycle_coverage_profile` | **CM config** (and can be overridden at inventory) | Drives additional required stages (WTT/TDLoss) |
| `heating_value_type` | **Activity-origin** | Needs to be captured on activity record when energy-basis is used |
| `disposal_route` *(aka `waste_treatment_pathway`)* | **Activity-origin** | Prefer modeling via **activity hierarchy (EST path)** rather than a separate supplemental field; only capture a field if you support “generic waste” activities that need routing without a taxonomy leaf. |
| `refrigerant_type` | **Activity-origin** | Needs to be captured on activity record |

### Confirmed activity-attribute data assets (already used in EFL field discovery)

`technical.md` includes a resolver-field discovery response showing `da_fuel` as a data asset for activity attributes:

- `da_fuel.fuel_type` (Option, required for some sets)

**Note:** in this repo’s taxonomy work, “fuel type” is primarily represented by the **activity hierarchy (EST path)** (e.g., `StationaryCombustion > Coal > Anthracite`). The `da_fuel.fuel_type` field in resolver discovery is best treated as the *EFL-facing selector* that the Hub can populate from the resolved EST node (rather than a separate user-entered supplemental field).

See [`technical.md`](c:\vertex-software-architecture-1\docs\architecture\measurement\ghg-normalization\reference\technical.md) (resolver fields discovery example).

### Activity-origin attributes (often passed via `dataAssets[]` only when a resolver needs them)

Per [`decision-points.md`](c:\vertex-software-architecture-1\docs\architecture\measurement\ghg-normalization\reference\decision-points.md), many decision points are **activity-origin** (their values come from the activity record). Practically:

- **Fuel/energy attributes** (e.g., fuel type, HVT)
- **Transport attributes** (haul, cabin class, vehicle class)
- **Waste attributes** (material, disposal route)
- **Refrigerant identity**

Because EFL supports resolver-field discovery, the Hub can send only the fields required by the selected EF set (minimizing coupling).

### Suggested data-asset grouping for supplemental fields (to make provider mapping consistent)

Only `da_location` and `da_fuel` are explicitly shown in the referenced architecture docs; the remaining `da_*` groupings below are **recommended conventions** to keep provider resolver field discovery consistent and auditable.

| Supplemental field | Suggested dataAssetId | Typical field name | Source of value |
|---|---|---|---|
| Country | `da_location` | `country` | **Entity** (data asset) |
| State | `da_location` | `state` | **Entity** (data asset) |
| Postal code | `da_location` | `postal_code` | **Entity** (data asset) |
| Fuel type | *(none — use EST path)* | *(none)* | **Activity hierarchy (EST path)** |
| Heating value type | `da_fuel` | `heating_value_type` | **Activity** (decision point value) |
| Fuel blend profile | `da_fuel` | `fuel_blend_profile` | **Activity** (attribute) |
| Waste material | *(none — use EST path)* | *(none)* | **Activity hierarchy (EST path)** |
| Disposal route | `da_waste` | `disposal_route` | **Activity** (decision point value) |
| Waste treatment method | `da_waste` | `treatment_method` | **Activity** (attribute) |
| Waste treatment rounds | `da_waste` | `treatment_rounds` | **Activity** (attribute) |
| Transport mode | `da_transport` | `transport_mode` | **Activity** (attribute) |
| Vehicle type | `da_transport` | `vehicle_type` | **Activity** (attribute) |
| Vehicle sub-type | `da_transport` | `vehicle_sub_type` | **Activity** (attribute) |
| Haul length | `da_transport` | `haul_length` | **Activity** (attribute) |
| Cabin class | `da_transport` | `cabin_class` | **Activity** (attribute) |
| Radiative forcing flag | `da_transport` | `radiative_forcing` | **Activity** (attribute/decision point) |
| Refrigerant type | `da_refrigerant` | `refrigerant_type` | **Activity** (decision point value) |
| Spend amount + currency | `da_spend` | `amount`, `currency` | **Activity** (attribute) |
| Sector/industry code | `da_spend` | `industry_code` | **Activity** (attribute) |

### Provider → data asset field map (draft, to drive implementation)

This table answers “what do we need to collect to resolve a high-specificity factor from this provider?” using the platform’s `dataAssets[]` model. It is a **draft** until validated against live EFL `GET /resolvers/fields` responses.

| Provider | Entity data assets (typical) | Activity data assets / attributes (typical) | Notes |
|---|---|---|---|
| **UK DESNZ (ex-DEFRA)** | `da_location.country` | **Fuel type from activity hierarchy (EST path)**; `da_transport.vehicle_type` + `da_transport.vehicle_sub_type`; `da_transport.*` (haul/cabin/RF); **waste material from activity hierarchy (EST path)**; `da_waste.disposal_route`; `da_refrigerant.refrigerant_type` | DEFRA is broad (fuels, travel, waste, etc.); mapped output in workspace shows Vehicle Type + Vehicle Sub-type explicitly. |
| **EPAEFHub** | `da_location.country=US` | **Fuel type from activity hierarchy (EST path)**; `da_fuel.heating_value_type=HHV` *(for energy-basis factors)* | Workspace output confirms HHV + TTW tagging for stationary combustion mapping output. |
| **US eGRID** | `da_location.country=US`; `da_location.postal_code` *(preferred)* or `da_location.state` | electricity quantity/UoM/date | Resolver-field discovery explicitly calls out `postal_code`/`state` for subregion mapping. |
| **Green-e Residuals** | `da_location.country=US`; (likely) `postal_code` or `state` | electricity quantity/UoM/date; **instrument type implied by sub-activity (ResidualMix)** | Typically aligned to eGRID subregions; confirm exact binding via EFL field discovery. |
| **AIB EU Residual Mixes** | `da_location.country` (EU/EEA) | electricity quantity/UoM/date; **instrument type implied by sub-activity (ResidualMix)** | Residual mix is country-specific; confirm whether any “market boundary” attributes exist in EFL. |
| **IEA** | `da_location.country` | electricity/heat selector + activity date | IEA sets are often used as global fallback; exact fields depend on how the set is modeled in EFL. |
| **Australian NGA** | `da_location.country=AU` | category-specific selectors (fuel type, electricity factor type, etc.) + year | Confirm WTT/TDLoss components per the modeled NGA EF set(s) in EFL. |
| **Environment Canada NIR** | `da_location.country=CA` | category-specific selectors + year | Confirm whether province/territory routing is needed in EFL. |
| **US EPA EEIO** | (optional) `da_location.country` | `da_spend.amount`; `da_spend.currency`; `da_spend.industry_code` | Spend-based fallback; depends heavily on sector classification availability. |
| **Refrigerants** | (none required) | `da_refrigerant.refrigerant_type`; blend composition if applicable | `gwp_assessment_report` is typically inventory/CM config (AR6/AR5) and affects conversion/reporting. |
| **Vendor Emission Factors** | (varies) | Supplier identifiers + product/service identifiers + year | Typically used when you have supplier-specific factors available. |
| **Non-Emission Source** | none | none | Used when activity should yield zero emissions / no EF resolution. |
| **Chunkd Cookies LLC** | (org-scoped) | (org-scoped) | Treat as a custom/vendor set; fields depend on how it’s modeled in EFL. |

### Provider-specific “minimum useful field sets” (for mapping work)

These are the minimal field bundles to ensure each provider can resolve a high-specificity factor (subject to EFL’s resolver configuration):

- **DEFRA**
  - **Entity**: `da_location.country` (GB vs Global routing)
  - **Activity attributes**: `Lifecycle` (TTW/WTT), transport/waste selectors (haul/class/material/pathway), RF (air)
- **EPAEFHub**
  - **Entity**: `da_location.country=US` (routing)
  - **Activity attributes**: fuel type; `heating_value_type=HHV` (for energy-basis rows); unit basis
- **eGRID**
  - **Entity**: `da_location.country=US`, plus `postal_code` or `state`
  - **Activity attributes**: electricity quantity and UoM; activity date *(EF year/version selected at inventory setup)*
- **Green-e Residuals**
  - **Entity**: US region/subregion (likely same as eGRID mapping)
  - **Activity attributes**: electricity quantity and UoM; activity date *(EF year/version selected at inventory setup)*; instrument type = ResidualMix
- **AIB residual mix**
  - **Entity**: `da_location.country` (EU country)
  - **Activity attributes**: electricity quantity and UoM; activity date *(EF year/version selected at inventory setup)*; instrument type = ResidualMix
- **IEA**
  - **Entity**: `da_location.country`
  - **Activity attributes**: electricity vs heat selection (per EFL set design) + activity date *(EF year/version selected at inventory setup)*
- **EPA EEIO**
  - **Entity**: `da_location.country=US` (if applicable for set)
  - **Activity attributes**: spend amount + currency; sector classification
- **Refrigerants**
  - **Activity attributes**: `refrigerant_type`, quantity derivation method (for quantity), GWP version (inventory-level setting)

---

## What’s next (actionable)

If you want this to become “implementation-ready” for the EFL resolver-field layer, the next concrete artifact is a **provider × resolver-fields table** (pulled from live EFL `GET /resolvers/fields` responses), which would replace all inferred field bundles above with exact required/optional fields per EF set version.

---

## Consolidated supplemental data points (non-activity)

This table consolidates **supplemental data points** mentioned in this document and **excludes activities / activity-hierarchy (EST path) selections** (e.g., “fuel type from the activity hierarchy”, “waste material as sub-activity”, “instrument type as sub-activity”).

| Activity category | Supplemental data point | Accepted values | Description |
|---|---|---|---|
| **Cross-cutting (all categories)** | **Country** (`da_location.ef_daf_country` / `da_location.country`) | ISO country code strings (examples: `GB`, `US`, `FR`, …) | Entity location attribute used for EF-set routing/resolution geography. |
| **Cross-cutting (all categories)** | **State** (`da_location.state`) | String (typically US state/territory code); optional | Optional entity location attribute used (notably for **US eGRID**) when postal code is not provided. |
| **Cross-cutting (all categories)** | **Postal code** (`da_location.postal_code`) | String; optional | Optional entity location attribute used (notably for **US eGRID**) to map to electricity subregions. |
| **Cross-cutting (all categories)** | **Reporting year / activity date** | Year or date (format not specified here) | Used for selecting the applicable factor year/version (often chosen at inventory/CM setup rather than per-activity, but still part of the overall “context”). |
| **Cross-cutting (entity / org structure)** | **Ownership model** (`da_entity_ownership.ef_daf_ownership_model`) | Options like `owned`, `leased`, `franchised`, etc. | Entity attribute used for scope assignment / categorization logic. |
| **Cross-cutting (entity / org structure)** | **Is controlled** (`da_entity_control.ef_daf_is_controlled`) | `"true"` / `"false"` | Entity attribute used for scope assignment / consolidation logic. |
| **Cross-cutting (entity / org structure)** | **Consolidation approach** (`da_entity_consolidation.ef_daf_consolidation_approach`) | Options: `operational`, `financial`, `equity_share` | Entity attribute used for consolidation and reporting rules. |
| **Stationary Combustion** | **Unit basis / quantity UoM** | Examples: `kWh`, `mmBtu`, `L`, etc. (provider/set-specific) | The unit basis the EF is expressed against; required to resolve/apply the correct factor row. |
| **Stationary Combustion** | **Heating value type** (`da_fuel.heating_value_type`) | `LHV`, `HHV`, `NotApplicable` | Activity-origin value used when an energy-basis is involved; helps select/score the correct EF basis. |
| **Stationary Combustion** | **Fuel blend profile** (`da_fuel.fuel_blend_profile`) | Examples: `B5`, `B20`, `E10`, `E85`, `CustomFraction` | Captures blended fuel mix assumptions needed for correct EF selection/calculation. |
| **Stationary Combustion** | **Biogenic feedstock origin** | `ResidueWaste`, `DedicatedCrop`, `ForestBiomass`, `Manure`, `Unknown` | Biogenic characterization used for comparability/auditability where biofuels/biogenic accounting matters. |
| **Stationary Combustion** | **Biogenic carbon reporting profile** | `ReportSeparately`, `IncludeInCO2e`, `ExcludeBiogenicCO2` | Determines how biogenic CO₂ is handled in reporting/calculation variants. |
| **Mobile Combustion** | **Vehicle type** | Examples: `Car`, `Van`, `HGV`, `Bus`, `Rail`, `Aircraft` | Selector used by some EF sets (e.g., DEFRA-style differentiation) to choose the right factor. |
| **Mobile Combustion** | **Vehicle sub-type** | Provider/set-specific (examples: car size class; HGV weight band; rail type) | Additional selector for finer-grained factor resolution within a vehicle type. |
| **Freight and Transportation** | **Transport mode** (`da_transport.transport_mode`) | Not enumerated here (examples implied: `Road`, `Rail`, `Sea`, `Air`) | High-level mode used to route/select appropriate transport factors. |
| **Freight and Transportation** | **Vehicle type** (`da_transport.vehicle_type`) | Provider/set-specific | Used where factors differentiate within a mode (e.g., road vehicle class). |
| **Freight and Transportation** | **Vehicle sub-type** (`da_transport.vehicle_sub_type`) | Provider/set-specific | Used for additional differentiation (e.g., ship class, van vs HGV). |
| **Freight and Transportation** | **Haul length** (`da_transport.haul_length`) | Provider/set-specific haul bands (not enumerated here) | Used by sets that vary factors by haul band (especially air-freight/travel style sets). |
| **Freight and Transportation** | **Distance** | Number (units not fixed here; typically km/mi) | Used for distance-based transport calculations; may be provided or derived. |
| **Freight and Transportation** | **Tonne-km** | Number | Used when activity is captured as mass-distance (freight work) instead of simple distance. |
| **Freight and Transportation** | **Origin** | Address-like / location descriptor (examples: address, postal code, city/region, lat/long) | Optional ingestion input to derive distance when distance is not provided. |
| **Freight and Transportation** | **Destination** | Address-like / location descriptor (examples: address, postal code, city/region, lat/long) | Optional ingestion input to derive distance when distance is not provided. |
| **Freight and Transportation** | **Distance derivation method (audit)** | Free-text / enum (example: “geocoded O/D + routing API”) | Recommended audit trail field describing how a derived distance was computed. |
| **Business Travel** | **Vehicle sub-type** (`decision_point_vehicle_sub_type` / `da_transport.vehicle_sub_type`) | See `TEMPLATE_STANDARDS.md` (e.g., `Sedan`, `IntercityBus`, `NationalRail`, `Pedestrian Passenger`) | Decision point: selector within a transport mode; not encoded in the EST path beyond Level 1. |
| **Business Travel** | **Cabin class** (`decision_point_cabin_class` / `da_transport.cabin_class`) | `AveragePassenger`, `Economy`, `Business`, `PremiumEconomy`, `FirstClass` (see `TEMPLATE_STANDARDS.md`) | Decision point for air travel only. |
| **Business Travel** | **Haul length** (`decision_point_haul_length` / `da_transport.haul_length`) | `ShortHaul`, `MediumHaul`, `LongHaul` (see `TEMPLATE_STANDARDS.md`) | Decision point for air travel only. |
| **Business Travel** | **Radiative forcing** (`decision_point_radiative_forcing` / `da_transport.radiative_forcing`) | Either a flag, or a profile such as `None`, `DEFRA_Uplift`, `CustomMultiplier` | Captures whether/how aviation non-CO₂ uplift is applied (set/policy dependent). |
| **Business Travel** | **Origin** | Address-like / location descriptor | Optional ingestion input to derive distance (and sometimes haul band). |
| **Business Travel** | **Destination** | Address-like / location descriptor | Optional ingestion input to derive distance (and sometimes haul band). |
| **Employee Commuting** | **Vehicle sub-type** (`decision_point_vehicle_sub_type` / `da_transport.vehicle_sub_type`) | See `TEMPLATE_STANDARDS.md` (e.g., `Sedan`, `LocalBus`, `Subway`, `Bicycle`, `Walking`) | Decision point: selector within a transport mode; not encoded in the EST path beyond Level 1. |
| **Employee Commuting** | **Cabin class** (`decision_point_cabin_class` / `da_transport.cabin_class`) | `AveragePassenger`, `Economy`, `Business`, `PremiumEconomy`, `FirstClass` (see `TEMPLATE_STANDARDS.md`) | Decision point for air travel only. |
| **Employee Commuting** | **Haul length** (`decision_point_haul_length` / `da_transport.haul_length`) | `ShortHaul`, `MediumHaul`, `LongHaul` (see `TEMPLATE_STANDARDS.md`) | Decision point for air travel only. |
| **Employee Commuting** | **Homeworking type** (`decision_point_homeworking`) | `OfficeEquipment`, `Heating`, `Combined` | Decision point for `EmployeeCommuting_Homeworking` EST rows only. |
| **Employee Commuting** | **Fuel type (commuting distance model)** | Example set: `Petrol`, `Diesel`, `BEV` | When commuting is distance-based and vehicle fuel isn’t encoded in the activity type, fuel is treated as an activity-origin supplemental selector. |
| **Employee Commuting** | **Average distance** | Number | Aggregated commuting input when trip-level data isn’t available. |
| **Employee Commuting** | **Days in office per week** | Number | Aggregated commuting input used to scale annualized commuting. |
| **Employee Commuting** | **Number of weeks** | Number | Aggregated commuting input used to scale annualized commuting. |
| **Employee Commuting** | **Number of employees** | Number | Aggregated commuting input used to scale totals from per-employee assumptions. |
| **Employee Commuting** | **Origin** | Address-like / location descriptor | Optional ingestion input if you derive commute distance instead of collecting average distance. |
| **Employee Commuting** | **Destination** | Address-like / location descriptor | Optional ingestion input if you derive commute distance instead of collecting average distance. |
| **Waste** | **Treatment method** (`da_waste.treatment_method`) | Provider/set-specific | Treatment technology/method within a disposal route, used when EF sets differentiate by method. |
| **Waste** | **Treatment rounds** (`da_waste.treatment_rounds`) | Integer | Number of treatment steps/rounds (or proxy) used for calculation/auditability when multi-stage handling matters. |
| **Waste** | **Hazardous flag** | `Yes`/`No` (or boolean) | Indicates whether waste is hazardous; can affect which EF rows/sets apply. |
| **Refrigerants and Fugitive Gases** | **Refrigerant type** (`da_refrigerant.refrigerant_type`) | Refrigerant IDs (set/catalog-defined) | Refrigerant identity used to select the correct GWP/factor row. |
| **Refrigerants and Fugitive Gases** | **Blend composition** | Provider/set-specific structure | Used when refrigerant is a blend and composition affects the factor/GWP. |
| **Refrigerants and Fugitive Gases** | **GWP assessment report** | Inventory/platform-level setting (not enumerated here) | Governs which GWP version is used for conversion/reporting; treated as a platform-level selection. |
| **Refrigerants and Fugitive Gases** | **Quantity derivation method** | `DirectLeak`, `RechargeProxy`, `InventoryBalance` | How refrigerant quantity is derived (affects quantity modeling rather than EF viability). |
| **OffSitePurchasedPower** | **US subregion selector (postal_code/state)** | `postal_code` or `state` (both optional; at least one needed for best mapping) | For **US location-based electricity**, eGRID resolution needs postal code or state to map to a subregion. |
| **OnSiteEnergyGeneration** | **Export vs self-consumption** | Not enumerated here | Used where export/self-consumption (and netting rules) change how generation is accounted for. |
| **Spend-based (EEIO-style)** | **Spend amount** (`da_spend.amount`) | Number | Monetary activity value used in spend-based factor application. |
| **Spend-based (EEIO-style)** | **Currency** (`da_spend.currency`) | ISO 4217 currency code (implied) | Currency context for spend-based calculations. |
| **Spend-based (EEIO-style)** | **Industry/Sector code** (`da_spend.industry_code`) | Classification code system (example: NAICS) | Maps spend to an EEIO sector/industry for factor selection. |

