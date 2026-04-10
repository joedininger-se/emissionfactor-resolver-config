# DEFRA → Taxonomy Mapping Notes

Source: UK DESNZ/BEIS Conversion Factors 2025 (Stationary Combustion fuel list)  
Target: `reference_documentation/Copy of Data Asset list with levels.csv`

---

## How to Read the Mapping Table

File: `defra_to_taxonomy_mapping.csv`


| Column              | Meaning                                           |
| ------------------- | ------------------------------------------------- |
| `defra_label`       | The fuel name as it appears in the DEFRA source   |
| `defra_level1/2/3`  | DEFRA's own hierarchy levels                      |
| `taxonomy_level0–3` | The matched path in the platform taxonomy CSV     |
| `match_type`        | `exact`, `approximate`, `no_match`, or `excluded` |
| `match_confidence`  | `HIGH`, `MEDIUM`, or `LOW`                        |
| `notes`             | Explanation of the mapping decision               |


---

## Match Type Definitions

- **exact** — The DEFRA label maps cleanly to a taxonomy entry with no information loss.
- **approximate** — A reasonable match exists but something is lost (e.g. blend type, feedstock, use-case).
- **no_match** — No suitable taxonomy entry exists; action required (see below).
- **excluded** — Not a fuel/activity type at all (e.g. `5% loss` is a transmission multiplier).

---

## Gaps Requiring Action

### Category A: Missing blend/grade distinctions (approximate, MEDIUM)

These items map to a generic taxonomy entry but lose specificity:


| DEFRA Label                      | Maps To    | What's Lost            |
| -------------------------------- | ---------- | ---------------------- |
| Natural gas (100% mineral blend) | NaturalGas | Mineral vs. bio origin |
| Diesel (average biofuel blend)   | Diesel     | Blend percentage       |
| Diesel (100% mineral diesel)     | Diesel     | Mineral vs. bio origin |
| Petrol (average biofuel blend)   | Petrol     | Blend percentage       |
| Petrol (100% mineral petrol)     | Petrol     | Mineral vs. bio origin |


**Recommended action:** If emission factor selection depends on blend type (it often does — biofuel blends have lower net CO2), extend the taxonomy with Level 2 sub-entries:

- `Stationary Combustion > Diesel > MineralDiesel`
- `Stationary Combustion > Diesel > BiofuelBlend`
- `Stationary Combustion > Petrol > MineralPetrol`
- `Stationary Combustion > Petrol > BiofuelBlend`

---

### Category B: Missing marine fuels (no_match, MEDIUM)


| DEFRA Label     | Closest Taxonomy Entry | Difference                          |
| --------------- | ---------------------- | ----------------------------------- |
| Marine gas oil  | GasOil                 | Marine-rated (MGO, DMA grade)       |
| Marine fuel oil | FuelOil                | Heavy fuel oil (HFO/IFO, RMG grade) |


**Recommended action:** Add new taxonomy entries:

- `Stationary Combustion > MarineGasOil`
- `Stationary Combustion > MarineFuelOil`

These are physically distinct from land-use equivalents and have separate DEFRA emission factors.

---

### Category C: Missing biofuel variants (no_match or approximate, LOW–MEDIUM)


| DEFRA Label             | Status             | Notes                                           |
| ----------------------- | ------------------ | ----------------------------------------------- |
| Biodiesel HVO           | approximate/LOW    | HVO is chemically different from FAME biodiesel |
| Biopropane              | no_match           | Bio-origin propane; no entry exists             |
| Biomethane (compressed) | approximate/MEDIUM | Maps to CNG but bio-origin flag needed          |
| Biomethane (liquified)  | approximate/MEDIUM | Maps to LNG but bio-origin flag needed          |
| Methanol (bio)          | no_match           | No methanol at all in taxonomy                  |
| Avtur (renewable)       | no_match           | SAF; no renewable jet fuel entry                |
| Bioethanol              | approximate/MEDIUM | Maps to Biogasoline but not identical           |


**Recommended action:** 

- Add `Stationary Combustion > BiodieselHVO` as a new entry.
- Add `Stationary Combustion > Biopropane`.
- Add `Stationary Combustion > Methanol` (with bio/fossil sub-types if needed).
- Add `Stationary Combustion > SustainableAviationFuel` (or extend Kerosene with a sub-type).
- For Biomethane: consider a `is_biogenic` flag on existing CNG/LNG entries rather than duplicating.

---

### Category D: UK-specific RTFO development fuels (no_match, LOW)


| DEFRA Label                                             | Notes                                                    |
| ------------------------------------------------------- | -------------------------------------------------------- |
| Development diesel                                      | UK RTFO obligation category; no international equivalent |
| Development petrol                                      | UK RTFO obligation category; no international equivalent |
| Coal (electricity generation - home produced coal only) | UK-specific sub-category                                 |


**Recommended action:** These are UK regulatory artefacts. Options:

1. Add as taxonomy entries with a `uk_only` tag.
2. Map to the generic equivalent (Diesel / Petrol / Coal) and note the UK-specific context in metadata.
3. Exclude if the platform is not UK-specific.

---

### Category E: Coal use-case vs. grade mismatch (approximate, MEDIUM)

DEFRA classifies coal by **end-use** (industrial, domestic, power generation).  
The taxonomy classifies coal by **grade** (Anthracite, Bituminous, Lignite, SubBituminous).

Current best-guess mappings:


| DEFRA                         | Taxonomy                          |
| ----------------------------- | --------------------------------- |
| Coal (industrial)             | Coal > Bituminous                 |
| Coal (electricity generation) | Coal > Bituminous                 |
| Coal (domestic)               | Coal > Anthracite                 |
| Coking coal                   | CokeMixedIndustrial *(not ideal)* |


**Recommended action:** Either:

- Add use-case as a Level 3 under Coal (e.g. `Coal > Bituminous > Industrial`), or
- Accept the grade mapping and note that DEFRA emission factors are use-case specific, so the EF lookup must use the DEFRA label directly regardless of taxonomy grade.

---

### Category F: Special handling items


| DEFRA Label               | Action                                                                                                                                    |
| ------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------- |
| `5% loss`                 | **Excluded from taxonomy.** Apply as a 1.0526× multiplier to the upstream electricity emission factor at calculation time.                |
| `Onsite heat and steam`   | Map to the **fuel used to generate** the heat/steam, not to a heat entry. The taxonomy entry should be the boiler fuel (e.g. NaturalGas). |
| `District heat and steam` | Split: heat → `OffSitePurchasedPower > DistrictHeating`; steam → `OffSitePurchasedPower > Steam`.                                         |


---

## Summary Counts


| Match Type  | Count  |
| ----------- | ------ |
| exact       | 18     |
| approximate | 26     |
| no_match    | 9      |
| excluded    | 1      |
| **Total**   | **54** |


---

## Recommended Next Steps

1. **Decide on blend/grade policy** (Category A) — this affects the most rows and has the biggest impact on EF accuracy.
2. **Add marine fuel entries** to the taxonomy CSV (Category B) — straightforward, no ambiguity.
3. **Add HVO, Biopropane, Methanol, SAF** to taxonomy (Category C) — clear gaps with DEFRA EFs available.
4. **Confirm RTFO development fuels** scope (Category D) — depends on whether the platform is UK-only.
5. **Resolve coal classification axis** (Category E) — requires a product decision on taxonomy structure.

