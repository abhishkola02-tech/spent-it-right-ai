# Spend It Right AI - Single Server Launcher
# Builds the frontend (if dist/ is missing) and starts FastAPI serving both UI + API on port 8000.

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path

if (-not (Test-Path "$Root\frontend\dist\index.html")) {
    Write-Host "Building frontend production bundle..." -ForegroundColor Cyan
    Push-Location "$Root\frontend"
    npm run build
    Pop-Location
}

Write-Host "Starting Spend It Right AI single server on http://127.0.0.1:8000 ..." -ForegroundColor Green
Write-Host "  Web App : http://127.0.0.1:8000" -ForegroundColor White
Write-Host "  API Docs: http://127.0.0.1:8000/docs" -ForegroundColor White
Write-Host "  Health  : http://127.0.0.1:8000/health" -ForegroundColor White

Push-Location "$Root\backend"
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
Pop-Location
