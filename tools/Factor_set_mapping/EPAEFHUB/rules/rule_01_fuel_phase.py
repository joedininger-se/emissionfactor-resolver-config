"""
Rule 01 - Fuel Phase
Returns 'Solid', 'Gaseous', or 'Liquid' based on the unit-header block
the fuel row belongs to in EPA Table 1.

The phase is determined during CSV parsing by tracking which unit-header row
was most recently encountered. This module provides the canonical phase values
and a helper to detect unit-header rows.
"""

PHASE_SOLID = "Solid"
PHASE_GASEOUS = "Gaseous"
PHASE_LIQUID = "Liquid"

# Strings that appear in unit-header rows for each phase (column D of the CSV)
_SOLID_UNIT_SIGNALS = {"mmBtu per short ton", "mmBtu/short ton"}
_GASEOUS_UNIT_SIGNALS = {"mmBtu per scf", "mmBtu/scf"}
_LIQUID_UNIT_SIGNALS = {"mmBtu per gallon", "mmBtu/gallon"}

# Known sub-category headers per phase (used to validate phase carry-forward)
SOLID_CATEGORIES = {
    "Coal and Coke",
    "Other Fuels - Solid",
    "Biomass Fuels - Solid",
}
GASEOUS_CATEGORIES = {
    "Natural Gas",
    "Other Fuels - Gaseous",
    "Biomass Fuels - Gaseous",
}
LIQUID_CATEGORIES = {
    "Petroleum Products",
    "Biomass Fuels - Liquid",
    "Biomass Fuels - Kraft Pulping Liquor, by Wood Furnish",
    "Biomass Fuels - Kraft Pulping Liquor",
}


def detect_phase_from_unit_header(heat_content_unit: str) -> str | None:
    """
    Given the text in the Heat Content unit cell of a unit-header row,
    return the corresponding fuel phase string, or None if not recognised.
    """
    normalised = heat_content_unit.strip()
    if normalised in _SOLID_UNIT_SIGNALS:
        return PHASE_SOLID
    if normalised in _GASEOUS_UNIT_SIGNALS:
        return PHASE_GASEOUS
    if normalised in _LIQUID_UNIT_SIGNALS:
        return PHASE_LIQUID
    # Fallback: substring match
    lower = normalised.lower()
    if "short ton" in lower:
        return PHASE_SOLID
    if "scf" in lower:
        return PHASE_GASEOUS
    if "gallon" in lower:
        return PHASE_LIQUID
    return None


def apply_fuel_phase(fuel_phase: str) -> str:
    """
    Validate and return the fuel phase for an output row.
    Raises ValueError if the phase is not one of the three expected values.
    """
    if fuel_phase not in (PHASE_SOLID, PHASE_GASEOUS, PHASE_LIQUID):
        raise ValueError(f"Unexpected fuel phase: {fuel_phase!r}")
    return fuel_phase
