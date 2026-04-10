# run_mapping.ps1
# Run this script directly in PowerShell to execute the DEFRA mapping pipeline.
# Usage: .\run_mapping.ps1
# Or with custom input: .\run_mapping.ps1 -InputFile "path\to\your\file.csv" -Year 2025

param(
    [string]$InputFile = "C:\Users\jdininger\OneDrive - Schneider Electric\Documents\GHG Documentation\Test_DEFRA_Seeding.csv",
    [int]$Year = 2025
)

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path

Write-Host "=== DEFRA Decision Point Mapper ===" -ForegroundColor Cyan
Write-Host "Input:  $InputFile"
Write-Host "Year:   $Year"
Write-Host "Output: $ScriptDir\output"
Write-Host ""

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
python -m pip install pandas openpyxl --quiet

# Run the mapper
Write-Host ""
Write-Host "Running mapper..." -ForegroundColor Yellow
python "$ScriptDir\map_defra_decision_points.py" --input $InputFile --year $Year --output "$ScriptDir\output"

if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "SUCCESS. Output files:" -ForegroundColor Green
    Get-ChildItem "$ScriptDir\output" | ForEach-Object {
        Write-Host "  $($_.FullName)  ($([math]::Round($_.Length/1KB, 1)) KB)"
    }
} else {
    Write-Host "FAILED with exit code $LASTEXITCODE" -ForegroundColor Red
}
