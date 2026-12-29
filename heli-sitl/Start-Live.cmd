@echo off
cd /d "%~dp0"
echo Starting LibrePilot GCS and Blade 360. Close the live GCS to end this session.
start "" /b powershell.exe -NoProfile -WindowStyle Hidden -Command "for ($i=0;$i -lt 60;$i++) {try {if ((Invoke-WebRequest -UseBasicParsing -TimeoutSec 2 http://127.0.0.1:8765/).Content.Contains('Blade 360 flight range')) {Start-Process 'http://127.0.0.1:8765/';exit}} catch {}; Start-Sleep -Seconds 1}"
wsl.exe -d Ubuntu -- python3 lp/live/live.py
if errorlevel 1 pause
