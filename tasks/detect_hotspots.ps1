# Detect traffic hotspots and anomalies
# Windows PowerShell version - Run every 5 minutes with Task Scheduler

$ErrorActionPreference = "Stop"

# Change to project directory
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location (Join-Path $ScriptDir "..")

# Log timestamp
Write-Host "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') - Starting hotspot detection" -ForegroundColor Cyan

# Run anomaly detection
Write-Host "  Detecting anomalies and hotspots..." -ForegroundColor Gray
& ".venv\Scripts\python.exe" processing\anomaly_detector.py

if ($LASTEXITCODE -ne 0) {
    Write-Host "  ✗ Hotspot detection failed" -ForegroundColor Red
    exit 1
}

Write-Host "  ✓ Hotspot detection complete" -ForegroundColor Green
