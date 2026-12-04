@echo off
cd /d "%~dp0"
where py >nul 2>&1
if errorlevel 1 goto fallback
py -3 launch.py
if errorlevel 1 goto fail
exit /b
:fallback
python launch.py
if errorlevel 1 goto fail
exit /b
:fail
echo Install Python 3.10 or newer, then double-click this launcher again.
pause
