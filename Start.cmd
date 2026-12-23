@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Run Install.cmd first.
  exit /b 1
)
if "%~1"=="" (
  ".venv\Scripts\python.exe" bridge.py --help
  pause
) else (
  ".venv\Scripts\python.exe" bridge.py %*
)
exit /b %errorlevel%
