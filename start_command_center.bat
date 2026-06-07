@echo off
title InsightForge Command Center
echo.
echo  ========================================
echo   InsightForge Command Center
echo   Starting Streamlit Dashboard...
echo  ========================================
echo.

cd /d "%~dp0"

:: Activate venv if it exists
if exist "venv\Scripts\activate.bat" (
    call venv\Scripts\activate.bat
    echo  [OK] Virtual environment activated
) else (
    echo  [!] No venv found. Using system Python.
)

echo  [..] Launching Streamlit on http://localhost:8501
echo.
streamlit run frontend/app.py --server.port 8501 --server.headless true

pause
