@echo off
cd /d "%~dp0"
chcp 65001 >nul
venv\Scripts\python.exe -X utf8 -m uvicorn main:app --host 127.0.0.1 --port 8000
pause
