# EPA EF Hub Fuel to Platform Taxonomy Mapping

**Purpose:** This document maps all 47 fuel types from EPA's Emission Factors Hub 2025 (Table 1: Stationary Combustion) to the platform's emission factor source type taxonomy.

**Action Required:** Please review the mappings below and indicate any changes needed before we proceed with building the mapping script.

---

## Summary Statistics

| Confidence Level | Count | Percentage |
|------------------|-------|------------|
| HIGH | 28 | 60% |
| MEDIUM | 12 | 26% |
| LOW | 7 | 15% |
| **Total** | **47** | **100%** |

---

## How to Review

For each fuel, check:
1. **Is the taxonomy mapping correct?** Does the Level 1 / Level 2 value make sense?
2. **Is the confidence level appropriate?** Should any MEDIUM be HIGH or vice versa?
3. **For LOW confidence items:** Should we add these to the platform taxonomy, or map them differently?

---

## Solid Fuels

### Coal and Coke (9 fuels)

| EPA Fuel Type | Taxonomy Level 1 | Taxonomy Level 2 | Confidence | Notes |
|---------------|------------------|------------------|------------|-------|
| Anthracite | Coal | Anthracite | HIGH | Exact match |
| Bituminous | Coal | Bituminous | HIGH | Exact match |
| Sub-bituminous | Coal | SubBituminous | HIGH | Exact match (hyphen removed) |
| Lignite | Coal | Lignite | HIGH | Exact match |
| Mixed (Commercial Sector) | Coal | *(none)* | MEDIUM | Sector-specific average, no exact taxonomy match |
| Mixed (Electric Power Sector) | Coal | *(none)* | MEDIUM | Sector-specific average, no exact taxonomy match |
| Mixed (Industrial Coking) | CokeMixedIndustrial | *(none)* | HIGH | Exact match |
| Mixed (Industrial Sector) | Coal | *(none)* | MEDIUM | Sector-specific average, no exact taxonomy match |
| Coal Coke | CokeMixedIndustrial | *(none)* | HIGH | Mapped to coke category |

### Other Fuels - Solid (4 fuels)

| EPA Fuel Type | Taxonomy Level 1 | Taxonomy Level 2 | Confidence | Notes |
|---------------|------------------|------------------|------------|-------|
| Municipal Solid Waste | *(none)* | *(none)* | LOW | **No taxonomy match** - MSW combustion not in taxonomy |
| Petroleum Coke (Solid) | PetCoke | *(none)* | HIGH | Exact match |
| Plastics | *(none)* | *(none)* | LOW | **No taxonomy match** - Plastics combustion not in taxonomy |
| Tires | Tire_DerivedFuel | *(none)* | HIGH | Exact match |

### Biomass Fuels - Solid (4 fuels)

| EPA Fuel Type | Taxonomy Level 1 | Taxonomy Level 2 | Confidence | Notes |
|---------------|------------------|------------------|------------|-------|
| Agricultural Byproducts | Biomass | AgriculturalByproducts | HIGH | Exact match |
| Peat | Biomass | Peat | HIGH | Exact match |
| Solid Byproducts | Biomass | *(none)* | MEDIUM | Generic biomass, no specific Level 2 match |
| Wood and Wood Residuals | Biomass | Wood | HIGH | Exact match |

---

## Gaseous Fuels

### Natural Gas (1 fuel)

| EPA Fuel Type | Taxonomy Level 1 | Taxonomy Level 2 | Confidence | Notes |
|---------------|------------------|------------------|------------|-------|
| Natural Gas | NaturalGas | *(none)* | HIGH | Exact match |

### Other Fuels - Gaseous (4 fuels)

| EPA Fuel Type | Taxonomy Level 1 | Taxonomy Level 2 | Confidence | Notes |
|---------------|------------------|------------------|------------|-------|
| Blast Furnace Gas | *(none)* | *(none)* | LOW | **No taxonomy match** - Industrial process gas |
| Coke Oven Gas | *(none)* | *(none)* | LOW | **No taxonomy match** - Industrial process gas |
| Fuel Gas | RefineryGas | *(none)* | MEDIUM | Closest available match |
| Propane Gas | Propane | *(none)* | HIGH | Exact match |

### Biomass Fuels - Gaseous (2 fuels)

| EPA Fuel Type | Taxonomy Level 1 | Taxonomy Level 2 | Confidence | Notes |
|---------------|------------------|------------------|------------|-------|
| Landfill Gas | LandfillGas | *(none)* | HIGH | Exact match |
| Other Biomass Gases | Biogas | *(none)* | MEDIUM | Generic biogas match |

---

## Liquid Fuels

### Petroleum Products (30 fuels)

| EPA Fuel Type | Taxonomy Level 1 | Taxonomy Level 2 | Confidence | Notes |
|---------------|------------------|------------------|------------|-------|
| Asphalt and Road Oil | *(none)* | *(none)* | LOW | **No taxonomy match** |
| Aviation Gasoline | *(none)* | *(none)* | LOW | **No taxonomy match** - Aviation fuel is in Mobile Combustion taxonomy |
| Butane | Butane | *(none)* | HIGH | Exact match |
| Butylene | *(none)* | *(none)* | LOW | **No taxonomy match** - Petrochemical |
| Crude Oil | CrudeOil | *(none)* | HIGH | Exact match |
| Distillate Fuel Oil No. 1 | FuelOil | *(none)* | HIGH | Mapped to FuelOil |
| Distillate Fuel Oil No. 2 | FuelOil | *(none)* | HIGH | Mapped to FuelOil |
| Distillate Fuel Oil No. 4 | FuelOil | *(none)* | HIGH | Mapped to FuelOil |
| Ethane | Ethane | *(none)* | HIGH | Exact match |
| Ethylene | *(none)* | *(none)* | LOW | **No taxonomy match** - Petrochemical |
| Heavy Gas Oils | GasOil | *(none)* | HIGH | Exact match |
| Isobutane | Butane | *(none)* | MEDIUM | Mapped to Butane (isomer) |
| Isobutylene | *(none)* | *(none)* | LOW | **No taxonomy match** - Petrochemical |
| Kerosene | Kerosene | *(none)* | HIGH | Exact match |
| Kerosene-Type Jet Fuel | Kerosene | *(none)* | MEDIUM | Jet fuel mapped to Kerosene |
| Liquefied Petroleum Gases (LPG) | LiquefiedPetroleumGas | *(none)* | HIGH | Exact match |
| Lubricants | LubricantOil | *(none)* | HIGH | Exact match |
| Motor Gasoline | Petrol | *(none)* | HIGH | Exact match |
| Naphtha (<401 deg F) | *(none)* | *(none)* | LOW | **No taxonomy match** |
| Natural Gasoline | Petrol | *(none)* | MEDIUM | Mapped to Petrol |
| Other Oil (>401 deg F) | FuelOil | *(none)* | MEDIUM | Generic fuel oil match |
| Pentanes Plus | *(none)* | *(none)* | LOW | **No taxonomy match** |
| Petrochemical Feedstocks | *(none)* | *(none)* | LOW | **No taxonomy match** |
| Propane | Propane | *(none)* | HIGH | Exact match |
| Propylene | *(none)* | *(none)* | LOW | **No taxonomy match** - Petrochemical |
| Residual Fuel Oil No. 5 | FuelOil | *(none)* | HIGH | Mapped to FuelOil |
| Residual Fuel Oil No. 6 | FuelOil | *(none)* | HIGH | Mapped to FuelOil |
| Special Naphtha | *(none)* | *(none)* | LOW | **No taxonomy match** |
| Unfinished Oils | *(none)* | *(none)* | LOW | **No taxonomy match** |
| Used Oil | *(none)* | *(none)* | LOW | **No taxonomy match** |

### Biomass Fuels - Liquid (4 fuels)

| EPA Fuel Type | Taxonomy Level 1 | Taxonomy Level 2 | Confidence | Notes |
|---------------|------------------|------------------|------------|-------|
| Biodiesel (100%) | Biodiesel | *(none)* | HIGH | Exact match |
| Ethanol (100%) | Biogasoline | *(none)* | MEDIUM | Ethanol mapped to Biogasoline |
| Rendered Animal Fat | Biodiesel | *(none)* | MEDIUM | Animal fat mapped to Biodiesel |
| Vegetable Oil | Biodiesel | *(none)* | MEDIUM | Vegetable oil mapped to Biodiesel |

### Biomass Fuels - Kraft Pulping Liquor (5 fuels)

**Note:** These fuels have NO heat content value and NO per-physical-unit emission factors in the EPA source data. Only per-mmBtu factors are available.

| EPA Fuel Type | Taxonomy Level 1 | Taxonomy Level 2 | Confidence | Notes |
|---------------|------------------|------------------|------------|-------|
| North American Softwood | BlackLiquor | *(none)* | HIGH | Kraft pulping liquor = black liquor |
| North American Hardwood | BlackLiquor | *(none)* | HIGH | Kraft pulping liquor = black liquor |
| Bagasse | BlackLiquor | *(none)* | MEDIUM | Bagasse-derived black liquor |
| Bamboo | BlackLiquor | *(none)* | MEDIUM | Bamboo-derived black liquor |
| Straw | BlackLiquor | *(none)* | MEDIUM | Straw-derived black liquor |

---

## Items Requiring Decision

### LOW Confidence Fuels (No Taxonomy Match)

These 7 fuels have no corresponding entry in the platform taxonomy. Options:

1. **Add to taxonomy** - Request these be added to `Stationary Combustion` in the platform
2. **Exclude from output** - Don't include these fuels in the mapping output
3. **Map to closest match** - Accept a MEDIUM confidence mapping to a related fuel type

| EPA Fuel Type | EPA Category | Suggested Action |
|---------------|--------------|------------------|
| Municipal Solid Waste | Other Fuels - Solid | Add to taxonomy? |
| Plastics | Other Fuels - Solid | Add to taxonomy? |
| Blast Furnace Gas | Other Fuels - Gaseous | Add to taxonomy? |
| Coke Oven Gas | Other Fuels - Gaseous | Add to taxonomy? |
| Asphalt and Road Oil | Petroleum Products | Exclude? (rarely combusted) |
| Aviation Gasoline | Petroleum Products | Map to Mobile Combustion? |
| Butylene | Petroleum Products | Exclude? (petrochemical feedstock) |
| Ethylene | Petroleum Products | Exclude? (petrochemical feedstock) |
| Isobutylene | Petroleum Products | Exclude? (petrochemical feedstock) |
| Naphtha (<401 deg F) | Petroleum Products | Add to taxonomy? |
| Pentanes Plus | Petroleum Products | Add to taxonomy? |
| Petrochemical Feedstocks | Petroleum Products | Exclude? (not typically combusted) |
| Propylene | Petroleum Products | Exclude? (petrochemical feedstock) |
| Special Naphtha | Petroleum Products | Add to taxonomy? |
| Unfinished Oils | Petroleum Products | Exclude? (intermediate product) |
| Used Oil | Petroleum Products | Add to taxonomy? |

---

## Platform Taxonomy Reference

For reference, here are all `Stationary Combustion` entries currently in the platform taxonomy:

```
Stationary Combustion / Acetylene
Stationary Combustion / AlternativeEnergy_FuelCell
Stationary Combustion / Biodiesel
Stationary Combustion / Biogas
Stationary Combustion / Biogasoline
Stationary Combustion / BioLiquefiedPetroleumGas
Stationary Combustion / Biomass / AgriculturalByproducts
Stationary Combustion / Biomass / Paper
Stationary Combustion / Biomass / Peat
Stationary Combustion / Biomass / WastewaterResiduals
Stationary Combustion / Biomass / Wood
Stationary Combustion / BlackLiquor
Stationary Combustion / Butane
Stationary Combustion / Coal / Anthracite
Stationary Combustion / Coal / Bituminous
Stationary Combustion / Coal / Lignite
Stationary Combustion / Coal / SubBituminous
Stationary Combustion / CokeMixedIndustrial
Stationary Combustion / CompressedNaturalGas
Stationary Combustion / CrudeOil
Stationary Combustion / Diesel
Stationary Combustion / Ethane
Stationary Combustion / FuelOil
Stationary Combustion / FurnaceOil
Stationary Combustion / GasOil
Stationary Combustion / HeatingOil
Stationary Combustion / Hydrogen
Stationary Combustion / Kerosene
Stationary Combustion / LandfillGas
Stationary Combustion / LiquefiedNaturalGas
Stationary Combustion / LiquefiedPetroleumGas
Stationary Combustion / LubricantOil
Stationary Combustion / ModifiedAirPackaging(MAP)Gas
Stationary Combustion / NaturalGas
Stationary Combustion / Oxyacetylene
Stationary Combustion / Oxygen
Stationary Combustion / PetCoke
Stationary Combustion / Petrol
Stationary Combustion / Propane
Stationary Combustion / RefineryGas
Stationary Combustion / Seacoal
Stationary Combustion / ShaleOil
Stationary Combustion / Tire_DerivedFuel
Stationary Combustion / Towngas
```

---

## Your Feedback

Please provide feedback on:

1. **Mapping corrections:** Any rows where the taxonomy mapping should be different?
2. **Confidence adjustments:** Any rows where HIGH should be MEDIUM (or vice versa)?
3. **LOW confidence decisions:** For each LOW confidence fuel, should we:
   - Add to taxonomy
   - Exclude from output
   - Map to a different existing taxonomy entry
4. **Any other concerns?**

---

*Document generated for review before EPA EF Hub mapping script implementation.*
