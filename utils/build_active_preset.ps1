# Build utils/preset-active.txt from a named preset + GameFilter state.
# Rewrites relative @paths and list/bin paths to absolute so winws2 works as a service.
param(
    [Parameter(Mandatory = $true)][string]$PresetName,
    [string]$Root = ""
)

if ([string]::IsNullOrWhiteSpace($Root)) {
    $Root = Split-Path $PSScriptRoot -Parent
}
if (-not (Test-Path (Join-Path $Root "presets"))) {
    Write-Error "Invalid Root (presets not found): $Root"
    exit 1
}

$presetsDir = Join-Path $Root "presets"
$utilsDir = Join-Path $Root "utils"
$gameDir = Join-Path $presetsDir "_game"
$src = Join-Path $presetsDir ($PresetName + ".txt")
if (-not (Test-Path -LiteralPath $src)) {
    Write-Error "Preset not found: $src"
    exit 1
}

$gameFlag = Join-Path $utilsDir "game_filter.enabled"
$mode = $null
if (Test-Path -LiteralPath $gameFlag) {
    $mode = (Get-Content -LiteralPath $gameFlag -TotalCount 1).Trim().ToLowerInvariant()
}

function Make-Abs([string]$line) {
    # --blob=name:@rel  / --lua-init=@rel / --wf-raw-part=@rel / path=lists/... / path=bin/...
    if ($line -match '^(--(?:blob|lua-init|wf-raw-part)=(?:[^:@]+:)?)@(.+)$') {
        $prefix = $Matches[1]
        $rel = $Matches[2] -replace '/', '\'
        $abs = Join-Path $Root $rel
        return ($prefix + "@" + $abs)
    }
    if ($line -match '^(--(?:hostlist|hostlist-exclude|ipset|ipset-exclude)=)(.+)$') {
        $prefix = $Matches[1]
        $path = $Matches[2]
        if ($path -notmatch '^[A-Za-z]:[\\/]' -and $path -notmatch '^\\\\') {
            $path = Join-Path $Root ($path -replace '/', '\')
        }
        return ($prefix + $path)
    }
    return $line
}

function Patch-Wf([string]$line) {
    if ($null -eq $mode -or $mode -eq "") { return $line }
    if ($line -match '^--wf-tcp-out=(.+)$') {
        $ports = $Matches[1]
        if ($mode -eq "all" -or $mode -eq "tcp") {
            if ($ports -notmatch '1024-65535') { $ports = "$ports,1024-65535" }
        }
        return "--wf-tcp-out=$ports"
    }
    if ($line -match '^--wf-udp-out=(.+)$') {
        $ports = $Matches[1]
        if ($mode -eq "all" -or $mode -eq "udp") {
            if ($ports -notmatch '1024-65535') { $ports = "$ports,1024-65535" }
        }
        return "--wf-udp-out=$ports"
    }
    return $line
}

$lines = Get-Content -LiteralPath $src | ForEach-Object {
    $t = $_.TrimEnd()
    if ($t -eq "" -or $t.StartsWith("#")) { return $t }
    Make-Abs (Patch-Wf $t)
}

$out = New-Object System.Collections.Generic.List[string]
foreach ($l in $lines) { [void]$out.Add($l) }

# Append game fragments
$tcpFrag = Join-Path $gameDir ($PresetName + ".tcp.txt")
$udpFrag = Join-Path $gameDir ($PresetName + ".udp.txt")
if ($mode -eq "all" -or $mode -eq "tcp") {
    if (Test-Path -LiteralPath $tcpFrag) {
        Get-Content -LiteralPath $tcpFrag | ForEach-Object {
            $t = $_.TrimEnd()
            if ($t -eq "" -or $t.StartsWith("#")) { [void]$out.Add($t); return }
            # fix filter-tcp placeholder already converted to 1024-65535 in fragment
            [void]$out.Add((Make-Abs $t))
        }
    }
}
if ($mode -eq "all" -or $mode -eq "udp") {
    if (Test-Path -LiteralPath $udpFrag) {
        Get-Content -LiteralPath $udpFrag | ForEach-Object {
            $t = $_.TrimEnd()
            if ($t -eq "" -or $t.StartsWith("#")) { [void]$out.Add($t); return }
            [void]$out.Add((Make-Abs $t))
        }
    }
}

$active = Join-Path $utilsDir "preset-active.txt"
$state = Join-Path $utilsDir "current_preset.txt"
$utf8NoBom = New-Object System.Text.UTF8Encoding $false
[System.IO.File]::WriteAllLines($active, $out.ToArray(), $utf8NoBom)
[System.IO.File]::WriteAllText($state, $PresetName + "`n", $utf8NoBom)
Write-Output "Built $active from preset '$PresetName' (game=$mode)"
