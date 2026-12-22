@echo off
REM ============================================================
REM  Expense Tracker App - Windows quick launcher
REM  Run: double-click this file, or execute from PowerShell:
REM       .\run_project.bat
REM ============================================================
title Expense Tracker App
echo.
echo ============================================
echo   EXPENSE TRACKER APP (Data Science Project)
echo   Developed by Mohammad Tashfeen
echo ============================================
echo.

REM Use Python 3.12 launcher when available, else fall back
set PYTHON_CMD=py -3.12
%PYTHON_CMD% --version >nul 2>&1
if errorlevel 1 (
    echo [info] py -3.12 not found, falling back to default python...
    set PYTHON_CMD=python
)

echo [1/4] Checking Python version:
%PYTHON_CMD% --version

echo [2/4] Installing dependencies (only missing ones are downloaded)...
%PYTHON_CMD% -m pip install -r requirements.txt

echo [3/4] Preparing sample dataset if missing...
if not exist "data\raw\sample_transactions_raw.csv" (
    %PYTHON_CMD% scripts\generate_dataset.py
) else (
    echo     Sample dataset already present - skipping generation.
)

echo [4/4] Starting the web application...
echo.
echo   The app opens at http://localhost:8501
echo   Use "Continue as Guest (demo)" to explore instantly, or create
echo   your own account. Press Ctrl+C here to stop the server.
echo.
%PYTHON_CMD% -m streamlit run app\main.py

pause
