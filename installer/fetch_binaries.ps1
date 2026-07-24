# Download zapret2 Windows binaries into exe/ + lua/ + windivert.filter/
# Run from repo root or installer/
$ErrorActionPreference = "Stop"
$Root = Split-Path $PSScriptRoot -Parent
if (-not (Test-Path (Join-Path $Root "presets"))) { $Root = $PSScriptRoot }

$tmp = Join-Path $env:TEMP ("zapretix-fetch-" + [guid]::NewGuid().ToString("n"))
New-Item -ItemType Directory -Force -Path $tmp | Out-Null
try {
    $zip = Join-Path $tmp "bundle.zip"
    Write-Host "Downloading zapret-win-bundle..."
    Invoke-WebRequest -Uri "https://github.com/bol-van/zapret-win-bundle/archive/refs/heads/master.zip" -OutFile $zip -UseBasicParsing
    Expand-Archive $zip -DestinationPath $tmp -Force
    $ww = Join-Path $tmp "zapret-win-bundle-master\zapret-winws"
    if (-not (Test-Path (Join-Path $ww "winws2.exe"))) { throw "winws2.exe not found in bundle" }

    New-Item -ItemType Directory -Force -Path (Join-Path $Root "exe"), (Join-Path $Root "lua"), (Join-Path $Root "windivert.filter") | Out-Null
    Copy-Item "$ww\winws2.exe","$ww\WinDivert.dll","$ww\WinDivert64.sys","$ww\cygwin1.dll" (Join-Path $Root "exe") -Force
    Copy-Item "$ww\lua\zapret-lib.lua","$ww\lua\zapret-antidpi.lua","$ww\lua\zapret-auto.lua" (Join-Path $Root "lua") -Force
    Copy-Item "$ww\windivert.filter\*" (Join-Path $Root "windivert.filter") -Force
    Write-Host "OK -> $Root\exe , lua , windivert.filter"
}
finally {
    Remove-Item $tmp -Recurse -Force -ErrorAction SilentlyContinue
}
