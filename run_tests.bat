@echo off
REM ============================================================
REM  Expense Tracker App - automated test runner (Windows)
REM ============================================================
title Expense Tracker App - Tests
echo.
echo Running the automated Pytest suite...
echo.

set PYTHON_CMD=py -3.12
%PYTHON_CMD% --version >nul 2>&1
if errorlevel 1 set PYTHON_CMD=python

%PYTHON_CMD% -m pytest tests/ -v --tb=short
echo.
echo Test report is saved by scripts\run_tests_report.py if used.
pause
