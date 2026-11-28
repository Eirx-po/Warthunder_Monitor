@echo off
title WT Air HUD
echo ========================================
echo   War Thunder Air Battle HUD
echo ========================================
echo.
echo   1. Game must be windowed or borderless
echo   2. HUD transparent / topmost / click-through
echo   3. Ctrl+C to exit
echo.
echo Starting...
echo.
REM ---- dependency bootstrap: ensure .venv_wt + PyQt5 (stdlib-only) ----
set "BOOT=C:\Users\Administrator\.workbuddy\binaries\python\versions\3.13.12\python.exe"
if not exist "%BOOT%" set "BOOT=python"
"%BOOT%" -u "J:\Quant\wt_deps.py" --check
if errorlevel 1 (
  echo.
  echo Dependency check failed. See wt_deps.log
  pause
  exit /b 1
)

REM Resolve PY AFTER the check: it may have just created .venv_wt.
set "PY=J:\Quant\.venv_wt\Scripts\python.exe"
if not exist "%PY%" set "PY=C:\Users\Administrator\.workbuddy\binaries\python\versions\3.13.12\python.exe"
"%PY%" -u "J:\Quant\wt_air_hud\main.py"
echo.
echo HUD exited.
pause
