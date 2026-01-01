# ITMS Complete System Launcher
# Starts all services in separate PowerShell windows

$ErrorActionPreference = "Stop"

Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 70) -ForegroundColor Cyan
Write-Host "  ITMS - Intelligent Traffic Management System" -ForegroundColor Cyan
Write-Host "  Complete System Launcher" -ForegroundColor Cyan
Write-Host ("=" * 71) -ForegroundColor Cyan
Write-Host ""

# Get script directory
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ScriptDir

# Check virtual environment
if (!(Test-Path ".venv\Scripts\activate.ps1")) {
    Write-Host "❌ Virtual environment not found!" -ForegroundColor Red
    Write-Host "   Please run: python -m venv .venv" -ForegroundColor Yellow
    exit 1
}

Write-Host "✓ Virtual environment found" -ForegroundColor Green
Write-Host ""

# Service definitions
$Services = @(
    @{
        Name = "Model Server"
        Command = ".venv\Scripts\python.exe serve\model_server.py"
        Port = 8000
        Url = "http://localhost:8000/docs"
        Color = "Yellow"
    },
    @{
        Name = "Routing Server"
        Command = ".venv\Scripts\python.exe serve\routing_server.py"
        Port = 8001
        Url = "http://localhost:8001/docs"
        Color = "Blue"
    },
    @{
        Name = "Dashboard"
        Command = ".venv\Scripts\python.exe dashboard\server.py"
        Port = 8080
        Url = "http://localhost:8080"
        Color = "Magenta"
    },
    @{
        Name = "Data Pipeline"
        Command = ".venv\Scripts\python.exe run_pipeline.py"
        Port = $null
        Url = $null
        Color = "Green"
    },
    @{
        Name = "Anomaly Detector"
        Command = ".venv\Scripts\python.exe processing\anomaly_detector.py --continuous --interval 300"
        Port = $null
        Url = $null
        Color = "Red"
    }
)

Write-Host "Starting services..." -ForegroundColor Cyan
Write-Host ""

$StartedServices = @()

foreach ($Service in $Services) {
    Write-Host "🚀 Starting: " -NoNewline -ForegroundColor $Service.Color
    Write-Host $Service.Name -ForegroundColor White
    
    if ($Service.Port) {
        Write-Host "   Port: $($Service.Port)" -ForegroundColor Gray
    }
    
    # Start in new PowerShell window
    $ServiceName = $Service.Name
    $ServiceColor = $Service.Color
    $ServiceCommand = $Service.Command
    
    $Process = Start-Process powershell -ArgumentList @(
        "-NoExit",
        "-Command",
        "cd '$ScriptDir'; Write-Host '=======================================' -ForegroundColor $ServiceColor; Write-Host '  $ServiceName' -ForegroundColor $ServiceColor; Write-Host '=======================================' -ForegroundColor $ServiceColor; Write-Host ''; $ServiceCommand"
    ) -PassThru
    
    $StartedServices += @{
        Name = $Service.Name
        Process = $Process
        Url = $Service.Url
    }
    
    Write-Host "   [OK] Started (PID: $($Process.Id))" -ForegroundColor Green
    Write-Host ""
    
    # Small delay between starts
    Start-Sleep -Seconds 2
}

Write-Host ("=" * 71) -ForegroundColor Cyan
Write-Host "All services started!" -ForegroundColor Green
Write-Host ("=" * 71) -ForegroundColor Cyan
Write-Host ""

Write-Host "📋 Service URLs:" -ForegroundColor Cyan
Write-Host ""
Write-Host "  🤖 Model API:    http://localhost:8000/docs" -ForegroundColor Yellow
Write-Host "  🗺️  Routing API:  http://localhost:8001/docs" -ForegroundColor Blue
Write-Host "  📊 Dashboard:    http://localhost:8080" -ForegroundColor Magenta
Write-Host ""

Write-Host ("=" * 71) -ForegroundColor Cyan
Write-Host "💡 Tips:" -ForegroundColor Cyan
Write-Host ("=" * 71) -ForegroundColor Cyan
Write-Host ""
Write-Host "  • Wait 30-60 minutes for sufficient training data" -ForegroundColor Gray
Write-Host "  • Model will auto-train when 50+ samples available" -ForegroundColor Gray
Write-Host "  • Dashboard auto-refreshes every 30 seconds" -ForegroundColor Gray
Write-Host "  • Check logs in individual service windows" -ForegroundColor Gray
Write-Host "  • Press Ctrl+C in service window to stop that service" -ForegroundColor Gray
Write-Host ""

Write-Host ("=" * 71) -ForegroundColor Cyan
Write-Host "🛑 To stop all services:" -ForegroundColor Red
Write-Host ("=" * 71) -ForegroundColor Cyan
Write-Host ""
Write-Host "  Close all PowerShell windows or run:" -ForegroundColor Gray
Write-Host "  Get-Process powershell | Where-Object {`$_.Id -ne `$PID} | Stop-Process" -ForegroundColor Yellow
Write-Host ""

# Optional: Open dashboard in browser after delay
Write-Host "Opening dashboard in browser in 10 seconds..." -ForegroundColor Cyan
Start-Sleep -Seconds 10

try {
    Start-Process "http://localhost:8080"
    Write-Host "✓ Dashboard opened in browser" -ForegroundColor Green
} catch {
    Write-Host "⚠ Could not open browser automatically" -ForegroundColor Yellow
    Write-Host "  Please open: http://localhost:8080" -ForegroundColor Gray
}

Write-Host ""
Write-Host "System is now running! Check the service windows for logs." -ForegroundColor Green
Write-Host ""
Write-Host "Press any key to exit this launcher (services will keep running)..."
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
