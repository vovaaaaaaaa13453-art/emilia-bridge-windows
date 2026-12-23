@echo off
setlocal
cd /d "%~dp0"
where py.exe >nul 2>nul || goto nopython
py -3.12 -c "import struct; assert struct.calcsize('P')==8" || goto nopython
if not exist ".venv\Scripts\python.exe" py -3.12 -m venv .venv || goto failed
".venv\Scripts\python.exe" -m pip install --only-binary=:all: --disable-pip-version-check -r requirements.txt || goto failed
".venv\Scripts\python.exe" bridge.py doctor || goto failed
echo Setup completed. Run Start.cmd for available tests.
exit /b 0
:nopython
echo Install Python 3.12 64-bit from https://www.python.org/downloads/windows/ and run Install.cmd again.
exit /b 1
:failed
echo Setup failed. See the error above. No security settings were modified.
exit /b 1
