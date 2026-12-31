@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  py -3.12 -m venv .venv || python -m venv .venv
)
if not exist ".venv\Scripts\python.exe" goto fail
if not exist ".venv\fraudshield-ready" (
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt
  if errorlevel 1 goto fail
  echo ready > ".venv\fraudshield-ready"
)
".venv\Scripts\python.exe" launch.py
if errorlevel 1 goto fail
exit /b 0
:fail
echo Startup failed. Check the message above and ensure Python 3.12 is installed.
pause
exit /b 1
