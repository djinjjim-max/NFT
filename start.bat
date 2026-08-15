@echo off
REM MRKT Analyzer — one-click starter.
REM Runs start.ps1 with ExecutionPolicy bypass so it works even on locked-down machines.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0start.ps1"
if errorlevel 1 pause
