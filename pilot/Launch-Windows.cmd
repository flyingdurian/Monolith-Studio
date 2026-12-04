@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe py -3 -m venv .venv
if errorlevel 1 goto fail
if not exist .star-office-ui\backend\app.py (
 .venv\Scripts\python.exe launch.py --install-office
) else (
 .venv\Scripts\python.exe launch.py
)
if errorlevel 1 goto fail
exit /b
:fail
echo Setup failed. Try .venv\Scripts\python.exe launch.py --desk-only
pause
