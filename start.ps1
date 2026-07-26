# MemoryVerse AI — one-click launcher (Windows PowerShell).
# Starts the backend + frontend (only if not already running) and opens the app.

$ErrorActionPreference = "Stop"
$root = $PSScriptRoot
$appUrl = "http://localhost:5173"

function Test-Port($port) {
  # Fast + interface-agnostic: checks the OS listener table (works whether the
  # server bound to IPv4 127.0.0.1 or IPv6 ::1). Test-NetConnection is slow/flaky.
  [bool](Get-NetTCPConnection -State Listen -LocalPort $port -ErrorAction SilentlyContinue)
}

Write-Host "== MemoryVerse AI ==" -ForegroundColor Cyan

# ---------- Backend ----------
$venvPy = Join-Path $root "backend\.venv\Scripts\python.exe"
if (-not (Test-Path $venvPy)) {
  Write-Host "First run: setting up backend..." -ForegroundColor Yellow
  Push-Location (Join-Path $root "backend")
  python -m venv .venv
  & $venvPy -m pip install --upgrade pip
  & $venvPy -m pip install -r requirements.txt
  if (-not (Test-Path ".env")) { Copy-Item ".env.example" ".env" }
  Pop-Location
}

if (Test-Port 8000) {
  Write-Host "Backend already running on :8000" -ForegroundColor DarkGray
} else {
  Write-Host "Starting backend on :8000..." -ForegroundColor Green
  Start-Process powershell -ArgumentList @(
    "-NoExit", "-Command",
    "Set-Location '$root\backend'; .\.venv\Scripts\python.exe -m uvicorn app.main:app --port 8000"
  )
}

# ---------- Frontend ----------
if (-not (Test-Path (Join-Path $root "frontend\node_modules"))) {
  Write-Host "First run: installing frontend deps..." -ForegroundColor Yellow
  Push-Location (Join-Path $root "frontend")
  npm install
  Pop-Location
}

if (Test-Port 5173) {
  Write-Host "Frontend already running on :5173" -ForegroundColor DarkGray
} else {
  Write-Host "Starting frontend on :5173..." -ForegroundColor Green
  Start-Process powershell -ArgumentList @(
    "-NoExit", "-Command",
    "Set-Location '$root\frontend'; npm run dev"
  )
}

# ---------- Wait, then open the browser ----------
Write-Host "Waiting for the app to be ready..." -ForegroundColor Cyan
for ($i = 0; $i -lt 60; $i++) {
  if (Test-Port 5173) { break }
  Start-Sleep -Milliseconds 500
}
Start-Sleep -Seconds 1
Start-Process $appUrl

Write-Host ""
Write-Host "MemoryVerse AI is open at $appUrl" -ForegroundColor Green
Write-Host "  Backend API docs: http://localhost:8000/docs" -ForegroundColor DarkGray
Write-Host "  (Close the two PowerShell windows to stop the servers.)" -ForegroundColor DarkGray
Write-Host "  Tip: python backend\seed_sample_data.py --reset  -> load demo data" -ForegroundColor DarkGray
