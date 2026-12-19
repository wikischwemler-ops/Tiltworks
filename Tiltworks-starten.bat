@echo off
rem Tiltworks aus dem Quellcode starten (Vollbild, sucht das GoBalance-Board von selbst).
cd /d "%~dp0"
py -m tiltworks %*
