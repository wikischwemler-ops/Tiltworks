# Baut Tiltworks (eigenständig, ohne Python auf dem Ziel-PC) und den Installer.
# Aufruf im Repo-Ordner:  powershell -ExecutionPolicy Bypass -File tools\build_installer.ps1
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

$version = (Select-String -Path 'tiltworks\__init__.py' -Pattern '__version__ = "(.+)"').Matches[0].Groups[1].Value

Write-Host "Tests ..."
py -m pytest -q
if ($LASTEXITCODE -ne 0) { throw 'Tests fehlgeschlagen.' }

Write-Host "Grafiken ..."
py packaging\make_graphics.py
if ($LASTEXITCODE -ne 0) { throw 'Grafiken fehlgeschlagen (Pillow installiert?).' }

Write-Host "Baue Tiltworks $version ..."
if (Test-Path artifacts\publish) { Remove-Item -Recurse -Force artifacts\publish }
py -m PyInstaller --noconfirm --clean --distpath artifacts\publish --workpath artifacts\build tiltworks.spec
if ($LASTEXITCODE -ne 0) { throw 'PyInstaller fehlgeschlagen.' }

$iscc = @(
    "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe",
    "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
    "$env:ProgramFiles\Inno Setup 6\ISCC.exe"
) | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $iscc) { throw 'Inno Setup 6 nicht gefunden (https://jrsoftware.org/isinfo.php).' }

& $iscc "/DAppVersion=$version" packaging\tiltworks.iss
if ($LASTEXITCODE -ne 0) { throw 'Installer-Bau fehlgeschlagen.' }
Write-Host "Fertig: artifacts\installer\Tiltworks-Setup-$version.exe"
