$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
$python = '.\.venv\Scripts\python.exe'
& $python -m PyInstaller --noconfirm --clean --log-level WARN --windowed --onedir --noupx --name AirCapsule --specpath build --distpath dist --workpath build\work --icon "$PWD\glass\app.ico" --version-file "$PWD\packaging\version.txt" --add-data "$PWD\glass;glass" --hidden-import Crypto.Cipher.ARC4 --hidden-import pairing --hidden-import xiaomi_qr "$PWD\aircapsule.py"
if ($LASTEXITCODE) {throw 'PyInstaller failed'}

& "$PSScriptRoot\archive.ps1"
