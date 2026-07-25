# MemoryVerse AI — one-command launcher (Windows PowerShell).
# Starts the FastAPI backend and the Vite frontend, each in its own window.

$ErrorActionPreference = "Stop"
$root = $PSScriptRoot

# --- Backend ---
$venvPy = Join-Path $root "backend\.venv\Scripts\python.exe"
if (-not (Test-Path $venvPy)) {
    Write-Host "Setting up backend virtual environment (first run)..." -ForegroundColor Cyan
    Push-Location (Join-Path $root "backend")
    python -m venv .venv
    & $venvPy -m pip install --upgrade pip
    & $venvPy -m pip install -r requirements.txt
    if (-not (Test-Path ".env")) { Copy-Item ".env.example" ".env" }
    Pop-Location
}

Write-Host "Starting backend on http://localhost:8000 ..." -ForegroundColor Green
Start-Process powershell -ArgumentList @(
    "-NoExit", "-Command",
    "Set-Location '$root\backend'; .\.venv\Scripts\python.exe -m uvicorn app.main:app --port 8000"
)

# --- Frontend ---
if (-not (Test-Path (Join-Path $root "frontend\node_modules"))) {
    Write-Host "Installing frontend dependencies (first run)..." -ForegroundColor Cyan
    Push-Location (Join-Path $root "frontend")
    npm install
    Pop-Location
}

Write-Host "Starting frontend on http://localhost:5173 ..." -ForegroundColor Green
Start-Process powershell -ArgumentList @(
    "-NoExit", "-Command",
    "Set-Location '$root\frontend'; npm run dev"
)

Write-Host ""
Write-Host "MemoryVerse AI is starting up." -ForegroundColor Yellow
Write-Host "  Frontend: http://localhost:5173"
Write-Host "  Backend : http://localhost:8000/docs"
Write-Host ""
Write-Host "Tip: run 'python backend\seed_sample_data.py --reset' to load demo data." -ForegroundColor DarkGray
