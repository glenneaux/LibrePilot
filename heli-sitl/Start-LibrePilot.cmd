@echo off
cd /d "%~dp0"
wsl.exe -d Ubuntu -- bash lp/launch.sh
if errorlevel 1 pause
