@echo off
echo ============================
echo   Complaint Platform Server
echo ============================
echo.
cd /d "%~dp0backend"
echo Starting server...
echo.
echo API Docs: http://localhost:8000/docs
echo.
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
pause
