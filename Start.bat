@echo off
rem Startet Photo Editor: kleiner lokaler Server + Browser. Fenster offen lassen, solange du arbeitest.
cd /d "%~dp0"
rem Gemeinsames Design-System aktualisieren (holt die aktuelle design-system.css aus ..\Design System)
if exist "..\Design System\build.py" python "..\Design System\build.py" >nul 2>&1
rem Browser erst oeffnen, wenn der Server bereit ist (sonst kurz eine Fehlerseite)
if exist "..\Design System\open_when_ready.py" (start "" /b pythonw "..\Design System\open_when_ready.py" 8765 http://localhost:8765/index.html) else (start "" http://localhost:8765/index.html)
rem server.py speichert die Einstellungen in photo-editor-library.json in diesem Ordner
python server.py
pause
