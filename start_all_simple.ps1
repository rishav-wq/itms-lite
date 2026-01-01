# ITMS Simple Service Launcher
# Starts all services in separate windows

Write-Host "========================================" -ForegroundColor Cyan
Write-Host " ITMS - Starting All Services" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Get script directory
$ScriptDir = $PSScriptRoot

# Start Model Server
Write-Host "[1/5] Starting Model Server..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$ScriptDir'; python serve/model_server.py"
Start-Sleep -Seconds 2

# Start Routing Server  
Write-Host "[2/5] Starting Routing Server..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$ScriptDir'; python serve/routing_server.py"
Start-Sleep -Seconds 2

# Start Dashboard
Write-Host "[3/5] Starting Dashboard..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$ScriptDir'; python dashboard/server.py"
Start-Sleep -Seconds 2

# Start Task Scheduler
Write-Host "[4/5] Starting Task Scheduler..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$ScriptDir'; python tasks/scheduler.py"
Start-Sleep -Seconds 2

# Start Anomaly Detector
Write-Host "[5/5] Starting Anomaly Detector..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$ScriptDir'; python processing/anomaly_detector.py"
Start-Sleep -Seconds 2

Write-Host ""
Write-Host "========================================" -ForegroundColor Green
Write-Host " All services started!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host ""
Write-Host "Services:" -ForegroundColor Cyan
Write-Host "  Model API:    http://localhost:8000" -ForegroundColor Gray
Write-Host "  Routing API:  http://localhost:8001" -ForegroundColor Gray
Write-Host "  Dashboard:    http://localhost:8080" -ForegroundColor Gray
Write-Host ""
Write-Host "Opening dashboard in browser..." -ForegroundColor Yellow
Start-Sleep -Seconds 5
Start-Process "http://localhost:8080"

Write-Host ""
Write-Host "Press any key to exit (services will keep running)..." -ForegroundColor Cyan
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
