# Train or retrain ML model
# Windows PowerShell version - Run every 30 minutes with Task Scheduler

$ErrorActionPreference = "Stop"

# Change to project directory
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location (Join-Path $ScriptDir "..")

# Log timestamp
Write-Host "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') - Starting model training check" -ForegroundColor Cyan

# Run continuous training (will check if retraining needed)
Write-Host "  Checking if model retraining needed..." -ForegroundColor Gray
& ".venv\Scripts\python.exe" ml\continuous_training.py --once

if ($LASTEXITCODE -ne 0) {
    Write-Host "  ✗ Model training check failed" -ForegroundColor Red
    exit 1
}

Write-Host "  ✓ Model training check complete" -ForegroundColor Green
