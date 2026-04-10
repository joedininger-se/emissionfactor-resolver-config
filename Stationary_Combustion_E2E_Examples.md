# Stationary Combustion — End-to-End Worked Examples (Fake Data)

This document provides **5 end-to-end stationary combustion examples** showing the full calculation trail from activity input → emission factor selection → unit conversions → per-gas emissions → CO₂e → final **tCO₂e**.

## Source files used (in this workspace)

- **Inventory UX context (GWP selection, stationary combustion setup)**: `GHG_Inventory_User_Guide.md`
- **EPA EF Hub 2025 (stationary combustion; CO₂ in kg/unit; CH₄ & N₂O in g/unit)**: `tools/Factor_set_mapping/EPAEFHUB/output/epa_efhub_2025_stationary_combustion.csv`
- **UK Government conversion factors mapped output (DEFRA/DESNZ 2025; already in kg CO₂e per unit, incl. component lines)**: `tools/Factor_set_mapping/DEFRA/output/defra_2025_mapped.csv`
- **GWP constants (AR4/AR5/AR6; 100-year horizon; methane guidance)**: `reference_documentation/Global-Warming-Potential-Values_Aug-2024_GHG-Protocol.pdf`
- **UK CF methodology (notes about AR5 GWPs alignment in places)**: `reference_documentation/UK_GHG_Conversion_Factors_2025_Methodology.pdf`

## Conventions used in all examples

- **CO₂e math (EPA-style per-gas factors)**:
  - \( \text{CO2e}_{kg} = \text{CO2}_{kg} + (\text{CH4}_{kg} \times \text{GWP}_{CH4}) + (\text{N2O}_{kg} \times \text{GWP}_{N2O}) \)
  - \( \text{tCO2e} = \text{CO2e}_{kg} / 1000 \)
- **Gas unit handling (EPA EF Hub rows)**:
  - CO₂ EF is **kg CO₂ / unit**
  - CH₄ & N₂O EFs are **g / unit** → convert to kg by dividing by 1000
- **Methane GWP choice**:
  - For **combustion** examples we use **AR6 “Methane – non-fossil”** (per the GHG Protocol GWP document guidance).

---

## Appendix A — GWP-100 constants (used here)

From `reference_documentation/Global-Warming-Potential-Values_Aug-2024_GHG-Protocol.pdf` (GHG Protocol, Aug 2024; 100-year horizon):

| GWP Version | CH₄ (non-fossil) | N₂O |
|---|---:|---:|
| AR6 | 27.0 | 273 |
| AR5 | 28 | 265 |
| AR4 | 25 | 298 |
| SAR | 21 | 310 |

Notes:
- AR6 also provides **CH₄ (fossil)** = 29.8; we **do not** use that for combustion (to avoid double counting oxidation-to-CO₂ per the same GHG Protocol document).

---

## Appendix B — Unit conversions used (and where they show up)

These are the only conversions applied in the worked examples:

- **therm → mmBtu**: \(1\ \text{therm} = 0.1\ \text{mmBtu}\)
  - Rationale: \(1\ \text{therm}=100{,}000\ \text{Btu}\) and \(1\ \text{mmBtu}=1{,}000{,}000\ \text{Btu}\) → therm/mmBtu = 0.1. (See [Therm definition](https://en.wikipedia.org/wiki/Therm) and [NIST Guide to the SI (SP 811)](https://www.nist.gov/pml/special-publication-811).)
  - Used in **Example 1** to match the EPA EF Hub’s `UOM = mmBtu` natural gas row.
- **m³ → scf**: \(1\ \text{m}^3 = 35.3146667\ \text{scf}\)
  - Source: [NIST Unit Conversion](https://www.nist.gov/pml/owm/metric-si/unit-conversion).
  - Used in **Example 2** to match the EPA EF Hub’s `UOM = scf` natural gas row.
- **L → US gallon**: \(1\ \text{L} = 0.264172052\ \text{US gal}\)
  - Source: [NIST Unit Conversion](https://www.nist.gov/pml/owm/metric-si/unit-conversion).
  - Used in **Example 3** to match the EPA EF Hub’s `UOM = gallon` propane row.

Implementation note:
- The exact constants and the example arithmetic below are generated/rechecked by `tools/example_calcs/stationary_combustion_examples.ps1`.

---

## Example 1 — Natural Gas (EPA EF Hub): 1,000 therm → mmBtu, then CO₂e

### Activity data entered (fake)

- **Category**: Stationary Combustion > Natural Gas  
- **Quantity**: 1,000  
- **UOM**: therm  
- **Inventory GWP version (demo)**: AR6 (we also show AR5/AR4/SAR outcomes)

### Emission factor selected

From `tools/Factor_set_mapping/EPAEFHUB/output/epa_efhub_2025_stationary_combustion.csv`:

- **Emission Factor Source Type**: `Stationary Combustion / NaturalGas`
- **UOM**: `mmBtu`
- **CO₂ EF**: 53.06 kg CO₂/mmBtu
- **CH₄ EF**: 1.0 g CH₄/mmBtu
- **N₂O EF**: 0.10 g N₂O/mmBtu

### Step 1 — Convert activity units to EF units

- \(1{,}000\ \text{therm} \times 0.1 = 100.0\ \text{mmBtu}\)

### Step 2 — Calculate gas masses (CO₂ already in kg; CH₄/N₂O in g → kg)

- **CO₂ (kg)**: \(100.0\ \text{mmBtu} \times 53.06 = 5{,}306.000000\)
- **CH₄ (g)**: \(100.0 \times 1.0 = 100.0\ \text{g}\) → **0.100000000 kg**
- **N₂O (g)**: \(100.0 \times 0.10 = 10.0\ \text{g}\) → **0.010000000 kg**

### Step 3 — Apply GWP and total

| GWP | CH₄ CO₂e (kg) | N₂O CO₂e (kg) | Total CO₂e (kg) | Total (tCO₂e) |
|---|---:|---:|---:|---:|
| AR6 | 2.700000 | 2.730000 | 5,311.430000 | 5.311430 |
| AR5 | 2.800000 | 2.650000 | 5,311.450000 | 5.311450 |
| AR4 | 2.500000 | 2.980000 | 5,311.480000 | 5.311480 |
| SAR | 2.100000 | 3.100000 | 5,311.200000 | 5.311200 |

Audit note:
- The only place the **GWP version** matters here is the CH₄ and N₂O contributions. CO₂ remains CO₂.

---

## Example 2 — Natural Gas (EPA EF Hub): 500 m³ → scf, then CO₂e

### Activity data entered (fake)

- **Category**: Stationary Combustion > Natural Gas  
- **Quantity**: 500  
- **UOM**: m³  
- **Inventory GWP version (demo)**: AR6 (we also show AR5/AR4/SAR outcomes)

### Emission factor selected

From the same EPA file:

- **Emission Factor Source Type**: `Stationary Combustion / NaturalGas`
- **UOM**: `scf`
- **CO₂ EF**: 0.05444 kg CO₂/scf
- **CH₄ EF**: 0.00103 g CH₄/scf
- **N₂O EF**: 0.00010 g N₂O/scf

### Step 1 — Convert activity units to EF units

- \(500\ \text{m}^3 \times 35.3146667 = 17{,}657.333350\ \text{scf}\)

### Step 2 — Calculate gas masses

- **CO₂ (kg)**: \(17{,}657.333350 \times 0.05444 = 961.265228\)
- **CH₄ (g)**: \(17{,}657.333350 \times 0.00103 = 18.187053\ \text{g}\) → **0.018187053 kg**
- **N₂O (g)**: \(17{,}657.333350 \times 0.00010 = 1.765733\ \text{g}\) → **0.001765733 kg**

### Step 3 — Apply GWP and total

| GWP | CH₄ CO₂e (kg) | N₂O CO₂e (kg) | Total CO₂e (kg) | Total (tCO₂e) |
|---|---:|---:|---:|---:|
| AR6 | 0.491050 | 0.482045 | 962.238323 | 0.962238 |
| AR5 | 0.509237 | 0.467919 | 962.242384 | 0.962242 |
| AR4 | 0.454676 | 0.526189 | 962.246092 | 0.962246 |
| SAR | 0.381928 | 0.547377 | 962.194533 | 0.962195 |

---

## Example 3 — Propane (EPA EF Hub): 2,000 L → gallon, then CO₂e

### Activity data entered (fake)

- **Category**: Stationary Combustion > Propane  
- **Quantity**: 2,000  
- **UOM**: L  
- **Inventory GWP version (demo)**: AR6 (we also show AR5/AR4/SAR outcomes)

### Emission factor selected

From the EPA file:

- **Emission Factor Source Type**: `Stationary Combustion / Propane`
- **UOM**: `gallon`
- **CO₂ EF**: 5.72 kg CO₂/gal
- **CH₄ EF**: 0.27 g CH₄/gal
- **N₂O EF**: 0.05 g N₂O/gal

### Step 1 — Convert activity units to EF units

- \(2{,}000\ \text{L} \times 0.264172052 = 528.344104\ \text{gal}\)

### Step 2 — Calculate gas masses

- **CO₂ (kg)**: \(528.344104 \times 5.72 = 3{,}022.128275\)
- **CH₄ (g)**: \(528.344104 \times 0.27 = 142.652908\ \text{g}\) → **0.142652908 kg**
- **N₂O (g)**: \(528.344104 \times 0.05 = 26.417205\ \text{g}\) → **0.026417205 kg**

### Step 3 — Apply GWP and total

| GWP | CH₄ CO₂e (kg) | N₂O CO₂e (kg) | Total CO₂e (kg) | Total (tCO₂e) |
|---|---:|---:|---:|---:|
| AR6 | 3.851629 | 7.211897 | 3,033.191800 | 3.033192 |
| AR5 | 3.994281 | 7.000559 | 3,033.123116 | 3.033123 |
| AR4 | 3.566323 | 7.872327 | 3,033.566925 | 3.033567 |
| SAR | 2.995711 | 8.189334 | 3,033.313320 | 3.033313 |

---

## Example 4 — Butane (DEFRA/DESNZ 2025): 10,000 litres (already kg CO₂e)

### Activity data entered (fake)

- **Category**: Stationary Combustion > Butane  
- **Quantity**: 10,000  
- **UOM**: litres  
- **Inventory GWP version**: (tool setting may be AR6/AR5/AR4/SAR, but this EF is already CO₂e; see notes below)

### Emission factor selected

From `tools/Factor_set_mapping/DEFRA/output/defra_2025_mapped.csv`:

- **Level 1 / 2 / 3**: `Fuels` / `Gaseous fuels` / `Butane`
- **UOM (Simple)**: `litres`
- **GHG/Unit** (total): `kg CO2e` → **1.74533000 kg CO₂e/L**
- **GHG/Unit** (components):
  - `kg CO2e of CO2 per unit` → 1.74296000 kg CO₂e/L
  - `kg CO2e of CH4 per unit` → 0.00144000 kg CO₂e/L
  - `kg CO2e of N2O per unit` → 0.00092000 kg CO₂e/L

### Calculation (direct)

- **Total**: \(10{,}000\ \text{L} \times 1.74533000 = 17{,}453.300000\ \text{kg CO₂e}\)
  - \(= 17.453300\ \text{tCO₂e}\)

### Component check (sanity check)

- **CO₂ component**: \(10{,}000 \times 1.74296000 = 17{,}429.600000\ \text{kg CO₂e}\)
- **CH₄ component**: \(10{,}000 \times 0.00144000 = 14.400000\ \text{kg CO₂e}\)
- **N₂O component**: \(10{,}000 \times 0.00092000 = 9.200000\ \text{kg CO₂e}\)
- **Sum of components**: **17,453.200000 kg CO₂e**

Audit note (important):
- The tiny difference vs the “total EF” path (0.1 kg CO₂e on 10,000 L) is consistent with **rounding/precision differences** between the total factor and the component factors.

### What happens if inventory GWP version differs?

These DEFRA factors are already expressed as **CO₂e per unit**. To “convert” them to another GWP basis, you need to know the **GWP basis used to create the CO₂e components**.

The UK methodology paper includes multiple statements about certain CH₄/N₂O factors being “aligned with AR5 GWPs” (e.g., electricity and vehicle sections). If we assume the butane CH₄/N₂O component CO₂e uses **AR5** GWPs, you can back-calculate gas mass and reapply AR6/AR4/SAR. See **Cross-GWP scenarios** below for a worked mini-example using the component lines.

---

## Example 5 — LPG (DEFRA/DESNZ 2025): 50,000 kWh (Net CV vs Gross CV)

### Activity data entered (fake)

- **Category**: Stationary Combustion > LPG  
- **Quantity**: 50,000  
- **UOM**: kWh  
- **Context**: same fuel, but two energy bases exist:
  - **Net CV (LHV)** vs **Gross CV (HHV)**

### Emission factors selected

From `tools/Factor_set_mapping/DEFRA/output/defra_2025_mapped.csv`:

- **Level 1 / 2 / 3**: `Fuels` / `Gaseous fuels` / `LPG`
- **UOM (Simple)**: `kWh (Net CV)` → **0.23032000 kg CO₂e/kWh**
- **UOM (Simple)**: `kWh (Gross CV)` → **0.21450000 kg CO₂e/kWh**

### Calculation and comparison

- **Net CV**: \(50{,}000 \times 0.23032000 = 11{,}516.000000\ \text{kg CO₂e}\) = **11.516000 tCO₂e**
- **Gross CV**: \(50{,}000 \times 0.21450000 = 10{,}725.000000\ \text{kg CO₂e}\) = **10.725000 tCO₂e**
- **Difference (Net − Gross)**: **791.000000 kg CO₂e** = **0.791000 tCO₂e**

Audit note:
- This is a *great* place to detect mismatches between the **unit basis of the activity data** and the **unit basis of the EF** (LHV vs HHV).

---

## Cross-GWP scenarios (what really changes)

### Case A — EPA EF Hub (per-gas factors)

For Examples 1–3, the EF provides CO₂ mass and CH₄/N₂O mass per unit, so changing the inventory’s GWP version changes:
- **CH₄ CO₂e**
- **N₂O CO₂e**

…and leaves the CO₂ mass untouched. The tables in Examples 1–3 show the total tCO₂e under AR6/AR5/AR4/SAR.

### Case B — DEFRA (already in CO₂e per unit)

For Examples 4–5, the EF is already **kg CO₂e per unit**. A cross-GWP conversion is only possible if:
- you know which GWP basis the CO₂e components were calculated with, and
- you have component-level breakdown (CO₂ / CH₄ / N₂O).

#### Worked mini-example: Butane (Example 4) “convert” AR5-based components → AR6

Assumption for demonstration:
- DEFRA’s `kg CO2e of CH4 per unit` and `kg CO2e of N2O per unit` were computed using **AR5** GWPs (CH₄=28, N₂O=265).

Given (per litre):
- CO₂ component: 1.74296000 kg CO₂e/L  (treat as kg CO₂/L)
- CH₄ component (AR5 CO₂e): 0.00144000 kg CO₂e/L
- N₂O component (AR5 CO₂e): 0.00092000 kg CO₂e/L

Back-calculate gas mass per litre:
- CH₄ mass/L = \(0.00144000 / 28 = 0.000051428571\) kg CH₄/L
- N₂O mass/L = \(0.00092000 / 265 = 0.000003471698\) kg N₂O/L

Reapply AR6 GWPs (CH₄=27.0, N₂O=273):
- CH₄ CO₂e (AR6)/L = \(0.000051428571 \times 27.0 = 0.001388571\) kg CO₂e/L
- N₂O CO₂e (AR6)/L = \(0.000003471698 \times 273 = 0.000947774\) kg CO₂e/L

New total (AR6)/L (components):
- \(1.74296000 + 0.001388571 + 0.000947774 = 1.745296345\) kg CO₂e/L

Scaled to 10,000 L:
- \(10{,}000 \times 1.745296345 = 17{,}452.963450\) kg CO₂e = **17.452963 tCO₂e**

This is **close** to the original AR5-component total (17,453.200000 kg CO₂e) and differs only in the CH₄/N₂O weighting.

---

## Reproducibility / how to regenerate these numbers

These example totals and intermediate values are generated from the CSVs in this repo by:

- `tools/example_calcs/stationary_combustion_examples.ps1`

Run:

```powershell
powershell -NoProfile -File .\\tools\\example_calcs\\stationary_combustion_examples.ps1
```

That script reads:
- `tools/Factor_set_mapping/EPAEFHUB/output/epa_efhub_2025_stationary_combustion.csv`
- `tools/Factor_set_mapping/DEFRA/output/defra_2025_mapped.csv`

…and prints the same intermediate + final values shown above.

