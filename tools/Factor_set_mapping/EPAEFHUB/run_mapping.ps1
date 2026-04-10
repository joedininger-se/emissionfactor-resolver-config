# run_mapping.ps1
# ---------------
# Run the EPA EF Hub Stationary Combustion mapping script.
#
# Usage:
#   .\run_mapping.ps1
#   .\run_mapping.ps1 -InputFile "C:\path\to\ghg-emission-factors-hub-2025.csv"
#   .\run_mapping.ps1 -InputFile "C:\path\to\file.csv" -Year 2025

param(
    [string]$InputFile = "C:\Users\jdininger\Downloads\ghg-emission-factors-hub-2025.csv",
    [int]$Year = 2025
)

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$MainScript = Join-Path $ScriptDir "map_epa_stationary_combustion.py"
$MappingCsv = Join-Path $ScriptDir "epa_fuel_to_taxonomy_mapping.csv"

Write-Host ""
Write-Host "EPA EF Hub Stationary Combustion Mapper" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Input : $InputFile"
Write-Host "Year  : $Year"
Write-Host "Output: $ScriptDir\output\"
Write-Host ""

if (-not (Test-Path $InputFile)) {
    Write-Host "ERROR: Input file not found: $InputFile" -ForegroundColor Red
    Write-Host "Please provide the correct path using -InputFile parameter." -ForegroundColor Yellow
    exit 1
}

if (-not (Test-Path $MappingCsv)) {
    Write-Host "ERROR: Mapping file not found: $MappingCsv" -ForegroundColor Red
    exit 1
}

# Refresh PATH to pick up newly installed Python
$env:PATH = [System.Environment]::GetEnvironmentVariable("PATH","Machine") + ";" + [System.Environment]::GetEnvironmentVariable("PATH","User")

# Check Python
$pythonPath = (Get-Command python -ErrorAction SilentlyContinue).Source
if (-not $pythonPath) {
    Write-Host "ERROR: Python not found. Install Python 3.12+ and re-run." -ForegroundColor Red
    exit 1
}
Write-Host "Python: $pythonPath" -ForegroundColor Green

# Install dependencies if needed
Write-Host "Checking dependencies..." -ForegroundColor Yellow
python -m pip install pandas --quiet

python $MainScript --input $InputFile --year $Year --mapping $MappingCsv

if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "Mapping complete. Output files:" -ForegroundColor Green
    Get-ChildItem (Join-Path $ScriptDir "output") | ForEach-Object {
        Write-Host "  $($_.FullName)"
    }
} else {
    Write-Host ""
    Write-Host "Mapping failed with exit code $LASTEXITCODE" -ForegroundColor Red
}
