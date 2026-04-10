# apply_taxonomy_names.ps1
#
# Reads defra_2025_stationary_combustion_corrected.csv and rewrites the
# EST column with canonical taxonomy names, adding taxonomy_level1,
# taxonomy_level2, taxonomy_status, and defra_original_label columns.
#
# Output: output/defra_2025_stationary_combustion_taxonomy_mapped.csv

$inputFile  = Join-Path $PSScriptRoot "output\defra_2025_stationary_combustion_corrected.csv"
$outputFile = Join-Path $PSScriptRoot "output\defra_2025_stationary_combustion_taxonomy_mapped.csv"

# ── Mapping table ─────────────────────────────────────────────────────────────
# Each entry: defra_label => @{ l1; l2; match }
# match: "exact" | "approximate" | "no_match"
$mapping = @{
    # Gaseous fuels
    "Butane"                                                    = @{ l1 = "Butane";                  l2 = "";                       match = "exact" }
    "CNG"                                                       = @{ l1 = "CompressedNaturalGas";    l2 = "";                       match = "exact" }
    "LNG"                                                       = @{ l1 = "LiquefiedNaturalGas";     l2 = "";                       match = "exact" }
    "LPG"                                                       = @{ l1 = "LiquefiedPetroleumGas";   l2 = "";                       match = "exact" }
    "Natural gas"                                               = @{ l1 = "NaturalGas";              l2 = "";                       match = "exact" }
    "Natural gas (100% mineral blend)"                          = @{ l1 = "NaturalGas";              l2 = "";                       match = "approximate" }
    "Other petroleum gas"                                       = @{ l1 = "OtherPetroleumGas";       l2 = "";                       match = "no_match" }
    "Propane"                                                   = @{ l1 = "Propane";                 l2 = "";                       match = "exact" }
    # Liquid fuels
    "Aviation spirit"                                           = @{ l1 = "AviationGasoline";        l2 = "";                       match = "exact" }
    "Aviation turbine fuel"                                     = @{ l1 = "Kerosene";                l2 = "";                       match = "approximate" }
    "Burning oil"                                               = @{ l1 = "HeatingOil";              l2 = "";                       match = "approximate" }
    "Diesel (average biofuel blend)"                            = @{ l1 = "Diesel";                  l2 = "";                       match = "approximate" }
    "Diesel (100% mineral diesel)"                              = @{ l1 = "Diesel";                  l2 = "";                       match = "approximate" }
    "Fuel oil"                                                  = @{ l1 = "FuelOil";                 l2 = "";                       match = "exact" }
    "Gas oil"                                                   = @{ l1 = "GasOil";                  l2 = "";                       match = "exact" }
    "Lubricants"                                                = @{ l1 = "LubricantOil";            l2 = "";                       match = "exact" }
    "Naphtha"                                                   = @{ l1 = "Naphtha";                 l2 = "";                       match = "exact" }
    "Petrol (average biofuel blend)"                            = @{ l1 = "Petrol";                  l2 = "";                       match = "approximate" }
    "Petrol (100% mineral petrol)"                              = @{ l1 = "Petrol";                  l2 = "";                       match = "approximate" }
    "Processed fuel oils - residual oil"                        = @{ l1 = "FuelOil";                 l2 = "";                       match = "approximate" }
    "Processed fuel oils - distillate oil"                      = @{ l1 = "GasOil";                  l2 = "";                       match = "approximate" }
    "Refinery miscellaneous"                                    = @{ l1 = "RefineryGas";             l2 = "";                       match = "approximate" }
    "Waste oils"                                                = @{ l1 = "UsedOil";                 l2 = "";                       match = "exact" }
    "Marine gas oil"                                            = @{ l1 = "MarineGasOil";            l2 = "";                       match = "no_match" }
    "Marine fuel oil"                                           = @{ l1 = "MarineFuelOil";           l2 = "";                       match = "no_match" }
    # Solid fuels
    "Coal (industrial)"                                         = @{ l1 = "Coal";                    l2 = "Bituminous";             match = "approximate" }
    "Coal (electricity generation)"                             = @{ l1 = "Coal";                    l2 = "Bituminous";             match = "approximate" }
    "Coal (domestic)"                                           = @{ l1 = "Coal";                    l2 = "Anthracite";             match = "approximate" }
    "Coking coal"                                               = @{ l1 = "CokeMixedIndustrial";     l2 = "";                       match = "approximate" }
    "Petroleum coke"                                            = @{ l1 = "PetCoke";                 l2 = "";                       match = "exact" }
    "Coal (electricity generation - home produced coal only)"   = @{ l1 = "Coal";                    l2 = "Bituminous";             match = "approximate" }
    # Bioenergy
    "Bioethanol"                                                = @{ l1 = "Biogasoline";             l2 = "";                       match = "approximate" }
    "Biodiesel ME"                                              = @{ l1 = "Biodiesel";               l2 = "";                       match = "exact" }
    "Biomethane (compressed)"                                   = @{ l1 = "CompressedNaturalGas";    l2 = "";                       match = "approximate" }
    "Biodiesel ME (from used cooking oil)"                      = @{ l1 = "Biodiesel";               l2 = "";                       match = "approximate" }
    "Biodiesel ME (from tallow)"                                = @{ l1 = "Biodiesel";               l2 = "";                       match = "approximate" }
    "Biodiesel HVO"                                             = @{ l1 = "BiodieselHVO";            l2 = "";                       match = "no_match" }
    "Biopropane"                                                = @{ l1 = "Biopropane";              l2 = "";                       match = "no_match" }
    "Development diesel"                                        = @{ l1 = "DevelopmentDiesel";       l2 = "";                       match = "no_match" }
    "Development petrol"                                        = @{ l1 = "DevelopmentPetrol";       l2 = "";                       match = "no_match" }
    "Off road biodiesel"                                        = @{ l1 = "Biodiesel";               l2 = "";                       match = "approximate" }
    "Biomethane (liquified)"                                    = @{ l1 = "LiquefiedNaturalGas";     l2 = "";                       match = "approximate" }
    "Methanol (bio)"                                            = @{ l1 = "Methanol";                l2 = "";                       match = "no_match" }
    "Avtur (renewable)"                                         = @{ l1 = "SustainableAviationFuel"; l2 = "";                       match = "no_match" }
    # Biomass
    "Wood logs"                                                 = @{ l1 = "Biomass";                 l2 = "Wood";                   match = "exact" }
    "Wood chips"                                                = @{ l1 = "Biomass";                 l2 = "Wood";                   match = "exact" }
    "Wood pellets"                                              = @{ l1 = "Biomass";                 l2 = "Wood";                   match = "exact" }
    "Grass/straw"                                               = @{ l1 = "Biomass";                 l2 = "AgriculturalByproducts"; match = "exact" }
    "Biogas"                                                    = @{ l1 = "Biogas";                  l2 = "";                       match = "exact" }
    "Landfill gas"                                              = @{ l1 = "LandfillGas";             l2 = "";                       match = "exact" }
    # Electricity
    "Electricity: UK"                                           = @{ l1 = "ElectricPower";           l2 = "";                       match = "exact" }
}

$statusMap = @{
    "exact"       = "MAPPED"
    "approximate" = "APPROXIMATE_MATCH"
    "no_match"    = "NEW_TAXONOMY_REQUIRED"
}

function Build-EST($l1, $l2) {
    if ($l2) { return "StationaryCombustion_${l1}_${l2}" }
    return "StationaryCombustion_${l1}"
}

# ── Process ───────────────────────────────────────────────────────────────────
$rows = Import-Csv -Path $inputFile
$unmapped = @()
$output   = @()

foreach ($row in $rows) {
    $label = $row.'Level 3'.Trim()
    $m = $mapping[$label]

    if ($m) {
        $row.EST = Build-EST $m.l1 $m.l2
        $row | Add-Member -NotePropertyName "taxonomy_level1"      -NotePropertyValue $m.l1               -Force
        $row | Add-Member -NotePropertyName "taxonomy_level2"      -NotePropertyValue $m.l2               -Force
        $row | Add-Member -NotePropertyName "taxonomy_status"      -NotePropertyValue $statusMap[$m.match] -Force
        $row | Add-Member -NotePropertyName "defra_original_label" -NotePropertyValue $label              -Force
    } else {
        $unmapped += $label
        $row | Add-Member -NotePropertyName "taxonomy_level1"      -NotePropertyValue "" -Force
        $row | Add-Member -NotePropertyName "taxonomy_level2"      -NotePropertyValue "" -Force
        $row | Add-Member -NotePropertyName "taxonomy_status"      -NotePropertyValue "UNMAPPED" -Force
        $row | Add-Member -NotePropertyName "defra_original_label" -NotePropertyValue $label -Force
    }
    $output += $row
}

$output | Export-Csv -Path $outputFile -NoTypeInformation -Encoding UTF8

Write-Host "Done. $($output.Count) rows written to:"
Write-Host "  $outputFile"

if ($unmapped.Count -gt 0) {
    $unique = $unmapped | Sort-Object -Unique
    Write-Host "`nWARNING - $($unique.Count) unmapped Level 3 label(s):"
    $unique | ForEach-Object { Write-Host "  - $_" }
} else {
    Write-Host "`nAll Level 3 labels were mapped successfully."
}
