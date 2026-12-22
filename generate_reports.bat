@echo off
REM ============================================================
REM  Expense Tracker App - regenerate dataset, charts and reports
REM ============================================================
title Expense Tracker App - Regeneration
echo.

set PYTHON_CMD=py -3.12
%PYTHON_CMD% --version >nul 2>&1
if errorlevel 1 set PYTHON_CMD=python

echo [1/3] Regenerating the synthetic dataset (fixed seed)...
%PYTHON_CMD% scripts\generate_dataset.py

echo.
echo [2/3] Generating static EDA charts...
%PYTHON_CMD% scripts\generate_charts.py

echo.
echo [3/3] Generating the financial report pack (CSV/Excel/TXT/PDF)...
%PYTHON_CMD% scripts\generate_reports.py

echo.
echo Done. Outputs are in outputs\reports and images\graphs.
pause
