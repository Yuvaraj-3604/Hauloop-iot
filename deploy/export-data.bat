@echo off
REM Read-only export of the data stored on the dev server -> deploy\export-data.json (used to make the PDF reports)
cd /d "%~dp0"
set SERVER=frappe@164.52.215.82
ssh %SERVER% "cd ~/hauloop-iot/backend && .venv/bin/python - TN09BY7788" < export_data.py > export-data.json 2> export-data.err
