@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist venv\Scripts\python.exe (
  echo First run setup.bat
  pause
  exit /b 1
)
venv\Scripts\python.exe -m pip install playwright
if errorlevel 1 goto failed
venv\Scripts\python.exe -m playwright install chromium
if errorlevel 1 goto failed
venv\Scripts\python.exe swagger_screenshots.py
if errorlevel 1 goto failed
start "" "%cd%\reports\swagger"
pause
exit /b 0
:failed
echo Screenshot check failed. Check the running server and Internet connection.
pause
exit /b 1
