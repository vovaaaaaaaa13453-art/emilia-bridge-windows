# Build a self-contained offline setup executable on Windows x64 with Python 3.12.
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
Set-Location $root
$work = Join-Path $root 'build-payload'
if (Test-Path $work) { throw 'build-payload exists; use a fresh checkout for reproducible builds' }
New-Item $work -ItemType Directory | Out-Null
$payload = Join-Path $work 'payload'
New-Item $payload -ItemType Directory | Out-Null
$pythonZip = Join-Path $work 'python.zip'
$pythonUrl = 'https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip'
Invoke-WebRequest -UseBasicParsing -Uri $pythonUrl -OutFile $pythonZip
# Official Python release page lists this checksum; also record SHA256 for traceability.
if ((Get-FileHash $pythonZip -Algorithm MD5).Hash.ToLower() -ne "fe8ef205f2e9c3ba44d0cf9954e1abd3") { throw "Python archive checksum mismatch" }
Get-FileHash $pythonZip -Algorithm SHA256
Expand-Archive $pythonZip (Join-Path $payload 'python')
$pythonDir = Join-Path $payload 'python'
$packages = Join-Path $pythonDir 'Lib\site-packages'
New-Item -ItemType Directory -Force $packages | Out-Null
@('python312.zip','.','Lib\site-packages','import site') | Set-Content -Encoding ascii (Join-Path $pythonDir 'python312._pth')
python -m pip install --only-binary=:all: --disable-pip-version-check --target $packages -r requirements.txt
if ($LASTEXITCODE) { throw 'Dependency installation failed' }
Copy-Item bridge.py,safe_windows.py,audio_router.py,README.md,requirements.txt,LICENSE -Destination $payload
Copy-Item Start-portable.cmd (Join-Path $payload 'Start.cmd')
& (Join-Path $pythonDir 'python.exe') (Join-Path $payload 'bridge.py') doctor
if ($LASTEXITCODE) { throw 'Portable doctor failed' }
& (Join-Path $pythonDir 'python.exe') -c "import site; site.addsitedir(r'$packages'); import win32gui, win32com.client, pywinauto, windows_capture, pyaudiowpatch, pycaw.pycaw, playwright.sync_api; print('Portable imports OK')"
if ($LASTEXITCODE) { throw 'Portable dependency import smoke test failed' }
python -c "import pathlib,zipfile; r=pathlib.Path('build-payload/payload'); z=zipfile.ZipFile('build-payload/payload.zip','w',zipfile.ZIP_DEFLATED); [z.write(p,p.relative_to(r).as_posix()) for p in r.rglob('*') if p.is_file()]; z.close()"
(Get-FileHash (Join-Path $work 'payload.zip') -Algorithm SHA256).Hash.ToLower() | Set-Content -Encoding ascii (Join-Path $work 'payload.sha256')
python -m pip install --disable-pip-version-check pyinstaller==6.15.0
if ($LASTEXITCODE) { throw 'PyInstaller setup failed' }
python -m PyInstaller --noconfirm --clean --onefile --name EmiliaBridgeSetup --add-data 'build-payload/payload.zip;.' --add-data 'build-payload/payload.sha256;.' setup_windows.py
if ($LASTEXITCODE) { throw 'Setup build failed' }
$test = Join-Path $work 'install-test'
& '.\dist\EmiliaBridgeSetup.exe' --dest $test --no-pause
if ($LASTEXITCODE) { throw 'Installer smoke test failed' }
Get-FileHash '.\dist\EmiliaBridgeSetup.exe' -Algorithm SHA256
