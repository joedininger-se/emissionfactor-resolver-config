"""
Rule 03 - Emission Factor Name
Generates the platform display name for each emission factor row.

Vertex-aligned examples:
  EPAEFHub - 2025 - Coal and Coke - Anthracite
  EPAEFHub - 2025 - Natural Gas - Natural Gas
  EPAEFHub - 2025 - Petroleum Products - Motor Gasoline
  EPAEFHub - 2025 - Biomass Fuels - Liquid - Biodiesel (100%)
  EPAEFHub - 2025 - Personal Transport - Air Travel - Short Haul (< 300 miles)
  EPAEFHub - 2025 - Freight Transport - Aircraft
  EPAEFHub - 2025 - Blended Refrigerants - R-407A
  EPAEFHub - 2025 - Steam & Heat - District heating
"""

SOURCE = "EPAEFHub"


def apply_emission_factor_name(fuel_category: str, fuel_type: str, year: int | str = 2025) -> str:
    """
    Build the emission factor name string.

    Parameters
    ----------
    fuel_category : str
        The EPA sub-category (e.g. "Coal and Coke", "Petroleum Products").
    fuel_type : str
        The specific fuel name (e.g. "Anthracite", "Motor Gasoline").
    year : int or str
        Publication year of the EPA EF Hub file (default 2025).

    Returns
    -------
    str
        Platform display name in the format:
        "EPAEFHub - {year} - {fuel_category} - {fuel_type}"

        For multi-level categories, the category segment may already contain the
        flattened Vertex label, such as "Freight Transport" or
        "Blended Refrigerants".
    """
    if not fuel_category or not fuel_type:
        raise ValueError(
            f"Cannot build emission factor name: "
            f"fuel_category={fuel_category!r}, fuel_type={fuel_type!r}"
        )
    return f"{SOURCE} - {year} - {fuel_category} - {fuel_type}"
