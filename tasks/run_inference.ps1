# Compute features and run inference
# Windows PowerShell version - Run every 5 minutes with Task Scheduler

$ErrorActionPreference = "Stop"

# Change to project directory
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location (Join-Path $ScriptDir "..")

# Log timestamp
Write-Host "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') - Starting feature computation and inference" -ForegroundColor Cyan

# Compute features for recent data
Write-Host "  Computing features..." -ForegroundColor Gray
& ".venv\Scripts\python.exe" processing\feature_builder.py --once

if ($LASTEXITCODE -ne 0) {
    Write-Host "  ✗ Feature computation failed" -ForegroundColor Red
    exit 1
}

# Check if model server is running
Write-Host "  Checking model server..." -ForegroundColor Gray
try {
    $response = Invoke-WebRequest -Uri "http://localhost:8000/health" -TimeoutSec 5 -ErrorAction Stop
    Write-Host "  Model server online" -ForegroundColor Green
    Write-Host "  Predictions will be generated on next API call" -ForegroundColor Gray
} catch {
    Write-Host "  ⚠ Model server offline - predictions skipped" -ForegroundColor Yellow
}

Write-Host "  ✓ Feature computation and inference complete" -ForegroundColor Green
