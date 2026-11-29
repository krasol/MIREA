@echo off
cd /d "%~dp0"
chcp 65001 >nul
venv\Scripts\python.exe -m pip install playwright || goto fail
venv\Scripts\python.exe -m playwright install chromium || goto fail
venv\Scripts\python.exe -X utf8 swagger_screenshots.py
pause
exit /b
:fail
echo Playwright installation failed.
pause
exit /b 1
