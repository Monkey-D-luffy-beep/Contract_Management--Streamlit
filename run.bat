@echo off
REM Start both API and Dashboard

echo Starting Contract Management POC...
echo.

REM Start API server in background
start "API Server" cmd /k "venv\Scripts\activate && python -m uvicorn app.main:app --reload"

REM Wait a moment for API to start
timeout /t 3 /nobreak >nul

REM Start Streamlit dashboard
start "Dashboard" cmd /k "venv\Scripts\activate && streamlit run app/dashboard.py"

echo.
echo Services starting...
echo   API: http://localhost:8000
echo   API Docs: http://localhost:8000/docs
echo   Dashboard: http://localhost:8501
echo.
