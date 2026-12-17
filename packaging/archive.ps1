$ErrorActionPreference="Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)
$python=".\.venv\Scripts\python.exe"
$dest = 'dist\AirCapsule'
Copy-Item LICENSE, LICENSE.xiaomi-cloud, README.md, packaging\THIRD-PARTY.txt -Destination $dest
Copy-Item docs, packaging\licenses -Destination $dest -Recurse -Force
Copy-Item (Join-Path (& $python -c "import sys;print(sys.base_prefix)") LICENSE.txt) "$dest\licenses\Python.txt"
Get-ChildItem .venv\Lib\site-packages -Directory -Filter '*.dist-info' | ForEach-Object {
    $name = $_.BaseName
    Get-ChildItem $_.FullName -Recurse -File | Where-Object { $_.Name -match '^(LICENSE|COPYING|NOTICE)(\.|$)' } | ForEach-Object {
        Copy-Item -LiteralPath $_.FullName -Destination "$dest\licenses\$name-$($_.Name)"
    }
}
$zip = 'dist\AirCapsule-v0.1.0-windows-x64.zip'
Compress-Archive -Path $dest -DestinationPath $zip -Force
$hash = (Get-FileHash $zip -Algorithm SHA256).Hash.ToLowerInvariant()
"$hash  $(Split-Path $zip -Leaf)" | Set-Content "$zip.sha256" -Encoding ascii

