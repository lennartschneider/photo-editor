@echo off
rem Startet Photo Editor: lokaler Server + eigenes Fenster ohne Adressleiste. Dieses Fenster offen lassen, solange du arbeitest.
cd /d "%~dp0"
rem Gemeinsames Design-System aktualisieren (holt die aktuelle design-system.css aus ..\Design System)
if exist "..\Design System\build.py" python "..\Design System\build.py" >nul 2>&1
rem App-Fenster (Chrome/Edge im App-Modus) erst oeffnen, wenn der Server bereit ist; ohne Chrome/Edge der Standardbrowser
start "" /b pythonw "%~dp0app_window.py" 8765 http://localhost:8765/index.html
rem server.py speichert die Einstellungen in photo-editor-library.json (Ort: unten links in der App aenderbar)
python server.py
pause
