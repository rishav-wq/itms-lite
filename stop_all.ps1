# Stop all ITMS services

Write-Host "=" -NoNewline -ForegroundColor Red
Write-Host ("=" * 70) -ForegroundColor Red
Write-Host "  Stopping ITMS Services" -ForegroundColor Red
Write-Host ("=" * 71) -ForegroundColor Red
Write-Host ""

# Find all Python processes running ITMS services
$ItmsProcesses = Get-Process python -ErrorAction SilentlyContinue | Where-Object {
    $_.CommandLine -like "*serve/model_server*" -or
    $_.CommandLine -like "*serve/routing_server*" -or
    $_.CommandLine -like "*dashboard/server*" -or
    $_.CommandLine -like "*run_pipeline*" -or
    $_.CommandLine -like "*anomaly_detector*"
}

if ($ItmsProcesses) {
    Write-Host "Found $($ItmsProcesses.Count) ITMS service(s) running" -ForegroundColor Yellow
    Write-Host ""
    
    foreach ($Process in $ItmsProcesses) {
        Write-Host "Stopping PID $($Process.Id)..." -ForegroundColor Yellow
        Stop-Process -Id $Process.Id -Force
        Write-Host "  ✓ Stopped" -ForegroundColor Green
    }
    
    Write-Host ""
    Write-Host "✓ All ITMS services stopped" -ForegroundColor Green
} else {
    Write-Host "No ITMS services found running" -ForegroundColor Gray
}

Write-Host ""
