
@echo off
title College Admission Portal

cd /d "%~dp0"

echo ======================================
echo   COLLEGE ADMISSION PORTAL
echo ======================================
echo.
echo Starting Flask Server...

start "Flask Server" cmd /k "cd /d "%~dp0" && call venv\Scripts\activate.bat && python app.py"

echo Waiting for server to start...
timeout /t 4 /nobreak >nul

start "" http://127.0.0.1:5000/

echo.
echo Website opened in your browser!
echo.
pause
