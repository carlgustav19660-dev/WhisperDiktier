@echo off
cd /d "%~dp0"
.venv\Scripts\python.exe tools\screenshots.py > docs\screenshots\log.txt 2>&1
