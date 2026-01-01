# Fetch traffic data and load into database
# Windows PowerShell version - Run every 5 minutes with Task Scheduler

$ErrorActionPreference = "Stop"

# Change to project directory
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location (Join-Path $ScriptDir "..")

# Log timestamp
Write-Host "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') - Starting data fetch and load" -ForegroundColor Cyan

# Fetch fresh data from TomTom
Write-Host "  Fetching traffic data from TomTom API..." -ForegroundColor Gray
& ".venv\Scripts\python.exe" producer\tomtom_producer.py --once

if ($LASTEXITCODE -ne 0) {
    Write-Host "  ✗ Data fetch failed" -ForegroundColor Red
    exit 1
}

# Load raw JSON to database
Write-Host "  Loading data into PostgreSQL..." -ForegroundColor Gray
& ".venv\Scripts\python.exe" ingestion\load_raw_to_db.py --once

if ($LASTEXITCODE -ne 0) {
    Write-Host "  ✗ Data load failed" -ForegroundColor Red
    exit 1
}

Write-Host "  ✓ Data fetch and load complete" -ForegroundColor Green
