@echo off
title WT HUD Launcher
echo ========================================
echo   War Thunder HUD One-Click Launcher
echo ========================================
echo.
echo   Auto-detect game mode and start HUD
echo   Ctrl+C to exit
echo.
echo Starting...
echo.
REM Run with pythonw.exe: daemon mode stays in background, no console window.
REM Runtime status is written to wt_hud_*.log
REM NOTE: this file must stay pure ASCII -- cmd.exe reads .bat with the
REM system ANSI codepage, so UTF-8 Chinese text gets parsed as commands.
REM Prefer the workspace venv .venv_wt: the managed python's site-packages
REM gets wiped periodically and then the HUD cannot start (PyQt5 gone).
REM ---- dependency bootstrap: ensure .venv_wt + PyQt5 (stdlib-only) ----
REM wt_deps.py never imports PyQt5, so the managed python can run it even
REM when the managed site-packages was wiped. It creates/repairs .venv_wt.
set "BOOT=C:\Users\Administrator\.workbuddy\binaries\python\versions\3.13.12\python.exe"
if not exist "%BOOT%" set "BOOT=python"
"%BOOT%" -u "J:\Quant\wt_deps.py" --check
if errorlevel 1 (
  echo.
  echo Dependency check failed. See wt_deps.log
  pause
  exit /b 1
)

REM Resolve PYW AFTER the check: it may have just created .venv_wt.
set "PYW=J:\Quant\.venv_wt\Scripts\pythonw.exe"
if not exist "%PYW%" set "PYW=C:\Users\Administrator\.workbuddy\binaries\python\versions\3.13.12\pythonw.exe"
"%PYW%" "J:\Quant\wt_hud_launcher.py" --watch
echo.
pause
