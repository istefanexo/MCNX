# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 istefanexo (https://github.com/istefanexo)
# Builds Nexo.exe, Nexo-Setup-1.0.0.exe, Nexo-Portable-1.0.0.zip, and SHA256SUMS.txt

param(
    [string]$Version = "1.0.0"
)

$ErrorActionPreference = "Stop"
$Root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Set-Location $Root

Write-Host "==> 1. Running unit tests..."
python -m unittest discover -s tests -v
if ($LASTEXITCODE -ne 0) { throw "Unit tests failed" }

Write-Host "==> 2. Building Nexo.exe via PyInstaller..."
python -m PyInstaller --noconfirm --clean Nexo.spec
if ($LASTEXITCODE -ne 0) { throw "PyInstaller build failed" }

$ExePath = Join-Path $Root "dist\Nexo.exe"
if (-not (Test-Path $ExePath)) { throw "dist\Nexo.exe not found" }

Write-Host "==> 3. Running Nexo.exe --selftest..."
$p = Start-Process -FilePath $ExePath -ArgumentList "--selftest" -Wait -PassThru
if ($p.ExitCode -ne 0) { throw "Selftest failed with exit code $($p.ExitCode)" }

$ReleaseDir = Join-Path $Root "release"
New-Item -ItemType Directory -Force -Path $ReleaseDir | Out-Null

Write-Host "==> 4. Building Portable package (Nexo-Portable-$Version.zip)..."
$PortStage = Join-Path $ReleaseDir "Nexo-Portable-$Version"
if (Test-Path $PortStage) { Remove-Item -LiteralPath $PortStage -Recurse -Force }
New-Item -ItemType Directory -Force -Path $PortStage | Out-Null
Copy-Item -LiteralPath $ExePath -Destination (Join-Path $PortStage "Nexo.exe") -Force
Copy-Item -LiteralPath (Join-Path $Root "LICENSE") -Destination (Join-Path $PortStage "LICENSE") -Force
Copy-Item -LiteralPath (Join-Path $Root "NOTICE") -Destination (Join-Path $PortStage "NOTICE") -Force
Copy-Item -LiteralPath (Join-Path $Root "README.md") -Destination (Join-Path $PortStage "README.md") -Force
Set-Content -LiteralPath (Join-Path $PortStage "nexo-portable.flag") -Value "portable=1`n# Keep this file next to Nexo.exe to store all settings, accounts (DPAPI), caches and logs in ./Nexo-Data/." -Encoding UTF8
Set-Content -LiteralPath (Join-Path $PortStage "LEIA-ME-PORTABLE.txt") -Value @"
Nexo v$Version — Versão Portátil (Official by istefanexo)
https://github.com/istefanexo

COMO USAR:
1. Extraia esta pasta em qualquer local (PC ou pendrive).
2. Execute Nexo.exe.
3. Por causa do arquivo 'nexo-portable.flag', todas as configurações, conta (cifrada por DPAPI), cache e logs ficam salvos dentro de .\Nexo-Data\ ao lado do executável.

Licença: Apache License 2.0 (veja LICENSE e NOTICE).
"@ -Encoding UTF8

$PortZip = Join-Path $ReleaseDir "Nexo-Portable-$Version.zip"
if (Test-Path $PortZip) { Remove-Item -LiteralPath $PortZip -Force }
Compress-Archive -Path (Join-Path $PortStage "*") -DestinationPath $PortZip -CompressionLevel Optimal
Remove-Item -LiteralPath $PortStage -Recurse -Force

Write-Host "==> 5. Building Windows Setup Installer (Nexo-Setup-$Version.exe)..."
$IsccCandidates = @(@(
    (Get-Command iscc -ErrorAction SilentlyContinue | ForEach-Object { $_.Source }),
    "C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
    "C:\Program Files\Inno Setup 6\ISCC.exe",
    (Join-Path $env:LOCALAPPDATA "Programs\Inno Setup 6\ISCC.exe")
) | Where-Object { $_ -and (Test-Path $_) })

if ($IsccCandidates.Count -gt 0) {
    $Iscc = $IsccCandidates[0]
    & $Iscc (Join-Path $Root "installer\Nexo.iss")
    if ($LASTEXITCODE -ne 0) { throw "Inno Setup compilation failed" }
} else {
    Write-Warning "ISCC.exe (Inno Setup 6) not found — skipped Setup .exe generation."
}

Write-Host "==> 6. Writing SHA256SUMS.txt..."
$Artifacts = Get-ChildItem -LiteralPath $ReleaseDir -File | Where-Object { $_.Name -like "Nexo-*" }
$Sums = foreach ($a in $Artifacts) {
    $h = (Get-FileHash -LiteralPath $a.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
    "$h  $($a.Name)"
}
Set-Content -LiteralPath (Join-Path $ReleaseDir "SHA256SUMS.txt") -Value $Sums -Encoding ASCII

Write-Host "==> Release artifacts ready in $ReleaseDir"
Get-ChildItem -LiteralPath $ReleaseDir | Select-Object Name, Length | Format-Table -AutoSize
