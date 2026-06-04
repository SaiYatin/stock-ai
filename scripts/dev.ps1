# =============================================================================
# Stock-AI Development Server Launcher
# =============================================================================
# Starts all dev services: Docker infra, FastAPI, Celery, and Vite frontend
#
# Usage: .\scripts\dev.ps1
# =============================================================================

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Stock-AI Development Server" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# --- 1. Start Docker infrastructure ---
Write-Host "[1/5] Starting Docker infrastructure..." -ForegroundColor Yellow
$composeFile = Join-Path $ProjectRoot "docker\docker-compose.yml"
docker compose -f $composeFile up -d
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: Failed to start Docker services. Is Docker running?" -ForegroundColor Red
    exit 1
}
Write-Host "  Docker services started." -ForegroundColor Green

# Wait a moment for services to initialize
Start-Sleep -Seconds 3

# --- 2. Start FastAPI backend ---
Write-Host "[2/5] Starting FastAPI backend (port 8000)..." -ForegroundColor Yellow
$backendJob = Start-Process -FilePath "python" `
    -ArgumentList "-m", "uvicorn", "backend.main:app", "--reload", "--host", "0.0.0.0", "--port", "8000" `
    -WorkingDirectory $ProjectRoot `
    -PassThru -NoNewWindow
Write-Host "  FastAPI started (PID: $($backendJob.Id))" -ForegroundColor Green

# --- 3. Start Celery worker ---
Write-Host "[3/5] Starting Celery worker..." -ForegroundColor Yellow
$celeryWorkerJob = Start-Process -FilePath "python" `
    -ArgumentList "-m", "celery", "-A", "backend.workers.celery_app", "worker", "--loglevel=info", "--pool=solo" `
    -WorkingDirectory $ProjectRoot `
    -PassThru -NoNewWindow
Write-Host "  Celery worker started (PID: $($celeryWorkerJob.Id))" -ForegroundColor Green

# --- 4. Start Celery beat scheduler ---
Write-Host "[4/5] Starting Celery beat scheduler..." -ForegroundColor Yellow
$celeryBeatJob = Start-Process -FilePath "python" `
    -ArgumentList "-m", "celery", "-A", "backend.workers.celery_app", "beat", "--loglevel=info" `
    -WorkingDirectory $ProjectRoot `
    -PassThru -NoNewWindow
Write-Host "  Celery beat started (PID: $($celeryBeatJob.Id))" -ForegroundColor Green

# --- 5. Start Vite frontend dev server ---
Write-Host "[5/5] Starting Vite frontend (port 5173)..." -ForegroundColor Yellow
$frontendDir = Join-Path $ProjectRoot "frontends"
$frontendJob = Start-Process -FilePath "npm" `
    -ArgumentList "run", "dev" `
    -WorkingDirectory $frontendDir `
    -PassThru -NoNewWindow
Write-Host "  Vite dev server started (PID: $($frontendJob.Id))" -ForegroundColor Green

# --- Summary ---
Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  All services running!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "  API:      http://localhost:8000" -ForegroundColor White
Write-Host "  API Docs: http://localhost:8000/docs" -ForegroundColor White
Write-Host "  Frontend: http://localhost:5173" -ForegroundColor White
Write-Host ""
Write-Host "  Press Ctrl+C to stop all services" -ForegroundColor Yellow
Write-Host ""

# --- Wait and cleanup ---
try {
    # Keep the script alive, waiting for user to press Ctrl+C
    while ($true) {
        Start-Sleep -Seconds 1
    }
}
finally {
    Write-Host ""
    Write-Host "Shutting down all services..." -ForegroundColor Yellow

    # Kill all started processes
    @($backendJob, $celeryWorkerJob, $celeryBeatJob, $frontendJob) | ForEach-Object {
        if ($_ -and !$_.HasExited) {
            Stop-Process -Id $_.Id -Force -ErrorAction SilentlyContinue
        }
    }

    # Stop Docker services
    docker compose -f $composeFile down

    Write-Host "All services stopped." -ForegroundColor Green
}
