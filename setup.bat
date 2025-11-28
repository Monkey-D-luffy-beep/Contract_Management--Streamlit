@echo off
REM Contract Management POC - Quick Start Script for Windows
echo.
echo ========================================
echo   Contract Management POC - Setup
echo ========================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.10+ from https://python.org
    pause
    exit /b 1
)

REM Create virtual environment if it doesn't exist
if not exist "venv" (
    echo Creating virtual environment...
    python -m venv venv
)

REM Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat

REM Install dependencies
echo Installing dependencies...
pip install -r requirements.txt

REM Create .env file if it doesn't exist
if not exist ".env" (
    echo Creating .env file...
    copy .env.example .env
)

REM Run database seed
echo.
echo Seeding database with sample data...
python scripts\seed_database.py

echo.
echo ========================================
echo   Setup Complete!
echo ========================================
echo.
echo To start the API server:
echo   python -m uvicorn app.main:app --reload
echo.
echo To start the dashboard:
echo   streamlit run app/dashboard.py
echo.
echo API Documentation: http://localhost:8000/docs
echo Dashboard: http://localhost:8501
echo.
pause
