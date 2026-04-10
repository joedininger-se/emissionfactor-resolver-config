"""
Rule 02 - Fuel Category
Returns the EPA sub-category name carried forward from the most recent
sub-category header row encountered during CSV parsing.

Sub-category header rows have a fuel name in column C but no numeric values
in the factor columns. The parser detects these and carries the value forward
to all subsequent fuel data rows until the next sub-category header.
"""

# Canonical sub-category names exactly as they appear in the EPA source file.
# The Kraft Pulping Liquor header spans two lines in the CSV; both variants
# are listed so the parser can normalise to the canonical form.
KNOWN_CATEGORIES = {
    # Solid
    "Coal and Coke",
    "Other Fuels - Solid",
    "Biomass Fuels - Solid",
    # Gaseous
    "Natural Gas",
    "Other Fuels - Gaseous",
    "Biomass Fuels - Gaseous",
    # Liquid
    "Petroleum Products",
    "Biomass Fuels - Liquid",
    "Biomass Fuels - Kraft Pulping Liquor, by Wood Furnish",
    "Biomass Fuels - Kraft Pulping Liquor",
}

# Normalise the multi-line Kraft header to a clean single-line form
KRAFT_CANONICAL = "Biomass Fuels - Kraft Pulping Liquor"
KRAFT_VARIANTS = {
    "Biomass Fuels - Kraft Pulping Liquor, by Wood Furnish",
    "Biomass Fuels -\nKraft Pulping Liquor, by Wood Furnish",
    "Biomass Fuels - Kraft Pulping Liquor",
}


def normalise_category(raw: str) -> str:
    """
    Normalise a raw sub-category string to its canonical form.
    Strips whitespace and collapses Kraft Pulping Liquor variants.
    """
    cleaned = " ".join(raw.split())  # collapse all whitespace including newlines
    if cleaned in KRAFT_VARIANTS or "Kraft Pulping Liquor" in cleaned:
        return KRAFT_CANONICAL
    return cleaned


def is_category_header(fuel_type_cell: str, factor_cells: list) -> bool:
    """
    Determine whether a row is a sub-category header (not a data row).

    A header row has text in the fuel_type column but all factor columns
    (heat content, CO2, CH4, N2O per mmBtu, CO2, CH4, N2O per physical unit)
    are blank or non-numeric.
    """
    if not fuel_type_cell or not fuel_type_cell.strip():
        return False
    for cell in factor_cells:
        val = str(cell).strip().replace(",", "")
        try:
            float(val)
            return False  # found a numeric value — this is a data row
        except (ValueError, TypeError):
            pass
    return True


def apply_fuel_category(fuel_category: str) -> str:
    """
    Validate and return the fuel category for an output row.
    Returns the category as-is (already normalised during parsing).
    """
    if not fuel_category:
        raise ValueError("fuel_category is empty — parser carry-forward failed")
    return fuel_category
