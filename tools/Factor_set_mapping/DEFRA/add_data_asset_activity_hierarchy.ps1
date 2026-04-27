# add_data_asset_activity_hierarchy.ps1
# -----------------------------------
# PowerShell implementation of the DEFRA activity hierarchy enrichment step.
#
# Input:
#   tools/Factor_set_mapping/DEFRA/output/defra_2025_mapped.csv
#
# Outputs (written to ./output/ by default):
#   - defra_2025_mapped_with_activities.csv
#   - defra_2025_mapped_with_activities_report.json
#
# Adds columns (appended):
#   - da_level_0
#   - da_level_1
#   - da_level_2
#   - da_level_3
#   - decision_point__fuel_type  (populated ONLY for Freight and Person Travel rows)
#   - country_normalized         ("Global" -> blank; normalized to Country_State.csv where possible)

param(
  [string]$InputFile = (Join-Path $PSScriptRoot "output\defra_2025_mapped.csv"),
  [string]$OutputDir = (Join-Path $PSScriptRoot "output")
)

Set-StrictMode -Version Latest

if (-not (Test-Path $InputFile)) {
  Write-Error "Input file not found: $InputFile"
  exit 1
}

New-Item -ItemType Directory -Force -Path $OutputDir | Out-Null

$countryStatePath = "c:\ef_set_mapping\reference_documentation\Country_State.csv"
$vehicleMapPath = "c:\ef_set_mapping\reference_documentation\DEFRA_vehicle_mapping.csv"
$uomsPath = "c:\ef_set_mapping\reference_documentation\UOMs 1.csv"

# ----------------------------
# Routing / constants
# ----------------------------

$LEVEL1_TO_DA_LEVEL0 = @{
  # Stationary Combustion
  "Fuels" = "Stationary Combustion"
  "Bioenergy" = "Stationary Combustion"
  "WTT- fuels" = "Stationary Combustion"
  "WTT- bioenergy" = "Stationary Combustion"

  # OffSitePurchasedPower
  "UK electricity" = "OffSitePurchasedPower"
  "UK electricity for EVs" = "OffSitePurchasedPower"
  "UK electricity T&D for EVs" = "OffSitePurchasedPower"
  "SECR kWh UK electricity for EVs" = "OffSitePurchasedPower"
  "WTT- UK electricity" = "OffSitePurchasedPower"
  "Managed assets- electricity" = "OffSitePurchasedPower"
  "Heat and steam" = "OffSitePurchasedPower"
  "WTT- heat and steam" = "OffSitePurchasedPower"
  "Transmission and distribution" = "OffSitePurchasedPower"

  # Person Travel
  "Business travel- air" = "Person Travel"
  "WTT- business travel- air" = "Person Travel"
  "Business travel- land" = "Person Travel"
  "WTT- pass vehs & travel- land" = "Person Travel"
  "Business travel- sea" = "Person Travel"
  "WTT- business travel- sea" = "Person Travel"
  "Passenger vehicles" = "Person Travel"
  "Managed assets- vehicles" = "Person Travel"
  "SECR kWh pass & delivery vehs" = "Person Travel"
  "Hotel stay" = "Person Travel"

  # Freight and Transportation
  "Freighting goods" = "Freight and Transportation"
  "Delivery vehicles" = "Freight and Transportation"
  "WTT- delivery vehs & freight" = "Freight and Transportation"

  # Waste
  "Waste disposal" = "Waste"

  # Refrigerants
  "Refrigerant & other" = "Refrigerants and Fugitive Gases"

  # Remapped / new roots
  "Material use" = "Waste"                 # per request: map Material use under Waste for now
  "Water supply" = "Water"                 # per request: Water is a root (L0) in EST
  "Water treatment" = "Waste_Wastewater"   # per request: wastewater -> Waste_Wastewater in file (EST)
  "Outside of scopes" = "Outside of scopes" # per request: add hierarchy instead of gap-labeling

  # Employee commuting
  "Homeworking" = "EmployeeCommuting"
}

$DEFRA_FUEL_TO_DA = @{
  # Gaseous fuels
  "Butane" = @("Butane","")
  "CNG" = @("CompressedNaturalGas","")
  "LNG" = @("LiquefiedNaturalGas","")
  "LPG" = @("LiquefiedPetroleumGas","")
  "Natural gas" = @("NaturalGas","")
  "Natural gas (100% mineral blend)" = @("NaturalGas","")
  "Other petroleum gas" = @("RefineryGas","")
  "Propane" = @("Propane","")

  # Liquid fuels
  "Aviation spirit" = @("AviationGasoline","")
  "Aviation turbine fuel" = @("Kerosene","")
  "Burning oil" = @("Kerosene","")
  "Diesel (average biofuel blend)" = @("Diesel","")
  "Diesel (100% mineral diesel)" = @("Diesel","")
  "Fuel oil" = @("FuelOil","")
  "Gas oil" = @("GasOil","")
  "Lubricants" = @("LubricantOil","")
  "Marine gas oil" = @("GasOil","")
  "Marine fuel oil" = @("FuelOil","")
  "Naphtha" = @("Naphtha","")
  "Petrol (average biofuel blend)" = @("Petrol","")
  "Petrol (100% mineral petrol)" = @("Petrol","")
  "Processed fuel oils - residual oil" = @("FuelOil","")
  "Processed fuel oils - distillate oil" = @("GasOil","")
  "Refinery miscellaneous" = @("RefineryGas","")
  "Waste oils" = @("UsedOil","")

  # Solid fuels
  "Coal (industrial)" = @("Coal","Bituminous")
  "Coal (electricity generation)" = @("Coal","Bituminous")
  "Coal (domestic)" = @("Coal","Bituminous")
  "Coal (electricity generation - home produced coal only)" = @("Coal","Bituminous")
  "Coking coal" = @("CokeMixedIndustrial","")
  "Petroleum coke" = @("PetCoke","")

  # Bioenergy
  "Bioethanol" = @("Biogasoline","")
  "Biodiesel ME" = @("Biodiesel","")
  "Biodiesel ME (from used cooking oil)" = @("Biodiesel","")
  "Biodiesel ME (from tallow)" = @("Biodiesel","")
  "Biodiesel HVO" = @("Biodiesel","")
  "Biomethane (compressed)" = @("Biogas","")
  "Biomethane (liquified)" = @("Biogas","")
  "Biopropane" = @("BioLiquefiedPetroleumGas","")
  "Development diesel" = @("Biodiesel","")
  "Development petrol" = @("Biogasoline","")
  "Off road biodiesel" = @("Biodiesel","")
  "Methanol (bio)" = @("Biogasoline","")
  "Avtur (renewable)" = @("Biodiesel","")
  "Wood logs" = @("Biomass","Wood")
  "Wood chips" = @("Biomass","Wood")
  "Wood pellets" = @("Biomass","Wood")
  "Grass/straw" = @("Biomass","AgriculturalByproducts")
  "Biogas" = @("Biogas","")
  "Landfill gas" = @("LandfillGas","")
}

$HAUL_LENGTH_MAP = @{
  "Domestic, to/from UK" = "ShortHaul"
  "Short-haul, to/from UK" = "ShortHaul"
  "Long-haul, to/from UK" = "LongHaul"
  "International, to/from non-UK" = "LongHaul"
}

$CABIN_CLASS_MAP = @{
  "Average passenger" = "AveragePassenger"
  "Economy class" = "Economy"
  "Premium economy class" = "PremiumEconomy"
  "Business class" = "Business"
  "First class" = "FirstClass"
}

$WASTE_MATERIAL_TO_DA = @{
  "Aggregates" = "ConstructionMaterialInert"
  "Average construction" = "ConstructionMaterialInert"
  "Asbestos" = "IndustrialHazardousWaste"
  "Asphalt" = "ConstructionMaterialInert"
  "Bricks" = "ConstructionMaterialInert"
  "Concrete" = "ConstructionMaterialInert"
  "Insulation" = "ConstructionMaterialInert"
  "Metals" = "Metals"
  "Mineral oil" = "IndustrialHazardousWaste"
  "Plasterboard" = "ConstructionMaterialInert"
  "Soils" = "ConstructionMaterialInert"
  "Tyres" = "MixedRecyclables"
  "Wood" = "Wood"

  "Books" = "Paper"
  "Glass" = "Glass"
  "Clothing" = "MixedRecyclables"
  "Food and drink" = "Organics"
  "Garden waste" = "Organics"
  "Mixed MSW" = "MixedMunicipalSolidWaste"
  "Electrical items - fridges and freezers" = "ElectricalItems"
  "Electrical items - large" = "ElectricalItems"
  "Electrical items - IT" = "ElectricalItems"
  "Electrical items - small" = "ElectricalItems"
  "Paper and board: board" = "Cardboard"
  "Paper and board: mixed" = "Paper"
  "Paper and board: paper" = "Paper"
  "Plastics: average plastics" = "Plastics"
  "Plastics: average plastic film" = "Plastics"
  "Plastics: average plastic rigid" = "Plastics"
  "Plastics: HDPE (incl. forming)" = "Plastics"
  "Plastics: LDPE and LLDPE (incl. forming)" = "Plastics"
  "Plastics: PET (incl. forming)" = "Plastics"
  "Plastics: PP (incl. forming)" = "Plastics"
  "Plastics: PS (incl. forming)" = "Plastics"
  "Plastics: PVC (incl. forming)" = "Plastics"
  "Metal: aluminium cans and foil (excl. forming)" = "Metals"
  "Metal: mixed cans" = "Metals"
  "Metal: scrap metal" = "Metals"
  "Metal: steel cans" = "Metals"

  # Additional DEFRA labels observed in output
  "Organic: food and drink waste" = "Organics"
  "Organic: garden waste" = "Organics"
  "Organic: mixed food and garden waste" = "Organics"
  "WEEE - large" = "ElectricalItems"
  "WEEE - mixed" = "ElectricalItems"
  "WEEE - fridges and freezers" = "ElectricalItems"
  "WEEE - small" = "ElectricalItems"
  "Batteries" = "IndustrialHazardousWaste"
  "Household residual waste" = "MixedMunicipalSolidWaste"
  "Commercial and industrial waste" = "MixedMunicipalSolidWaste"
}

$DISPOSAL_ROUTE_CANONICAL = @{
  "Re-use" = "Reuse"
  "Open-loop" = "Open-loop recycling"
  "Closed-loop" = "Closed-loop recycling"
  "Incineration with Energy Recovery" = "Incineration"
  "Anaerobic digestion" = "Anaerobic Digestion"
}

$DISPOSAL_ROUTE_TO_DA = @{
  "Landfill" = "Landfill"
  "Open-loop recycling" = "Recycled"
  "Closed-loop recycling" = "Recycled"
  "Incineration" = "Incinerated"
  "Composting" = "Composted"
  "Anaerobic Digestion" = "AnaerobicDigestion"
  "Reuse" = "Recycled"
  "Recycling" = "Recycled"
}

$COUNTRY_NORMALIZATION = @{
  "Global" = ""
  "UK" = "United Kingdom"
  "UK (London)" = "United Kingdom"
  "Hong Kong, China" = "China"
  "Macau, China" = "China"
  "Taiwan, China" = "Taiwan (Chinese Taipei)"
  "Korea" = "South Korea"
  "Russian Federation" = "Russia"
  "United States" = "USA"
  "Turkey" = "Turkiye"
  "Fiji" = "Fiji Islands"
}

$FUEL_TYPE_VALUES = @(
  "Diesel","Petrol","CNG","LPG","Hybrid","Plug-in Hybrid Electric Vehicle","Battery Electric Vehicle","Unknown"
)

$DEFRA_TO_API_VEHICLE_TYPE = @{
  "Car" = "PassengerCar"
  "HGV" = "HeavyDutyTruck"
  "Van / LGV" = "LightDutyTruck"
  "Taxi" = "PassengerCar"
  "Ferry" = "MarineVessel"
  "Ship" = "MarineVessel"
  "Motorcycle" = "Motorcycle"
  "Bus" = "Bus"
  "Rail" = "Rail"
  "Aircraft" = "Aircraft"
  "N/A" = ""
}

$TRANSPORT_QUALIFIER_LEVEL1 = @(
  "Passenger vehicles",
  "Managed assets- vehicles",
  "Freighting goods",
  "Delivery vehicles",
  "Business travel- land",
  "WTT- business travel- land",
  "WTT- delivery vehs & freight",
  "WTT- pass vehs & travel- land",
  "UK electricity for EVs",
  "UK electricity T&D for EVs",
  "SECR kWh UK electricity for EVs",
  "SECR kWh pass & delivery vehs"
)

$TRANSPORT_QUALIFIER_VALUES = @(
  "Diesel","Petrol","CNG","LPG","Hybrid","Unknown",
  "Battery Electric Vehicle","Plug-in Hybrid Electric Vehicle",
  "0% Laden","50% Laden","100% Laden","Average laden","Average ladened"
)

$WASTE_ROUTE_SUFFIXES = @(
  "Landfill","Open-loop","Closed-loop","Re-use","Composting",
  "Anaerobic digestion","Incineration with Energy Recovery"
)

function Nz([object]$x) {
  if ($null -eq $x) { return "" }
  return [string]$x
}

function Inc([hashtable]$ht, [string]$key) {
  if (-not $key) { return }
  if ($ht.ContainsKey($key)) { $ht[$key] = [int]$ht[$key] + 1 }
  else { $ht[$key] = 1 }
}

# ----------------------------
# UOM code lookup (from UOMs 1.csv)
# Mirrors tools/Factor_set_mapping/shared/uom_lookup.py behavior.
# ----------------------------

$UOM_ALIASES = @{
  # DEFRA labels
  "tonnes" = "t"
  "litres" = "L"
  "kWh (Net CV)" = "kWh"
  "kWh (Gross CV)" = "kWh"
  "cubic metres" = "m^3"
  "miles" = "mi"
  "Room per night" = "room_night"
  "per FTE Working Hour" = "hour"
  "million litres" = "megaliter"   # 1 ML = 1 megaliter
  "tonne.km" = "ton-km"            # Metric Ton-Kilometer
  "passenger.km" = "km"            # best available code in UOMs 1.csv
}

# Allowed UOMs we can pass through to the resolver/API layer.
$VERTEX_ALLOWED_UOMS = @("kg", "L", "m^3", "km", "kg.km", "room_night", "hour")

# Fuels where Vertex ONLY has kg (not even L). For these, force kg regardless of input UOM.
$FORCE_KG_FUELS = @(
  "Biogas",
  "Biomethane (compressed)",
  "Biomethane (liquified)",
  "Refinery miscellaneous"
)

# Fuel/material name -> preferred physical UOM when energy UOM (kWh, GJ) is not available in Vertex.
# Based on what UOMs are actually available in Vertex for each fuel type.
# Natural gas is a special case: the live resolver run showed kg and m^3, not L.
$FUEL_UOM_FALLBACK = @{
  # Gaseous fuels
  "Butane" = "L"
  "CNG" = "L"
  "LNG" = "L"
  "LPG" = "L"
  "Natural gas" = "m^3"
  "Natural gas (100% mineral blend)" = "m^3"
  "Other petroleum gas" = "L"
  "Propane" = "L"
  # Biogas/Biomethane - Vertex only has kg
  "Biogas" = "kg"
  "Biomethane (compressed)" = "kg"
  # Liquid fuels
  "Aviation spirit" = "L"
  "Aviation turbine fuel" = "L"
  "Burning oil" = "L"
  "Diesel (average biofuel blend)" = "L"
  "Diesel (100% mineral diesel)" = "L"
  "Fuel oil" = "L"
  "Gas oil" = "L"
  "Lubricants" = "L"
  "Marine gas oil" = "L"
  "Marine fuel oil" = "L"
  "Naphtha" = "L"
  "Petrol (average biofuel blend)" = "L"
  "Petrol (100% mineral petrol)" = "L"
  "Processed fuel oils - residual oil" = "L"
  "Processed fuel oils - distillate oil" = "L"
  "Waste oils" = "L"
  # Biomethane (liquified) - Vertex only has kg
  "Biomethane (liquified)" = "kg"
  # Bioenergy liquids
  "Bioethanol" = "L"
  "Biodiesel ME" = "L"
  "Biodiesel ME (from used cooking oil)" = "L"
  "Biodiesel ME (from tallow)" = "L"
  "Biodiesel HVO" = "L"
  "Biopropane" = "L"
  "Development diesel" = "L"
  "Development petrol" = "L"
  "Off road biodiesel" = "L"
  "Methanol (bio)" = "L"
  "Avtur (renewable)" = "L"
  # Solid fuels and biomass
  "Coal (industrial)" = "kg"
  "Coal (electricity generation)" = "kg"
  "Coal (domestic)" = "kg"
  "Coal (electricity generation - home produced coal only)" = "kg"
  "Coking coal" = "kg"
  "Petroleum coke" = "kg"
  "Refinery miscellaneous" = "kg"
  "Wood logs" = "kg"
  "Wood chips" = "kg"
  "Wood pellets" = "kg"
  "Grass/straw" = "kg"
  "Landfill gas" = "kg"
  # Water - use L
  "Water supply" = "L"
  "Water treatment" = "L"
}

$UOM_LOOKUP = @{}
if (Test-Path $uomsPath) {
  $uomRows = Import-Csv -Path $uomsPath
  foreach ($r in $uomRows) {
    $name = (Nz $r.Uom_Name).Trim()
    $code = (Nz $r.Uom_Code).Trim()
    if ($name -and $code) { $UOM_LOOKUP[$name.ToLowerInvariant()] = $code }
    if ($code) { $UOM_LOOKUP[$code.ToLowerInvariant()] = $code } # allow pass-through for exact codes
  }
}

function Get-UomCode([string]$label) {
  $u = (Nz $label).Trim()
  if (-not $u) { return "" }

  if ($UOM_ALIASES.ContainsKey($u)) { return $UOM_ALIASES[$u] }
  $lower = $u.ToLowerInvariant()
  foreach ($k in $UOM_ALIASES.Keys) {
    if ($k.ToLowerInvariant() -eq $lower) { return $UOM_ALIASES[$k] }
  }
  if ($UOM_LOOKUP.ContainsKey($lower)) { return $UOM_LOOKUP[$lower] }
  return ""
}

function Normalize-UsageUomAndFactor([string]$usageUom, [string]$factor, [string]$fuelName = "", [string]$level1 = "") {
  $uomCode = Get-UomCode $usageUom
  $rawFactor = (Nz $factor).Trim()
  $fuel = (Nz $fuelName).Trim()
  $levelOne = (Nz $level1).Trim()

  # Step 1: tonnes -> kg conversion (factor divided by 1000)
  if ($uomCode -eq "t" -and $rawFactor) {
    $parsed = 0.0
    if (-not [double]::TryParse($rawFactor, [System.Globalization.NumberStyles]::Float, [System.Globalization.CultureInfo]::InvariantCulture, [ref]$parsed)) {
      return @("kg", $rawFactor)
    }
    $converted = $parsed / 1000.0
    return @("kg", $converted.ToString("0.############################", [System.Globalization.CultureInfo]::InvariantCulture))
  }

  # Step 2: Normalize transport units to the API-facing UOMs seen in Vertex.
  if ($uomCode -eq "mi" -and @(
      "Passenger vehicles",
      "Business travel- land",
      "Managed assets- vehicles",
      "Delivery vehicles",
      "Freighting goods",
      "SECR kWh pass & delivery vehs",
      "SECR kWh UK electricity for EVs",
      "UK electricity for EVs",
      "UK electricity T&D for EVs"
    ) -contains $levelOne) {
    return @("km", $rawFactor)
  }

  if ($uomCode -eq "ton-km") {
    return @("kg.km", $rawFactor)
  }

  # Step 3: Force kg for fuels where Vertex only has kg (not even L)
  if ($FORCE_KG_FUELS -contains $fuel) {
    return @("kg", $rawFactor)
  }

  # Step 4: Replace UOMs not available in Vertex (kWh, GJ, etc.)
  if ($uomCode -and ($VERTEX_ALLOWED_UOMS -notcontains $uomCode)) {
    $fallback = if ($FUEL_UOM_FALLBACK.ContainsKey($fuel)) { $FUEL_UOM_FALLBACK[$fuel] } else { "kg" }
    return @($fallback, $rawFactor)
  }

  return @($uomCode, $rawFactor)
}

function Normalize-VehicleType([string]$vehicleType) {
  $value = (Nz $vehicleType).Trim()
  if (-not $value) { return "" }
  if ($DEFRA_TO_API_VEHICLE_TYPE.ContainsKey($value)) { return $DEFRA_TO_API_VEHICLE_TYPE[$value] }
  return $value
}

function Normalize-FuelType([string]$value) {
  $v = (Nz $value).Trim()
  if (-not $v -or $v -eq "N/A") { return "" }
  if ($v -eq "Plug-in Hybrid Electric Vehicle") { return "PHEV" }
  if ($v -eq "Battery Electric Vehicle") { return "BEV" }
  return $v
}

function Append-Suffix([string]$baseName, [string]$suffix) {
  $base = (Nz $baseName).Trim()
  $end = (Nz $suffix).Trim()
  if (-not $end) { return $base }
  if ($base -eq $end -or $base.EndsWith(" - $end")) { return $base }
  return "$base - $end"
}

function Get-WasteSuffix($row) {
  $columnText = (Nz $row.'Column Text').Trim()
  if ($WASTE_ROUTE_SUFFIXES -contains $columnText) {
    return $columnText
  }

  switch ((Nz $row.'Disposal Route').Trim()) {
    "Reuse" { return "Re-use" }
    "Open-loop recycling" { return "Open-loop" }
    "Closed-loop recycling" { return "Closed-loop" }
    "Incineration" { return "Incineration with Energy Recovery" }
    "Anaerobic Digestion" { return "Anaerobic digestion" }
    default { return (Nz $row.'Disposal Route').Trim() }
  }
}

function Get-MaterialUseSuffix($row) {
  return (Nz $row.'Column Text').Trim()
}

function Get-RefrigerantSuffix($row) {
  return (Nz $row.'Column Text').Trim()
}

function Get-TransportSuffix($row) {
  foreach ($candidate in @((Nz $row.'Column Text').Trim(), (Nz $row.'Level 4').Trim())) {
    if ($TRANSPORT_QUALIFIER_VALUES -contains $candidate) {
      if ($candidate -eq "Average ladened") { return "Average laden" }
      return $candidate
    }
  }
  return ""
}

function Normalize-EmissionFactorName($row, [string]$baseName) {
  $name = (Nz $baseName).Trim()
  if (-not $name) { return "" }

  $level1 = (Nz $row.'Level 1').Trim()
  if ($level1 -eq "Waste disposal") {
    return Append-Suffix $name (Get-WasteSuffix $row)
  }

  if ($level1 -eq "Material use") {
    return Append-Suffix $name (Get-MaterialUseSuffix $row)
  }

  if ($level1 -eq "Refrigerant & other") {
    return Append-Suffix $name (Get-RefrigerantSuffix $row)
  }

  $level2 = (Nz $row.'Level 2').Trim()
  if (
    $level1 -in @("Business travel- air","WTT- business travel- air") -or
    (($level1 -in @("Freighting goods","WTT- delivery vehs & freight")) -and $level2.ToLower().Contains("flight"))
  ) {
    $rfSuffix = (Nz $row.'Column Text').Trim()
    if ($rfSuffix -in @("With RF","Without RF")) {
      return Append-Suffix $name $rfSuffix
    }
    return $name
  }

  if ($TRANSPORT_QUALIFIER_LEVEL1 -contains $level1) {
    if ($level1 -eq "UK electricity for EVs" -and $name.StartsWith("UK electricity for EVs")) {
      $name = $name -replace "^UK electricity for EVs", "SECR kWh UK electricity for EVs"
    }
    return Append-Suffix $name (Get-TransportSuffix $row)
  }

  return $name
}

function Extract-TransportFuelType($row) {
  # Populate ONLY when the value is one of the known DEFRA fuel labels.
  # (Air travel uses Level 4 for cabin class, so we must not treat it as fuel.)
  $l4 = (Nz $row.'Level 4').Trim()
  if ($l4 -and ($FUEL_TYPE_VALUES -contains $l4)) {
    return Normalize-FuelType $l4
  }
  $candidate = (Nz $row.'Column Text').Trim()
  if ($candidate -and ($FUEL_TYPE_VALUES -contains $candidate)) {
    return Normalize-FuelType $candidate
  }
  return ""
}

function Match-Contains([string]$value, [object[]]$pairs) {
  $v = (Nz $value).ToLowerInvariant()
  foreach ($p in $pairs) {
    $needle = $p[0]
    $out = $p[1]
    if ($v.Contains($needle)) { return $out }
  }
  return ""
}

$BUS_SUBTYPE_MAP = @(
  @("coach","IntercityBus"),
  @("intercity","IntercityBus"),
  @("local","LocalBus")
)

$RAIL_SUBTYPE_MAP = @(
  @("national","NationalRail"),
  @("international","InternationalRail"),
  @("light rail","LightRailAndTram"),
  @("tram","LightRailAndTram"),
  @("underground","Subway"),
  @("subway","Subway")
)

$FERRY_PASSENGER_MAP = @(
  @("foot","Pedestrian Passenger"),
  @("pedestrian","Pedestrian Passenger"),
  @("car","Vehicle Passenger"),
  @("vehicle","Vehicle Passenger"),
  @("passenger with vehicle","Vehicle Passenger")
)

function Get-RefrigerantCategory([string]$level2, [string]$gasName) {
  $lvl2 = (Nz $level2).Trim()
  $name = (Nz $gasName).Trim()
  if ($lvl2.ToLowerInvariant() -eq "blends") { return "Refrigerant Blends" }
  if ($name -in @("Carbon dioxide","Methane","Nitrous oxide")) { return "Major Greenhouse Gases" }
  if ($name.StartsWith("HFC-") -or $name.StartsWith("HFO-")) { return "Hydrofluorocarbons" }
  if ($name.StartsWith("CFC-")) { return "Chlorofluorocarbons" }
  if ($name.StartsWith("HCFC-") -or $name.StartsWith("HCFO-")) { return "Hydrofluorochlorocarbons" }
  if ($name.StartsWith("PFC-") -or $name.StartsWith("Perfluoro")) { return "Fully fluorinated species" }
  if ($name -in @("Sulphur hexafluoride","Sulfur hexafluoride","SF6")) { return "Fully fluorinated species" }
  if ($name.Contains("_R-") -or $name.StartsWith("R-") -or $name.Contains("R-")) { return "Refrigerant Blends" }
  return "Miscellaneous compounds"
}

# ----------------------------
# Load reference data
# ----------------------------

$validCountries = New-Object 'System.Collections.Generic.HashSet[string]'
if (Test-Path $countryStatePath) {
  $countries = Import-Csv -Path $countryStatePath
  foreach ($c in $countries) {
    $name = (Nz $c.Country_Name).Trim()
    if ($name) { [void]$validCountries.Add($name) }
  }
}

$vehicleMap = @{}
if (Test-Path $vehicleMapPath) {
  # The file has duplicate column headers (Vehicle type appears twice), which breaks Import-Csv.
  # Parse as raw text and take the first 3 comma-separated columns:
  #   0 = RA+ vehicle type, 1 = Transportation Type, 2 = Vehicle type
  $lines = Get-Content -Path $vehicleMapPath
  for ($i = 1; $i -lt $lines.Count; $i++) {
    $line = $lines[$i]
    if (-not $line) { continue }
    $parts = $line -split ","
    if ($parts.Count -lt 3) { continue }
    $raPlus = (Nz $parts[0]).Trim()
    $transport = (Nz $parts[1]).Trim()
    $vehicle = (Nz $parts[2]).Trim()
    if ($transport) {
      $key = "$transport|$vehicle"
      $vehicleMap[$key] = $(if ($raPlus) { $raPlus } else { "Other" })
    }
  }
}

function Normalize-Country([string]$raw) {
  $c = (Nz $raw).Trim()
  if (-not $c -or $c -eq "N/A") { return "" }
  if ($COUNTRY_NORMALIZATION.ContainsKey($c)) { return $COUNTRY_NORMALIZATION[$c] }
  if ($validCountries.Contains($c)) { return $c }
  return $c
}

function Map-PersonTravel($row) {
  $level1 = (Nz $row.'Level 1').Trim()
  $level2 = (Nz $row.'Level 2').Trim()
  $level3 = (Nz $row.'Level 3').Trim()
  $level4 = (Nz $row.'Level 4').Trim()
  $vehicleType = (Nz $row.'Vehicle Type').Trim()
  $vehicleSubtype = (Nz $row.'Vehicle Sub-type').Trim()

  if ($level1 -eq "Hotel stay") { return @("Hotel","","") }

  if ($level1.ToLowerInvariant().Contains("air") -or $vehicleType -eq "Aircraft" -or $level2 -eq "Flights") {
    $da2 = $(if ($HAUL_LENGTH_MAP.ContainsKey($level3)) { $HAUL_LENGTH_MAP[$level3] } else { "" })
    $da3 = $(if ($CABIN_CLASS_MAP.ContainsKey($level4)) { $CABIN_CLASS_MAP[$level4] } else { "" })
    return @("Air",$da2,$da3)
  }

  if ($level1.ToLowerInvariant().Contains("sea") -or $vehicleType -eq "Ferry" -or $level2 -eq "Ferry") {
    $raw = $(if ($level3) { $level3 } else { $vehicleSubtype })
    $da2 = Match-Contains $raw $FERRY_PASSENGER_MAP
    return @("Ferry",$da2,"")
  }

  if ($vehicleType -eq "Bus" -or $level2 -in @("Bus","Coach")) {
    $da2 = Match-Contains $level3 $BUS_SUBTYPE_MAP
    if (-not $da2) { $da2 = "LocalBus" }
    return @("Bus",$da2,"")
  }

  if ($vehicleType -eq "Rail" -or $level2 -eq "Rail") {
    $da2 = Match-Contains $level3 $RAIL_SUBTYPE_MAP
    return @("Rail",$da2,"")
  }

  if ($vehicleType -eq "Ferry" -or $level2 -eq "Ferry") {
    $raw = $(if ($level3) { $level3 } else { $vehicleSubtype })
    $da2 = Match-Contains $raw $FERRY_PASSENGER_MAP
    return @("Ferry",$da2,"")
  }

  # Automobile
  $segment = $level3
  $key = "$vehicleType|$segment"
  $ra = $(if ($vehicleMap.ContainsKey($key)) { $vehicleMap[$key] } else { "" })
  if (-not $ra) {
    if ($vehicleType -eq "Van / LGV") { $ra = "Van" }
    elseif ($vehicleType -eq "HGV") { $ra = "Truck" }
    elseif ($vehicleType.ToLowerInvariant().StartsWith("motor")) { $ra = "Motorcycle" }
    elseif ($vehicleType -eq "Taxi") { $ra = "Taxi" }
    elseif ($vehicleType -eq "Car") { $ra = "Sedan" }
    else { $ra = "Other" }
  }
  return @("Automobile",$ra,"")
}

function Map-Freight($row) {
  $level2 = (Nz $row.'Level 2').Trim()
  $level3 = (Nz $row.'Level 3').Trim()
  $vehicleType = (Nz $row.'Vehicle Type').Trim()

  if ($level2.ToLowerInvariant().Contains("flight") -or $vehicleType -eq "Aircraft") {
    $da2 = $(if ($HAUL_LENGTH_MAP.ContainsKey($level3)) { $HAUL_LENGTH_MAP[$level3] } else { "" })
    return @("AirTransport",$da2,"")
  }
  if ($level2.ToLowerInvariant() -in @("rail","freight rail") -or $vehicleType -eq "Rail") {
    return @("RailTransport","","")
  }
  if ($level2.ToLowerInvariant() -in @("ship","cargo ship","sea tanker") -or $vehicleType -eq "Ship") {
    return @("MarineTransport","","")
  }
  return @("RoadTransport","","")
}

function Map-Stationary($row) {
  $fuel = (Nz $row.'Level 3').Trim()
  if ($DEFRA_FUEL_TO_DA.ContainsKey($fuel)) {
    $pair = $DEFRA_FUEL_TO_DA[$fuel]
    return @($pair[0], $pair[1], "")
  }
  return @("UNMATCHED_FUEL",$fuel,"")
}

function Map-Waste($row) {
  $material = (Nz $row.'Level 3').Trim()
  $da1 = $(if ($WASTE_MATERIAL_TO_DA.ContainsKey($material)) { $WASTE_MATERIAL_TO_DA[$material] } else { "UNMATCHED_MATERIAL:$material" })
  # Disposal route is decision_point_disposal_route, not EST / da_level_2
  return @($da1,"","")
}

function Map-MaterialUse($row) {
  # Material use is being temporarily mapped under Waste hierarchy (no disposal route).
  $material = (Nz $row.'Level 3').Trim()
  $da1 = $(if ($WASTE_MATERIAL_TO_DA.ContainsKey($material)) { $WASTE_MATERIAL_TO_DA[$material] } else { "UNMATCHED_MATERIAL_USE:$material" })
  return @($da1,"","")
}

function Map-WaterSupply($row) {
  # Water is a new L0 root for EST; keep it simple for now.
  return @("WaterSupply","","")
}

function Map-OutsideOfScopes($row) {
  # Outside of scopes rows represent biogenic CO2 for forecourt biofuel blends.
  # Use the same fuel taxonomy mapping as Stationary Combustion to populate da_level_1/2.
  $fuel = (Nz $row.'Level 3').Trim()
  if ($DEFRA_FUEL_TO_DA.ContainsKey($fuel)) {
    $pair = $DEFRA_FUEL_TO_DA[$fuel]
    return @($pair[0], $pair[1], "")
  }
  return @("UNMATCHED_OUTSIDE_SCOPE_FUEL:$fuel","","")
}

function Map-Refrigerant($row) {
  $lvl2 = (Nz $row.'Level 2').Trim()
  $gas = (Nz $row.'Level 3').Trim()
  $cat = Get-RefrigerantCategory $lvl2 $gas
  return @($cat,$gas,"")
}

function Map-OffSitePurchasedPower($row) {
  $level1 = (Nz $row.'Level 1').Trim()
  if ($level1 -in @("Heat and steam","WTT- heat and steam")) {
    return @("DistrictHeating","","")
  }
  return @("ElectricPower","","")
}

function Map-Homeworking($row) {
  $level2 = (Nz $row.'Level 2').Trim()
  switch ($level2) {
    "Office Equipment" { return @("Homeworking","OfficeEquipment","") }
    "Heating" { return @("Homeworking","Heating","") }
    "Homeworking (office equipment + heating)" { return @("Homeworking","Combined","") }
    default { return @("Homeworking","Combined","") }
  }
}

function Build-EST([string]$da0, [string]$da1, [string]$da2, [string]$da3) {
  $a0 = (Nz $da0).Trim()
  if (-not $a0) { return "" }
  if ($a0.StartsWith("N/A") -or $a0.StartsWith("UNMATCHED")) { return "" }

  $parts = @()
  foreach ($p in @($da0, $da1, $da2, $da3)) {
    $v = (Nz $p).Trim()
    if ($v) { $parts += $v -replace " ", "" }
  }
  if ($parts.Count -eq 0) { return "" }
  return ($parts -join "_")
}

# ----------------------------
# Process
# ----------------------------

Write-Host "=== DEFRA Activity Hierarchy Enricher (PowerShell) ===" -ForegroundColor Cyan
Write-Host "Input : $InputFile"
Write-Host "Output: $OutputDir"
Write-Host ""

$rows = Import-Csv -Path $InputFile

$report = @{
  row_count = $rows.Count
  unmatched = @{
    level1 = @{}
    stationary_fuel = @{}
    waste_material = @{}
    waste_route = @{}
    countries_unrecognized = @{}
  }
  counts = @{}
}

$out = @()

foreach ($row in $rows) {
  $level1 = (Nz $row.'Level 1').Trim()
  $da0 = $(if ($LEVEL1_TO_DA_LEVEL0.ContainsKey($level1)) { $LEVEL1_TO_DA_LEVEL0[$level1] } else { "UNMATCHED:$level1" })

  $da1 = ""
  $da2 = ""
  $da3 = ""
  $fuel = ""

  # Country normalization for all rows
  $rawCountry = (Nz $row.Country).Trim()
  $countryNorm = Normalize-Country $rawCountry

  if ($rawCountry -and $rawCountry -notin @("N/A","Global") -and $countryNorm -eq $rawCountry -and -not $validCountries.Contains($rawCountry)) {
    Inc $report.unmatched.countries_unrecognized $rawCountry
  }

  if ($da0 -eq "Stationary Combustion") {
    $mapped = Map-Stationary $row
    $da1 = $mapped[0]; $da2 = $mapped[1]; $da3 = $mapped[2]
    if ($da1 -eq "UNMATCHED_FUEL") {
      Inc $report.unmatched.stationary_fuel $da2
    }
  }
  elseif ($da0 -eq "OffSitePurchasedPower") {
    $mapped = Map-OffSitePurchasedPower $row
    $da1 = $mapped[0]; $da2 = $mapped[1]; $da3 = $mapped[2]
  }
  elseif ($da0 -eq "Person Travel") {
    $mapped = Map-PersonTravel $row
    $da1 = $mapped[0]; $da2 = $mapped[1]; $da3 = $mapped[2]
    $fuel = Extract-TransportFuelType $row
  }
  elseif ($da0 -eq "Freight and Transportation") {
    $mapped = Map-Freight $row
    $da1 = $mapped[0]; $da2 = $mapped[1]; $da3 = $mapped[2]
    $fuel = Extract-TransportFuelType $row
  }
  elseif ($da0 -eq "Water") {
    $mapped = Map-WaterSupply $row
    $da1 = $mapped[0]; $da2 = $mapped[1]; $da3 = $mapped[2]
  }
  elseif ($da0 -eq "Waste_Wastewater") {
    # Explicit: EST should be exactly Waste_Wastewater
    $da1 = ""; $da2 = ""; $da3 = ""
  }
  elseif ($da0 -eq "Waste") {
    if ($level1 -eq "Material use") {
      $mapped = Map-MaterialUse $row
    } else {
      $mapped = Map-Waste $row
    }
    $da1 = $mapped[0]; $da2 = $mapped[1]; $da3 = $mapped[2]
    if ($da1.StartsWith("UNMATCHED_MATERIAL:") -or $da1.StartsWith("UNMATCHED_MATERIAL_USE:")) {
      Inc $report.unmatched.waste_material $da1
    }
  }
  elseif ($da0 -eq "EmployeeCommuting") {
    $mapped = Map-Homeworking $row
    $da1 = $mapped[0]; $da2 = $mapped[1]; $da3 = $mapped[2]
  }
  elseif ($da0 -eq "Refrigerants and Fugitive Gases") {
    $mapped = Map-Refrigerant $row
    $da1 = $mapped[0]; $da2 = $mapped[1]; $da3 = $mapped[2]
  }
  elseif ($da0 -eq "Outside of scopes") {
    $mapped = Map-OutsideOfScopes $row
    $da1 = $mapped[0]; $da2 = $mapped[1]; $da3 = $mapped[2]
  }
  else {
    if ($da0.StartsWith("UNMATCHED:")) {
      Inc $report.unmatched.level1 $level1
    }
  }

  # EST column in the same hyphenated style used in other outputs:
  #   Stationary Combustion-Butane
  #   Stationary Combustion-Coal-Bituminous
  #   Person Travel-Air-LongHaul-Business
  #   Person Travel-Automobile-Sedan
  #   Freight and Transportation-AirTransport-ShortHaul
  $est = Build-EST $da0 $da1 $da2 $da3

  # Add EST before da_level_* columns (property insertion order)
  $row | Add-Member -NotePropertyName "EST" -NotePropertyValue $est -Force
  $row | Add-Member -NotePropertyName "da_level_0" -NotePropertyValue $da0 -Force
  $row | Add-Member -NotePropertyName "da_level_1" -NotePropertyValue $da1 -Force
  $row | Add-Member -NotePropertyName "da_level_2" -NotePropertyValue $da2 -Force
  $row | Add-Member -NotePropertyName "da_level_3" -NotePropertyValue $da3 -Force
  $row | Add-Member -NotePropertyName "decision_point__fuel_type" -NotePropertyValue $fuel -Force
  $row | Add-Member -NotePropertyName "country_normalized" -NotePropertyValue $countryNorm -Force

  $out += $row
}

# Replace literal "N/A" with blank across all exported fields
foreach ($r in $out) {
  foreach ($p in $r.PSObject.Properties) {
    if ($p.Value -is [string] -and $p.Value -eq "N/A") {
      $p.Value = ""
    }
  }
}

# Counts
$report.counts.da_level_0 = @{}
$out | Group-Object -Property da_level_0 | ForEach-Object {
  $report.counts.da_level_0[$_.Name] = $_.Count
}

$outCsv = Join-Path $OutputDir "defra_2025_mapped_with_activities.csv"

# Export with renamed headers (do not mutate the source columns in-place)
$export = $out | Select-Object `
  "ID", "Scope", "Level 1", "Level 2", "Level 3", "Level 4", "Column Text", "UOM (Simple)", "GHG/Unit", `
  @{ Name = "GHG Conversion Factor 2025"; Expression = { (Normalize-UsageUomAndFactor $_."Usage UOM" $_."GHG Conversion Factor 2025" $_."Level 3" $_."Level 1")[1] } }, `
  @{ Name = "decision_point_lifecycle"; Expression = { $_.Lifecycle } }, `
  "Activity Name", `
  @{ Name = "decision_point_vehicle_type"; Expression = { if ($_.PSObject.Properties.Name -contains "Vehicle Type API") { $_."Vehicle Type API" } else { Normalize-VehicleType $_."Vehicle Type" } } }, `
  "Context_Key", "Activity Type", `
  @{ Name = "decision_point_material"; Expression = { $_.Material } }, `
  @{ Name = "decision_point_disposal_route"; Expression = { $_."Disposal Route" } }, `
  @{ Name = "decision_point_haul_length"; Expression = { $_."Haul Length" } }, `
  @{ Name = "decision_point_cabin_class"; Expression = { $_."Cabin Class" } }, `
  "Country", `
  @{ Name = "decision_point_homeworking"; Expression = { $_.Homeworking } }, `
  @{ Name = "decision_point_radiative_forcing"; Expression = { $_."Radiative Forcing" } }, `
  @{ Name = "Emission Factor Name"; Expression = { Normalize-EmissionFactorName $_ $_."Platform Name" } }, `
  @{ Name = "Usage UOM"; Expression = { (Normalize-UsageUomAndFactor $_."Usage UOM" $_."GHG Conversion Factor 2025" $_."Level 3" $_."Level 1")[0] } }, `
  @{ Name = "decision_point_vehicle_sub_type"; Expression = { $_."Vehicle Sub-type" } }, `
  "platform_ef_source", "platform_ef_year", "mapping_confidence", "mapping_notes", `
  "EST", "da_level_0", "da_level_1", "da_level_2", "da_level_3", `
  @{ Name = "decision_point_fuel_type"; Expression = { $_."decision_point__fuel_type" } }, `
  @{ Name = "business_entity_location_country"; Expression = { $_.country_normalized } }

$export | Export-Csv -Path $outCsv -NoTypeInformation -Encoding UTF8

$cleanupScript = Join-Path $PSScriptRoot "..\cleanup_csv_to_template.py"
python $cleanupScript --person-travel --file $outCsv
if ($LASTEXITCODE -ne 0) {
  Write-Error "PersonTravel cleanup failed for $outCsv"
  exit $LASTEXITCODE
}

$reportPath = Join-Path $OutputDir "defra_2025_mapped_with_activities_report.json"
$report | ConvertTo-Json -Depth 12 | Out-File -FilePath $reportPath -Encoding UTF8

Write-Host "Written: $outCsv" -ForegroundColor Green
Write-Host "Written: $reportPath" -ForegroundColor Green

$blankDa0 = @($out | Where-Object { -not (Nz $_.da_level_0).Trim() }).Count
if ($blankDa0 -gt 0) {
  Write-Host "WARNING: $blankDa0 rows have blank da_level_0" -ForegroundColor Yellow
} else {
  Write-Host "OK: da_level_0 populated for all rows." -ForegroundColor Green
}

