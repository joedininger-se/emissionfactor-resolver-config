# New Taxonomy Entries Required Before DEFRA Ingestion

These 9 entries appear in `defra_2025_stationary_combustion_taxonomy_mapped.csv`
with `taxonomy_status = NEW_TAXONOMY_REQUIRED`. They have been assigned proposed
taxonomy names in the mapped file, but the corresponding rows **do not yet exist**
in `reference_documentation/Copy of Data Asset list with levels.csv`.

They must be added to the taxonomy CSV before these emission factors can be
ingested without orphaned references.

---

## Entries to Add

### 1. `OtherPetroleumGas`
| Field | Value |
|---|---|
| **Proposed taxonomy path** | `Stationary Combustion > OtherPetroleumGas` |
| **CSV row to add** | `Stationary Combustion,OtherPetroleumGas,,` |
| **DEFRA source label** | Other petroleum gas |
| **DEFRA category** | Fuels > Gaseous fuels |
| **Description** | Catch-all for petroleum-derived gases not classified elsewhere (e.g. still gas, refinery off-gas mixtures). Distinct from RefineryGas which is a specific product stream. |
| **Priority** | Medium — DEFRA has emission factors for this; it cannot be collapsed into an existing entry without losing EF accuracy. |

---

### 2. `MarineGasOil`
| Field | Value |
|---|---|
| **Proposed taxonomy path** | `Stationary Combustion > MarineGasOil` |
| **CSV row to add** | `Stationary Combustion,MarineGasOil,,` |
| **DEFRA source label** | Marine gas oil |
| **DEFRA category** | Fuels > Liquid fuels |
| **Description** | Distillate marine fuel (ISO 8217 DMA/DMB/DMZ grade). Chemically similar to land-use gas oil but marine-rated with different sulphur limits. DEFRA publishes a distinct emission factor. |
| **Priority** | High — separate DEFRA EF from land GasOil; collapsing would introduce measurable error. |

---

### 3. `MarineFuelOil`
| Field | Value |
|---|---|
| **Proposed taxonomy path** | `Stationary Combustion > MarineFuelOil` |
| **CSV row to add** | `Stationary Combustion,MarineFuelOil,,` |
| **DEFRA source label** | Marine fuel oil |
| **DEFRA category** | Fuels > Liquid fuels |
| **Description** | Residual heavy fuel oil used in marine engines (ISO 8217 RMG/RMK grade; also known as HFO or bunker fuel). Higher carbon content than land-use FuelOil. DEFRA publishes a distinct emission factor. |
| **Priority** | High — separate DEFRA EF from land FuelOil; collapsing would introduce measurable error. |

---

### 4. `BiodieselHVO`
| Field | Value |
|---|---|
| **Proposed taxonomy path** | `Stationary Combustion > BiodieselHVO` |
| **CSV row to add** | `Stationary Combustion,BiodieselHVO,,` |
| **DEFRA source label** | Biodiesel HVO |
| **DEFRA category** | Fuels > Bioenergy |
| **Description** | Hydrotreated Vegetable Oil — a paraffinic biofuel produced by hydrotreatment of vegetable oils or animal fats. Chemically distinct from FAME biodiesel (methyl ester); has different energy density and combustion characteristics. DEFRA publishes a separate emission factor. |
| **Priority** | High — HVO is increasingly common and has a materially different EF from FAME biodiesel; must not be collapsed into `Biodiesel`. |

---

### 5. `Biopropane`
| Field | Value |
|---|---|
| **Proposed taxonomy path** | `Stationary Combustion > Biopropane` |
| **CSV row to add** | `Stationary Combustion,Biopropane,,` |
| **DEFRA source label** | Biopropane |
| **DEFRA category** | Fuels > Bioenergy |
| **Description** | Bio-derived propane (also called bioLPG), produced as a co-product of HVO or from other bio-feedstocks. Functionally identical to fossil propane but with a different lifecycle emission factor. |
| **Priority** | Medium — growing market; DEFRA has a distinct EF. Could be modelled as `Propane` with a biogenic flag if the platform supports that pattern, but a separate entry is cleaner. |

---

### 6. `DevelopmentDiesel`
| Field | Value |
|---|---|
| **Proposed taxonomy path** | `Stationary Combustion > DevelopmentDiesel` |
| **CSV row to add** | `Stationary Combustion,DevelopmentDiesel,,` |
| **DEFRA source label** | Development diesel |
| **DEFRA category** | Fuels > Bioenergy |
| **Description** | A UK RTFO (Renewable Transport Fuel Obligation) category for diesel-type fuels in development/pilot phase that do not yet qualify for mainstream biofuel reporting. UK-specific regulatory artefact. |
| **Priority** | Low — UK-only regulatory category. Only needed if the platform serves UK RTFO reporters. If scope is global, consider excluding and mapping to `Diesel`. |

---

### 7. `DevelopmentPetrol`
| Field | Value |
|---|---|
| **Proposed taxonomy path** | `Stationary Combustion > DevelopmentPetrol` |
| **CSV row to add** | `Stationary Combustion,DevelopmentPetrol,,` |
| **DEFRA source label** | Development petrol |
| **DEFRA category** | Fuels > Bioenergy |
| **Description** | UK RTFO category for petrol-type fuels in development/pilot phase. UK-specific regulatory artefact. |
| **Priority** | Low — same rationale as DevelopmentDiesel above. |

---

### 8. `Methanol`
| Field | Value |
|---|---|
| **Proposed taxonomy path** | `Stationary Combustion > Methanol` |
| **CSV row to add** | `Stationary Combustion,Methanol,,` |
| **DEFRA source label** | Methanol (bio) |
| **DEFRA category** | Fuels > Bioenergy |
| **Description** | Methanol used as a fuel. DEFRA's entry is specifically bio-methanol, but the taxonomy entry should be the base fuel type `Methanol` to allow both fossil and bio variants to share the same Level 1 node. Bio-origin should be tracked as a property/flag on the emission factor record rather than a separate Level 1 entry. |
| **Priority** | Medium — methanol is an emerging marine and industrial fuel; no entry of any kind currently exists in the taxonomy. |

---

### 9. `SustainableAviationFuel`
| Field | Value |
|---|---|
| **Proposed taxonomy path** | `Stationary Combustion > SustainableAviationFuel` |
| **CSV row to add** | `Stationary Combustion,SustainableAviationFuel,,` |
| **DEFRA source label** | Avtur (renewable) |
| **DEFRA category** | Fuels > Bioenergy |
| **Description** | Sustainable Aviation Fuel (SAF) — a drop-in replacement for conventional jet fuel (Avtur/ATF) produced from bio or synthetic feedstocks. Has a significantly lower lifecycle emission factor than fossil Kerosene. DEFRA publishes a distinct EF. |
| **Priority** | High — SAF is a major focus of corporate aviation decarbonisation; must not be collapsed into `Kerosene` as the EF difference is substantial and material to Scope 1/3 reporting. |

---

## Summary Table

| # | Proposed Name | CSV Level 0 | Priority | Rationale |
|---|---|---|---|---|
| 1 | `OtherPetroleumGas` | Stationary Combustion | Medium | Distinct DEFRA EF; no existing catch-all |
| 2 | `MarineGasOil` | Stationary Combustion | **High** | Separate DEFRA EF from land GasOil |
| 3 | `MarineFuelOil` | Stationary Combustion | **High** | Separate DEFRA EF from land FuelOil |
| 4 | `BiodieselHVO` | Stationary Combustion | **High** | Materially different EF from FAME biodiesel |
| 5 | `Biopropane` | Stationary Combustion | Medium | Distinct lifecycle EF from fossil Propane |
| 6 | `DevelopmentDiesel` | Stationary Combustion | Low | UK RTFO only; consider excluding if global scope |
| 7 | `DevelopmentPetrol` | Stationary Combustion | Low | UK RTFO only; consider excluding if global scope |
| 8 | `Methanol` | Stationary Combustion | Medium | No methanol entry exists at all currently |
| 9 | `SustainableAviationFuel` | Stationary Combustion | **High** | Major EF difference from fossil Kerosene |

---

## CSV Rows to Append

Copy and paste these rows into `Copy of Data Asset list with levels.csv`:

```
Stationary Combustion,OtherPetroleumGas,,
Stationary Combustion,MarineGasOil,,
Stationary Combustion,MarineFuelOil,,
Stationary Combustion,BiodieselHVO,,
Stationary Combustion,Biopropane,,
Stationary Combustion,DevelopmentDiesel,,
Stationary Combustion,DevelopmentPetrol,,
Stationary Combustion,Methanol,,
Stationary Combustion,SustainableAviationFuel,,
```

---

## Files Affected

| File | Action |
|---|---|
| `reference_documentation/Copy of Data Asset list with levels.csv` | Append the 9 rows above |
| `output/defra_2025_stationary_combustion_taxonomy_mapped.csv` | Ready to ingest once taxonomy is updated |
| `defra_to_taxonomy_mapping.csv` | Reference — no changes needed |
