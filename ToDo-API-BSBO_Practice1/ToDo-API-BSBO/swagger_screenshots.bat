@echo off
cd /d "%~dp0"
venv\Scripts\python.exe -m pip install playwright || goto fail
venv\Scripts\python.exe -m playwright install chromium || goto fail
venv\Scripts\python.exe swagger_screenshots.py
pause
exit /b
:fail
echo Playwright installation failed.
pause
exit /b 1
