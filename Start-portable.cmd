@echo off
setlocal
cd /d "%~dp0"
if "%~1"=="" (
  "python\python.exe" bridge.py --help
  pause
) else (
  "python\python.exe" bridge.py %*
)
exit /b %errorlevel%
