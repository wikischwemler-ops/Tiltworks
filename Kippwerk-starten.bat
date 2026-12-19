@echo off
rem Kippwerk aus dem Quellcode starten (Vollbild, sucht das GoBalance-Board von selbst).
cd /d "%~dp0"
py -m kippwerk %*
