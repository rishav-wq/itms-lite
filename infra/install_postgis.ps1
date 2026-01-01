# PostGIS Installation Script
# Run this script as Administrator after extracting postgis-bundle-pg17-3.6.1x64.zip

# IMPORTANT: Update this path to where you extracted the PostGIS bundle
$postgisExtractPath = "C:\Users\ASUS\Downloads\postgis-bundle-pg17-3.6.1x64"

$pgPath = "C:\Program Files\PostgreSQL\17"

Write-Host "Installing PostGIS to PostgreSQL 17..." -ForegroundColor Green

# Check if PostGIS extract path exists
if (-not (Test-Path $postgisExtractPath)) {
    Write-Host "ERROR: PostGIS extract path not found: $postgisExtractPath" -ForegroundColor Red
    Write-Host "Please update the `$postgisExtractPath variable in this script" -ForegroundColor Yellow
    exit 1
}

# Copy bin files
Write-Host "Copying bin files..."
Copy-Item "$postgisExtractPath\bin\*" "$pgPath\bin\" -Force -Recurse -ErrorAction Stop

# Copy lib files
Write-Host "Copying lib files..."
Copy-Item "$postgisExtractPath\lib\*" "$pgPath\lib\" -Force -Recurse -ErrorAction Stop

# Copy share files
Write-Host "Copying share files..."
Copy-Item "$postgisExtractPath\share\*" "$pgPath\share\" -Force -Recurse -ErrorAction Stop

Write-Host "`nPostGIS files copied successfully!" -ForegroundColor Green
Write-Host "`nNow enabling PostGIS extension in database..." -ForegroundColor Green

# Enable PostGIS in database
$env:PGPASSWORD = 'postgres'
& "$pgPath\bin\psql.exe" -U postgres -d itms_db -c "CREATE EXTENSION IF NOT EXISTS postgis;"

if ($LASTEXITCODE -eq 0) {
    Write-Host "`n✓ PostGIS installed and enabled successfully!" -ForegroundColor Green
    Write-Host "`nVerifying installation..."
    & "$pgPath\bin\psql.exe" -U postgres -d itms_db -c "SELECT PostGIS_version();"
} else {
    Write-Host "`n✗ Failed to enable PostGIS extension" -ForegroundColor Red
}
