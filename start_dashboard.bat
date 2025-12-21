@echo off
title LoL Analytics Dashboard Launcher
color 0A

echo.
echo ================================================
echo    League of Legends Analytics Dashboard
echo ================================================
echo.
echo Starting services...
echo.

REM Start Flask API in a new window
start "Flask API Server" cmd /k "cd /d %~dp0 && color 02 && echo === FLASK API SERVER === && .venv\Scripts\python.exe api/app.py"

REM Wait 3 seconds for Flask to start
timeout /t 3 /nobreak >nul

REM Start Streamlit Dashboard in a new window
start "Streamlit Dashboard" cmd /k "cd /d %~dp0 && color 03 && echo === STREAMLIT DASHBOARD === && .venv\Scripts\streamlit.exe run streamlit_dashboard.py"

REM Wait 5 seconds for Streamlit to start
timeout /t 5 /nobreak >nul

echo.
echo ================================================
echo Services Started!
echo ================================================
echo.
echo Flask API:            http://localhost:5000
echo Streamlit Dashboard:  http://localhost:8501
echo.
echo Opening dashboard in your browser...
echo.

REM Open the dashboard in default browser
start http://localhost:8501

echo.
echo Keep the Flask and Streamlit windows open!
echo Close this window when you're done.
echo.
pause
