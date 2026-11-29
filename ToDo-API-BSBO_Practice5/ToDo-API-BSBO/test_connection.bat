@echo off
cd /d "%~dp0"
chcp 65001 >nul
venv\Scripts\python.exe -X utf8 test_connection.py
set RC=%errorlevel%
pause
exit /b %RC%
