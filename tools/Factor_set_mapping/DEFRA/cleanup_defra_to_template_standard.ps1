param(
    [string]$InputPath = "c:\ef_set_mapping\tools\Factor_set_mapping\DEFRA\output\UK DESZN (ex-DEFRA)_2025_Full.csv",
    [string]$OutputPath = "c:\ef_set_mapping\tools\Factor_set_mapping\DEFRA\output\DEFRA_2025_Full.csv"
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

function Normalize-Blank {
    param([AllowNull()][string]$Value)

    if ($null -eq $Value) {
        return ""
    }

    $trimmed = $Value.Trim()
    if ($trimmed -in @("", "N/A", "null", "-")) {
        return ""
    }

    return $trimmed
}

function Normalize-HeatingValueType {
    param([AllowNull()][string]$ContextKey)

    $value = Normalize-Blank $ContextKey
    if ($value -in @("HHV", "LHV")) {
        return $value
    }

    return ""
}

function Normalize-UsageUom {
    param([AllowNull()][string]$UsageUom)

    $value = Normalize-Blank $UsageUom
    $map = @{
        "cubic metres"        = "m^3"
        "GJ"                  = "GJ"
        "kg"                  = "kg"
        "km"                  = "km"
        "kWh"                 = "kWh"
        "kWh (Gross CV)"      = "kWh"
        "kWh (Net CV)"        = "kWh"
        "litres"              = "L"
        "miles"               = "mi"
        "million litres"      = "megaliter"
        "passenger.km"        = "km"
        "per FTE Working Hour" = "hour"
        "Room per night"      = "room_night"
        "tonne.km"            = "ton-km"
        "tonnes"              = "t"
    }

    if ($map.ContainsKey($value)) {
        return $map[$value]
    }

    return $value
}

function Normalize-DisposalRoute {
    param([AllowNull()][string]$Route)

    $value = Normalize-Blank $Route
    $map = @{
        "Anaerobic Digestion" = "AnaerobicDigestion"
    }

    if ($map.ContainsKey($value)) {
        return $map[$value]
    }

    return $value
}

function Normalize-Country {
    param([AllowNull()][string]$Country)

    $value = Normalize-Blank $Country
    $map = @{
        "Australia"            = "Australia"
        "Belgium"              = "Belgium"
        "Brazil"               = "Brazil"
        "Canada"               = "Canada"
        "Chile"                = "Chile"
        "China"                = "China"
        "Colombia"             = "Colombia"
        "Costa Rica"           = "Costa Rica"
        "Egypt"                = "Egypt"
        "France"               = "France"
        "Germany"              = "Germany"
        "Global"               = ""
        "Hong Kong, China"     = ""
        "India"                = "India"
        "Indonesia"            = "Indonesia"
        "Italy"                = "Italy"
        "Japan"                = "Japan"
        "Jordan"               = "Jordan"
        "Korea"                = "South Korea"
        "Malaysia"             = "Malaysia"
        "Maldives"             = "Maldives"
        "Mexico"               = "Mexico"
        "Netherlands"          = "Netherlands"
        "Oman"                 = "Oman"
        "Philippines"          = "Philippines"
        "Portugal"             = "Portugal"
        "Qatar"                = "Qatar"
        "Russian Federation"   = "Russia"
        "Saudi Arabia"         = "Saudi Arabia"
        "Singapore"            = "Singapore"
        "South Africa"         = "South Africa"
        "Spain"                = "Spain"
        "Switzerland"          = "Switzerland"
        "Thailand"             = "Thailand"
        "Turkey"               = "Turkiye"
        "UK"                   = "United Kingdom"
        "UK (London)"          = "United Kingdom"
        "United Arab Emirates" = "United Arab Emirates"
        "United States"        = "USA"
        "Vietnam"              = "Vietnam"
    }

    if ($map.ContainsKey($value)) {
        return $map[$value]
    }

    return $value
}

if (-not (Test-Path -LiteralPath $InputPath)) {
    throw "Input file not found: $InputPath"
}

$rows = Import-Csv -LiteralPath $InputPath

$candidateRows = foreach ($row in $rows) {
    [ordered]@{
        "Emission Factor Name" = Normalize-Blank $row."Emission Factor Name"
        "EST" = Normalize-Blank $row.EST
        "Usage UOM" = Normalize-UsageUom $row."Usage UOM"
        "platform_ef_year" = if (Normalize-Blank $row.platform_ef_year) { Normalize-Blank $row.platform_ef_year } else { Normalize-Blank $row.Year }
        "decision_point_fuel_combustion_lifecycle" = Normalize-Blank $row.decision_point_fuel_combustion_lifecycle
        "decision_point_lifecycle_coverage_profile" = Normalize-Blank $row.decision_point_lifecycle_coverage_profile
        "decision_point_fuel_type" = Normalize-Blank $row.decision_point_fuel_type
        "decision_point_heating_value_type" = Normalize-HeatingValueType $row.Context_Key
        "decision_point_vehicle_sub_type" = Normalize-Blank $row.decision_point_vehicle_sub_type
        "decision_point_vehicle_type" = Normalize-Blank $row.decision_point_vehicle_type
        "decision_point_cabin_class" = Normalize-Blank $row.decision_point_cabin_class
        "decision_point_haul_length" = Normalize-Blank $row.decision_point_haul_length
        "decision_point_radiative_forcing" = Normalize-Blank $row.decision_point_radiative_forcing
        "decision_point_disposal_route" = Normalize-DisposalRoute $row.decision_point_disposal_route
        "decision_point_material" = Normalize-Blank $row.decision_point_material
        "decision_point_homeworking" = Normalize-Blank $row.decision_point_homeworking
        "data_asset_Business Entity_Location_Country" = Normalize-Country $row.Country
    }
}

$finalColumnOrder = @(
    "Emission Factor Name",
    "EST",
    "Usage UOM",
    "platform_ef_year",
    "decision_point_fuel_combustion_lifecycle",
    "decision_point_lifecycle_coverage_profile",
    "decision_point_fuel_type",
    "decision_point_heating_value_type",
    "decision_point_vehicle_sub_type",
    "decision_point_vehicle_type",
    "decision_point_cabin_class",
    "decision_point_haul_length",
    "decision_point_radiative_forcing",
    "decision_point_disposal_route",
    "decision_point_material",
    "decision_point_homeworking",
    "data_asset_Business Entity_Location_Country"
)

$columnsToKeep = foreach ($column in $finalColumnOrder) {
    if ($column -in @("Emission Factor Name", "EST", "Usage UOM", "platform_ef_year")) {
        $column
        continue
    }

    $hasValue = $false
    foreach ($candidateRow in $candidateRows) {
        if ($candidateRow[$column] -ne "") {
            $hasValue = $true
            break
        }
    }

    if ($hasValue) {
        $column
    }
}

$dedupeLookup = @{}
$finalRows = New-Object System.Collections.Generic.List[object]

foreach ($candidateRow in $candidateRows) {
    $keyParts = foreach ($column in $columnsToKeep) {
        $candidateRow[$column]
    }
    $key = $keyParts -join [char]31
    if ($dedupeLookup.ContainsKey($key)) {
        continue
    }

    $dedupeLookup[$key] = $true

    $orderedRow = [ordered]@{}
    foreach ($column in $columnsToKeep) {
        $orderedRow[$column] = $candidateRow[$column]
    }

    $finalRows.Add([pscustomobject]$orderedRow)
}

$outputDirectory = Split-Path -Parent $OutputPath
if (-not (Test-Path -LiteralPath $outputDirectory)) {
    throw "Output directory not found: $outputDirectory"
}

$finalRows | Export-Csv -LiteralPath $OutputPath -NoTypeInformation -Encoding UTF8

Write-Host "Wrote $($finalRows.Count) rows to $OutputPath"
Write-Host "Columns: $($columnsToKeep -join ', ')"
