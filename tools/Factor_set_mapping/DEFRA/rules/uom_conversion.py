"""
Helpers for final DEFRA usage-UOM normalization.

The resolver matches on API-facing UOM codes, not on the original DEFRA labels,
so we normalize selected source units to the platform UOMs that actually exist
for the target EF. The most important cases are:

- stationary-combustion tonne rows: normalize to `kg`
- natural-gas energy rows: normalize to `m^3`
- passenger / delivery travel distance rows: normalize to `km`
- freight tonne-distance rows: normalize to `kg.km`
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from pathlib import Path
import sys

SHARED_DIR = Path(__file__).resolve().parents[2] / "shared"
if str(SHARED_DIR) not in sys.path:
    sys.path.insert(0, str(SHARED_DIR))

from uom_lookup import get_uom_code

# UOMs we can pass through directly to the resolver/API layer.
_VERTEX_ALLOWED_UOMS = {"kg", "L", "m^3", "km", "kg.km", "room_night", "hour"}

# Fuels where Vertex ONLY has kg (not even L). For these, force kg regardless of input UOM.
_FORCE_KG_FUELS = {
    "Biogas",
    "Biomethane (compressed)",
    "Biomethane (liquified)",
    "Refinery miscellaneous",
}

# Fuel/material name -> preferred physical UOM when energy UOM is not available.
# Based on what UOMs are actually available in Vertex for each fuel type.
# Natural gas is a special case: the live resolver run showed `kg` and `m^3`,
# not `L`, so we normalize gas energy rows to `m^3`.
_FUEL_UOM_FALLBACK: dict[str, str] = {
    # Gaseous fuels
    "Butane": "L",
    "CNG": "L",
    "LNG": "L",
    "LPG": "L",
    "Natural gas": "m^3",
    "Natural gas (100% mineral blend)": "m^3",
    "Other petroleum gas": "L",
    "Propane": "L",
    # Biogas/Biomethane - Vertex only has kg
    "Biogas": "kg",
    "Biomethane (compressed)": "kg",
    # Liquid fuels
    "Aviation spirit": "L",
    "Aviation turbine fuel": "L",
    "Burning oil": "L",
    "Diesel (average biofuel blend)": "L",
    "Diesel (100% mineral diesel)": "L",
    "Fuel oil": "L",
    "Gas oil": "L",
    "Lubricants": "L",
    "Marine gas oil": "L",
    "Marine fuel oil": "L",
    "Naphtha": "L",
    "Petrol (average biofuel blend)": "L",
    "Petrol (100% mineral petrol)": "L",
    "Processed fuel oils - residual oil": "L",
    "Processed fuel oils - distillate oil": "L",
    "Waste oils": "L",
    # Biomethane (liquified) - Vertex only has kg
    "Biomethane (liquified)": "kg",
    # Bioenergy liquids
    "Bioethanol": "L",
    "Biodiesel ME": "L",
    "Biodiesel ME (from used cooking oil)": "L",
    "Biodiesel ME (from tallow)": "L",
    "Biodiesel HVO": "L",
    "Biopropane": "L",
    "Development diesel": "L",
    "Development petrol": "L",
    "Off road biodiesel": "L",
    "Methanol (bio)": "L",
    "Avtur (renewable)": "L",
    # Solid fuels and biomass -> kg
    "Coal (industrial)": "kg",
    "Coal (electricity generation)": "kg",
    "Coal (domestic)": "kg",
    "Coal (electricity generation - home produced coal only)": "kg",
    "Coking coal": "kg",
    "Petroleum coke": "kg",
    "Refinery miscellaneous": "kg",
    "Wood logs": "kg",
    "Wood chips": "kg",
    "Wood pellets": "kg",
    "Grass/straw": "kg",
    "Landfill gas": "kg",
    # Water - use L
    "Water supply": "L",
    "Water treatment": "L",
}


def _format_decimal(value: Decimal) -> str:
    normalized = format(value.normalize(), "f")
    if "." in normalized:
        normalized = normalized.rstrip("0").rstrip(".")
    return normalized or "0"


def normalize_usage_uom_and_factor(
    usage_uom: str,
    ghg_factor: str,
    fuel_name: str = "",
    level_1: str = "",
) -> tuple[str, str]:
    """
    Normalize the usage UOM for the Vertex EF database.

    Steps applied in order:
      1. Convert DEFRA `tonnes` to `kg` (divides factor by 1000).
      2. Normalize transport units to the platform identifiers used by the
         resolver (`mi` -> `km`, `ton-km` -> `kg.km`).
      3. Replace energy-based UOMs (kWh, GJ) with the appropriate physical UOM
         (kg, L, or m^3) based on fuel_name. No factor conversion is performed
         because the UOM is used only as an identifier for EF matching in Vertex.

    Examples:
      tonnes, 3033.38067 -> kg, 3.03338067
      kWh,    0.24107    -> m^3, 0.24107   (for Butane)
      GJ,     5.05961    -> L,   5.05961   (for Biodiesel ME)
    """
    uom_code = get_uom_code(usage_uom)
    factor = str(ghg_factor or "").strip()

    fuel = (fuel_name or "").strip()
    level1 = (level_1 or "").strip()

    # Step 1: tonnes -> kg conversion (factor is divided by 1000)
    if uom_code == "t" and factor:
        try:
            converted = Decimal(factor) / Decimal("1000")
            return "kg", _format_decimal(converted)
        except (InvalidOperation, ValueError):
            return "kg", factor

    # Step 2: Normalize transport units to the API-facing UOMs seen in Vertex.
    if uom_code == "mi" and level1 in {
        "Passenger vehicles",
        "Business travel- land",
        "Managed assets- vehicles",
        "Delivery vehicles",
        "Freighting goods",
        "SECR kWh pass & delivery vehs",
        "SECR kWh UK electricity for EVs",
        "UK electricity for EVs",
        "UK electricity T&D for EVs",
    }:
        return "km", factor

    if uom_code == "ton-km":
        return "kg.km", factor

    # Step 3: Force kg for fuels where Vertex only has kg (not even L)
    if fuel in _FORCE_KG_FUELS:
        return "kg", factor

    # Step 4: Replace UOMs not available in Vertex (kWh, GJ, etc.)
    if uom_code not in _VERTEX_ALLOWED_UOMS and uom_code:
        fallback = _FUEL_UOM_FALLBACK.get(fuel, "kg")
        return fallback, factor

    return uom_code, factor
