from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
from pathlib import Path
from typing import Any


GWP_100: dict[str, dict[str, float]] = {
    # Source: GHG Protocol "IPCC Global Warming Potential Values" (Version 2.0, Aug 7 2024)
    # Methane for combustion uses "Methane – non-fossil" per document guidance.
    "AR6": {"CH4": 27.0, "N2O": 273.0},
    "AR5": {"CH4": 28.0, "N2O": 265.0},
    "AR4": {"CH4": 25.0, "N2O": 298.0},
    "SAR": {"CH4": 21.0, "N2O": 310.0},
}


CONVERSIONS: dict[tuple[str, str], float] = {
    # Multipliers: qty_in_from * factor = qty_in_to
    ("therm", "mmBtu"): 0.1,  # 1 therm = 100,000 Btu; 1 mmBtu = 1,000,000 Btu
    ("m3", "scf"): 35.3146667,  # 1 m^3 = 35.3146667 ft^3; treat scf as ft^3 at standard conditions
    ("L", "gallon"): 0.264172052,  # 1 L = 0.264172052 US gal
}


def _to_float(val: Any) -> float:
    if val is None:
        raise ValueError("Cannot parse float from None")
    s = str(val).strip().replace(",", "")
    if not s:
        raise ValueError("Cannot parse float from empty string")
    return float(s)


def _convert_qty(qty: float, from_uom: str, to_uom: str) -> float:
    if from_uom == to_uom:
        return qty
    key = (from_uom, to_uom)
    if key not in CONVERSIONS:
        raise KeyError(f"No conversion configured for {from_uom} -> {to_uom}")
    return qty * CONVERSIONS[key]


@dataclass(frozen=True)
class EpaEfRow:
    emission_factor_name: str
    ef_source_type: str
    uom: str
    co2_kg_per_uom: float
    ch4_g_per_uom: float
    n2o_g_per_uom: float
    ef_source: str
    ef_year: int


def load_epa_row(epa_csv: Path, ef_source_type: str, uom: str) -> EpaEfRow:
    with epa_csv.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if (row.get("Emission Factor Source Type") or "").strip() != ef_source_type:
                continue
            if (row.get("UOM") or "").strip() != uom:
                continue
            return EpaEfRow(
                emission_factor_name=(row["Emission Factor Name"] or "").strip(),
                ef_source_type=ef_source_type,
                uom=uom,
                co2_kg_per_uom=_to_float(row["CO2 EF Value"]),
                ch4_g_per_uom=_to_float(row["CH4 EF Value"]),
                n2o_g_per_uom=_to_float(row["N2O EF Value"]),
                ef_source=(row.get("platform_ef_source") or "").strip(),
                ef_year=int(_to_float(row.get("platform_ef_year"))),
            )
    raise LookupError(f"EPA row not found for ef_source_type='{ef_source_type}', uom='{uom}'")


def load_defra_factor(
    defra_csv: Path,
    level2: str,
    level3: str,
    uom_simple: str,
    column_text: str,
) -> float:
    with defra_csv.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if (row.get("Level 1") or "").strip() != "Fuels":
                continue
            if (row.get("Level 2") or "").strip() != level2:
                continue
            if (row.get("Level 3") or "").strip() != level3:
                continue
            if (row.get("UOM (Simple)") or "").strip() != uom_simple:
                continue
            if (row.get("Column Text") or "").strip() != column_text:
                continue
            return _to_float(row["GHG Conversion Factor 2025"])
    raise LookupError(
        "DEFRA factor not found for "
        f"Level 2='{level2}', Level 3='{level3}', UOM (Simple)='{uom_simple}', Column Text='{column_text}'"
    )


@dataclass(frozen=True)
class EpaCalcResult:
    qty_input: float
    uom_input: str
    qty_ef: float
    uom_ef: str
    co2_kg: float
    ch4_kg: float
    n2o_kg: float
    ch4_co2e_kg: float
    n2o_co2e_kg: float
    total_co2e_kg: float
    total_tco2e: float


def calc_epa_activity(
    *,
    qty: float,
    input_uom: str,
    ef_row: EpaEfRow,
    gwp_version: str,
    ef_uom: str,
) -> EpaCalcResult:
    qty_ef = _convert_qty(qty, input_uom, ef_uom)

    co2_kg = qty_ef * ef_row.co2_kg_per_uom
    ch4_kg = (qty_ef * ef_row.ch4_g_per_uom) / 1000.0
    n2o_kg = (qty_ef * ef_row.n2o_g_per_uom) / 1000.0

    gwps = GWP_100[gwp_version]
    ch4_co2e_kg = ch4_kg * gwps["CH4"]
    n2o_co2e_kg = n2o_kg * gwps["N2O"]

    total_co2e_kg = co2_kg + ch4_co2e_kg + n2o_co2e_kg
    total_tco2e = total_co2e_kg / 1000.0

    return EpaCalcResult(
        qty_input=qty,
        uom_input=input_uom,
        qty_ef=qty_ef,
        uom_ef=ef_uom,
        co2_kg=co2_kg,
        ch4_kg=ch4_kg,
        n2o_kg=n2o_kg,
        ch4_co2e_kg=ch4_co2e_kg,
        n2o_co2e_kg=n2o_co2e_kg,
        total_co2e_kg=total_co2e_kg,
        total_tco2e=total_tco2e,
    )


def _fmt(x: float, decimals: int = 6) -> str:
    return f"{x:,.{decimals}f}"


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--epa", type=Path, default=Path("tools/Factor_set_mapping/EPAEFHUB/output/epa_efhub_2025_stationary_combustion.csv"))
    p.add_argument("--defra", type=Path, default=Path("tools/Factor_set_mapping/DEFRA/output/defra_2025_mapped.csv"))
    p.add_argument("--gwp", type=str, default="AR6", choices=sorted(GWP_100.keys()))
    args = p.parse_args()

    epa_csv = args.epa
    defra_csv = args.defra
    gwp = args.gwp

    # Example 1: Natural gas (EPA), input in therm -> EF in mmBtu
    ng_mmbtu = load_epa_row(epa_csv, "Stationary Combustion / NaturalGas", "mmBtu")
    ex1 = calc_epa_activity(qty=1000.0, input_uom="therm", ef_row=ng_mmbtu, gwp_version=gwp, ef_uom="mmBtu")

    # Example 2: Natural gas (EPA), input in m3 -> EF in scf
    ng_scf = load_epa_row(epa_csv, "Stationary Combustion / NaturalGas", "scf")
    ex2 = calc_epa_activity(qty=500.0, input_uom="m3", ef_row=ng_scf, gwp_version=gwp, ef_uom="scf")

    # Example 3: LPG (EPA), input in L -> EF in gallon
    lpg_gal = load_epa_row(epa_csv, "Stationary Combustion / LiquefiedPetroleumGas", "gallon")
    ex3 = calc_epa_activity(qty=2000.0, input_uom="L", ef_row=lpg_gal, gwp_version=gwp, ef_uom="gallon")

    # Example 4: Butane (DEFRA), input in litres
    butane_total = load_defra_factor(defra_csv, "Gaseous fuels", "Butane", "litres", "kg CO2e")
    butane_co2 = load_defra_factor(defra_csv, "Gaseous fuels", "Butane", "litres", "kg CO2e of CO2 per unit")
    butane_ch4 = load_defra_factor(defra_csv, "Gaseous fuels", "Butane", "litres", "kg CO2e of CH4 per unit")
    butane_n2o = load_defra_factor(defra_csv, "Gaseous fuels", "Butane", "litres", "kg CO2e of N2O per unit")

    # Example 5: Diesel (DEFRA), show Net CV vs Gross CV, input in kWh
    diesel_level2 = "Liquid fuels"
    diesel_level3 = "Diesel (average biofuel blend)"
    diesel_net = load_defra_factor(defra_csv, diesel_level2, diesel_level3, "kWh (Net CV)", "kg CO2e")
    diesel_gross = load_defra_factor(defra_csv, diesel_level2, diesel_level3, "kWh (Gross CV)", "kg CO2e")

    print("=== EPA examples (per-gas, GWP applied at calc time) ===")
    for name, r, ef in [
        ("EX1 Natural Gas (1000 therm -> mmBtu)", ex1, ng_mmbtu),
        ("EX2 Natural Gas (500 m3 -> scf)", ex2, ng_scf),
        ("EX3 LPG (2000 L -> gallon)", ex3, lpg_gal),
    ]:
        print()
        print(name)
        print(f"  EF: {ef.emission_factor_name} | {ef.ef_source} {ef.ef_year} | UOM={ef.uom}")
        print(f"  Input: {_fmt(r.qty_input, 6)} {r.uom_input}")
        print(f"  Converted: {_fmt(r.qty_ef, 6)} {r.uom_ef}")
        print(f"  CO2: {_fmt(r.co2_kg, 6)} kg")
        print(f"  CH4: {_fmt(r.ch4_kg, 9)} kg -> {_fmt(r.ch4_co2e_kg, 6)} kgCO2e (GWP {gwp}={GWP_100[gwp]['CH4']})")
        print(f"  N2O: {_fmt(r.n2o_kg, 9)} kg -> {_fmt(r.n2o_co2e_kg, 6)} kgCO2e (GWP {gwp}={GWP_100[gwp]['N2O']})")
        print(f"  Total: {_fmt(r.total_co2e_kg, 6)} kgCO2e = {_fmt(r.total_tco2e, 6)} tCO2e")

    print()
    print("=== DEFRA examples (already in CO2e per unit) ===")
    qty_l = 10_000.0
    butane_total_calc = qty_l * butane_total
    butane_components_calc = qty_l * (butane_co2 + butane_ch4 + butane_n2o)
    print()
    print("EX4 Butane (DEFRA, 10,000 litres)")
    print(f"  Total EF: {_fmt(butane_total, 8)} kgCO2e/L -> {_fmt(butane_total_calc, 6)} kgCO2e")
    print(f"  CO2 component: {_fmt(butane_co2, 8)} kgCO2e/L")
    print(f"  CH4 component: {_fmt(butane_ch4, 8)} kgCO2e/L")
    print(f"  N2O component: {_fmt(butane_n2o, 8)} kgCO2e/L")
    print(f"  Sum of components: {_fmt(butane_components_calc, 6)} kgCO2e")

    qty_kwh = 50_000.0
    print()
    print("EX5 Diesel (DEFRA, 50,000 kWh) — Net CV vs Gross CV")
    print(f"  Net CV EF:   {_fmt(diesel_net, 8)} kgCO2e/kWh -> {_fmt(qty_kwh * diesel_net, 6)} kgCO2e")
    print(f"  Gross CV EF: {_fmt(diesel_gross, 8)} kgCO2e/kWh -> {_fmt(qty_kwh * diesel_gross, 6)} kgCO2e")
    print(f"  Difference (Net - Gross): {_fmt(qty_kwh * (diesel_net - diesel_gross), 6)} kgCO2e")

    return 0


if __name__ == \"__main__\":
    raise SystemExit(main())

