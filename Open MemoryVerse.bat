@echo off
REM Double-click this file to launch MemoryVerse AI and open it in your browser.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0start.ps1"
if %ERRORLEVEL% NEQ 0 (
  echo.
  echo Something went wrong. Press any key to close.
  pause >nul
)
