param(
  [Parameter(Mandatory = $false)]
  [string]$EpaCsv = "tools/Factor_set_mapping/EPAEFHUB/output/epa_efhub_2025_stationary_combustion.csv",

  [Parameter(Mandatory = $false)]
  [string]$DefraCsv = "tools/Factor_set_mapping/DEFRA/output/defra_2025_mapped.csv"
)

$ErrorActionPreference = 'Stop'

function To-Num([object]$v) {
  $s = ([string]$v).Trim().Replace(',', '')
  if ([string]::IsNullOrWhiteSpace($s)) { throw "Empty numeric value" }
  return [double]$s
}

function Fmt([double]$x, [int]$decimals = 6) {
  return $x.ToString("N$decimals")
}

# ---------------------------------------------------------------------------
# GWP-100 constants (CH4 uses "non-fossil" for combustion per GHG Protocol doc)
# Source: "IPCC Global Warming Potential Values", Version 2.0 (Aug 7 2024), GHG Protocol
# ---------------------------------------------------------------------------
$Gwp100 = @{
  "AR6" = @{ "CH4" = 27.0; "N2O" = 273.0 }
  "AR5" = @{ "CH4" = 28.0; "N2O" = 265.0 }
  "AR4" = @{ "CH4" = 25.0; "N2O" = 298.0 }
  "SAR" = @{ "CH4" = 21.0; "N2O" = 310.0 }
}

# ---------------------------------------------------------------------------
# Unit conversions used in the examples
# ---------------------------------------------------------------------------
$Conversions = @{
  "therm->mmBtu" = 0.1           # 1 therm = 100,000 Btu; 1 mmBtu = 1,000,000 Btu
  "m3->scf"      = 35.3146667    # 1 m^3 = 35.3146667 ft^3; treat scf as ft^3 at standard conditions
  "L->gallon"    = 0.264172052   # 1 L = 0.264172052 US gal
}

function Convert-Qty([double]$qty, [string]$from, [string]$to) {
  if ($from -eq $to) { return $qty }
  $key = "$from->$to"
  if (-not $Conversions.ContainsKey($key)) { throw "No conversion configured for $from -> $to" }
  return $qty * [double]$Conversions[$key]
}

function Find-EpaRow([object[]]$rows, [string]$efSourceType, [string]$uom) {
  $r = $rows | Where-Object {
    $_.'Emission Factor Source Type' -eq $efSourceType -and $_.'UOM' -eq $uom
  } | Select-Object -First 1

  if (-not $r) { throw "EPA row not found for Emission Factor Source Type='$efSourceType', UOM='$uom'" }
  return $r
}

function Calc-Epa(
  [double]$qty,
  [string]$inputUom,
  [object]$efRow,
  [string]$efUom,
  [string]$gwpVersion
) {
  $qtyEf = Convert-Qty -qty $qty -from $inputUom -to $efUom

  $co2KgPer = To-Num $efRow.'CO2 EF Value'
  $ch4GPer  = To-Num $efRow.'CH4 EF Value'
  $n2oGPer  = To-Num $efRow.'N2O EF Value'

  $co2Kg = $qtyEf * $co2KgPer
  $ch4Kg = ($qtyEf * $ch4GPer) / 1000.0
  $n2oKg = ($qtyEf * $n2oGPer) / 1000.0

  $ch4Co2eKg = $ch4Kg * [double]$Gwp100[$gwpVersion]['CH4']
  $n2oCo2eKg = $n2oKg * [double]$Gwp100[$gwpVersion]['N2O']

  $totalKg = $co2Kg + $ch4Co2eKg + $n2oCo2eKg
  $totalT = $totalKg / 1000.0

  return [pscustomobject]@{
    QtyInput      = $qty
    UomInput      = $inputUom
    QtyEf         = $qtyEf
    UomEf         = $efUom
    Co2Kg         = $co2Kg
    Ch4Kg         = $ch4Kg
    N2oKg         = $n2oKg
    Ch4Co2eKg     = $ch4Co2eKg
    N2oCo2eKg     = $n2oCo2eKg
    TotalCo2eKg   = $totalKg
    TotalTco2e    = $totalT
    GwpVersion    = $gwpVersion
  }
}

function Find-DefraFactor([object[]]$rows, [string]$level2, [string]$level3, [string]$uomSimple, [string]$ghgUnit) {
  $r = $rows | Where-Object {
    ($_.'Level 1').Trim() -eq 'Fuels' -and
    ($_.'Level 2').Trim() -eq $level2 -and
    ($_.'Level 3').Trim() -eq $level3 -and
    ($_.'UOM (Simple)').Trim() -eq $uomSimple -and
    ($_.'GHG/Unit').Trim() -eq $ghgUnit
  } | Select-Object -First 1

  if (-not $r) {
    throw "DEFRA factor not found for Level2='$level2', Level3='$level3', UOM='$uomSimple', GHG/Unit='$ghgUnit'"
  }

  return To-Num $r.'GHG Conversion Factor 2025'
}

$epa = Import-Csv -Path $EpaCsv
$defra = Import-Csv -Path $DefraCsv

Write-Output "=== Stationary Combustion example calculations ==="
Write-Output "EPA source file: $EpaCsv"
Write-Output "DEFRA source file: $DefraCsv"
Write-Output ""

# ---------------------------------------------------------------------------
# Example 1: Natural Gas (EPA), 1,000 therm -> mmBtu EF
# ---------------------------------------------------------------------------
$ngMmBtuRow = Find-EpaRow -rows $epa -efSourceType "Stationary Combustion / NaturalGas" -uom "mmBtu"
$ex1ByGwp = @()
foreach ($g in @("AR6","AR5","AR4","SAR")) {
  $ex1ByGwp += Calc-Epa -qty 1000.0 -inputUom "therm" -efRow $ngMmBtuRow -efUom "mmBtu" -gwpVersion $g
}

# ---------------------------------------------------------------------------
# Example 2: Natural Gas (EPA), 500 m3 -> scf EF
# ---------------------------------------------------------------------------
$ngScfRow = Find-EpaRow -rows $epa -efSourceType "Stationary Combustion / NaturalGas" -uom "scf"
$ex2ByGwp = @()
foreach ($g in @("AR6","AR5","AR4","SAR")) {
  $ex2ByGwp += Calc-Epa -qty 500.0 -inputUom "m3" -efRow $ngScfRow -efUom "scf" -gwpVersion $g
}

# ---------------------------------------------------------------------------
# Example 3: Propane (EPA), 2,000 L -> gallon EF (liquid propane row)
# ---------------------------------------------------------------------------
$propGalRow = Find-EpaRow -rows $epa -efSourceType "Stationary Combustion / Propane" -uom "gallon"
$ex3ByGwp = @()
foreach ($g in @("AR6","AR5","AR4","SAR")) {
  $ex3ByGwp += Calc-Epa -qty 2000.0 -inputUom "L" -efRow $propGalRow -efUom "gallon" -gwpVersion $g
}

# ---------------------------------------------------------------------------
# Example 4: Butane (DEFRA), 10,000 litres (total + components)
# ---------------------------------------------------------------------------
$butTotal = Find-DefraFactor -rows $defra -level2 "Gaseous fuels" -level3 "Butane" -uomSimple "litres" -ghgUnit "kg CO2e"
$butCo2   = Find-DefraFactor -rows $defra -level2 "Gaseous fuels" -level3 "Butane" -uomSimple "litres" -ghgUnit "kg CO2e of CO2 per unit"
$butCh4   = Find-DefraFactor -rows $defra -level2 "Gaseous fuels" -level3 "Butane" -uomSimple "litres" -ghgUnit "kg CO2e of CH4 per unit"
$butN2o   = Find-DefraFactor -rows $defra -level2 "Gaseous fuels" -level3 "Butane" -uomSimple "litres" -ghgUnit "kg CO2e of N2O per unit"
$butQtyL  = 10000.0

# ---------------------------------------------------------------------------
# Example 5: LPG (DEFRA), 50,000 kWh (Net CV vs Gross CV)
# ---------------------------------------------------------------------------
$lpgNet   = Find-DefraFactor -rows $defra -level2 "Gaseous fuels" -level3 "LPG" -uomSimple "kWh (Net CV)" -ghgUnit "kg CO2e"
$lpgGross = Find-DefraFactor -rows $defra -level2 "Gaseous fuels" -level3 "LPG" -uomSimple "kWh (Gross CV)" -ghgUnit "kg CO2e"
$lpgQtyKwh = 50000.0

function Print-EpaExample([string]$title, [object]$efRow, [object[]]$results) {
  Write-Output ""
  Write-Output $title
  Write-Output ("  EF Name: " + $efRow.'Emission Factor Name')
  Write-Output ("  EF Source: " + $efRow.'platform_ef_source' + " " + $efRow.'platform_ef_year')
  Write-Output ("  EF UOM: " + $efRow.'UOM' + " | CO2=" + $efRow.'CO2 EF Value' + " kg/" + $efRow.'UOM' + " | CH4=" + $efRow.'CH4 EF Value' + " g/" + $efRow.'UOM' + " | N2O=" + $efRow.'N2O EF Value' + " g/" + $efRow.'UOM')
  foreach ($r in $results) {
    Write-Output ("  [" + $r.GwpVersion + "] Input=" + (Fmt $r.QtyInput 6) + " " + $r.UomInput + " -> " + (Fmt $r.QtyEf 6) + " " + $r.UomEf)
    Write-Output ("        CO2=" + (Fmt $r.Co2Kg 6) + " kg; CH4=" + (Fmt $r.Ch4Kg 9) + " kg => " + (Fmt $r.Ch4Co2eKg 6) + " kgCO2e; N2O=" + (Fmt $r.N2oKg 9) + " kg => " + (Fmt $r.N2oCo2eKg 6) + " kgCO2e")
    Write-Output ("        Total=" + (Fmt $r.TotalCo2eKg 6) + " kgCO2e = " + (Fmt $r.TotalTco2e 6) + " tCO2e")
  }
}

Print-EpaExample -title "EX1 Natural Gas (EPA): 1,000 therm -> mmBtu" -efRow $ngMmBtuRow -results $ex1ByGwp
Print-EpaExample -title "EX2 Natural Gas (EPA): 500 m3 -> scf" -efRow $ngScfRow -results $ex2ByGwp
Print-EpaExample -title "EX3 Propane (EPA): 2,000 L -> gallon" -efRow $propGalRow -results $ex3ByGwp

Write-Output ""
Write-Output "EX4 Butane (DEFRA): 10,000 litres"
Write-Output ("  Total EF: " + (Fmt $butTotal 8) + " kgCO2e/L -> " + (Fmt ($butQtyL * $butTotal) 6) + " kgCO2e")
Write-Output ("  CO2 component EF: " + (Fmt $butCo2 8) + " kgCO2e/L -> " + (Fmt ($butQtyL * $butCo2) 6) + " kgCO2e")
Write-Output ("  CH4 component EF: " + (Fmt $butCh4 8) + " kgCO2e/L -> " + (Fmt ($butQtyL * $butCh4) 6) + " kgCO2e")
Write-Output ("  N2O component EF: " + (Fmt $butN2o 8) + " kgCO2e/L -> " + (Fmt ($butQtyL * $butN2o) 6) + " kgCO2e")
Write-Output ("  Sum of components: " + (Fmt ($butQtyL * ($butCo2 + $butCh4 + $butN2o)) 6) + " kgCO2e")

Write-Output ""
Write-Output "EX5 LPG (DEFRA): 50,000 kWh - Net CV vs Gross CV"
Write-Output ("  Net CV EF:   " + (Fmt $lpgNet 8) + " kgCO2e/kWh -> " + (Fmt ($lpgQtyKwh * $lpgNet) 6) + " kgCO2e")
Write-Output ("  Gross CV EF: " + (Fmt $lpgGross 8) + " kgCO2e/kWh -> " + (Fmt ($lpgQtyKwh * $lpgGross) 6) + " kgCO2e")
Write-Output ('  Difference (Net - Gross): ' + (Fmt ($lpgQtyKwh * ($lpgNet - $lpgGross)) 6) + ' kgCO2e')

