# Korean writing in room backgrounds for OpenCross: build\hd\map\mapbin\<room>.chip2 (RDE's HD room art, one file for
# every language), from tools\room_kr.json. tools\make_package.py puts build\hd\** into the mod's hd.dat overlay.
# Needs only Windows and the game (the .NET Framework's csc.exe compiles tools\room_kr.cs).
#   powershell -ExecutionPolicy Bypass -File tools\room_kr.ps1 [-GameDir <game folder>]
#   powershell -ExecutionPolicy Bypass -File tools\room_kr.ps1 -Render <room>    the whole room at 4x (build\report),
#                                                                                patched if build\hd holds its chip2
# Before / after of each sign: build\report\room_<room>.png
param([string]$GameDir = '', [string]$Render = '')
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$GameName = 'CHRONO CROSS  THE RADICAL DREAMERS EDITION'

function Find-GameDir {
    if ($GameDir) {
        if (Test-Path -LiteralPath (Join-Path $GameDir 'data\hd.dat')) { return (Resolve-Path -LiteralPath $GameDir).Path }
        throw "not the game folder (no data\hd.dat): $GameDir"
    }
    $cands = New-Object System.Collections.Generic.List[string]
    try {
        $steam = (Get-ItemProperty -Path 'HKCU:\Software\Valve\Steam' -ErrorAction Stop).SteamPath -replace '/', '\'
        $cands.Add((Join-Path $steam "steamapps\common\$GameName"))
        $vdf = Join-Path $steam 'steamapps\libraryfolders.vdf'
        if (Test-Path -LiteralPath $vdf) {
            foreach ($m in [regex]::Matches((Get-Content -LiteralPath $vdf -Raw), '"path"\s+"([^"]+)"')) {
                $cands.Add((Join-Path ($m.Groups[1].Value -replace '\\\\', '\') "steamapps\common\$GameName"))
            }
        }
    } catch { }
    $cands.Add("C:\Program Files (x86)\Steam\steamapps\common\$GameName")
    foreach ($c in $cands) { if (Test-Path -LiteralPath (Join-Path $c 'data\hd.dat')) { return $c } }
    throw 'game folder not found: pass -GameDir "<game folder>"'
}

$game = Find-GameDir
$src = Join-Path $PSScriptRoot 'room_kr.cs'
$exe = Join-Path $root 'build\tools\room_kr.exe'
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $exe) | Out-Null
if (-not (Test-Path -LiteralPath $exe) -or (Get-Item -LiteralPath $src).LastWriteTimeUtc -gt (Get-Item -LiteralPath $exe).LastWriteTimeUtc) {
    $csc = Join-Path ([Runtime.InteropServices.RuntimeEnvironment]::GetRuntimeDirectory()) 'csc.exe'
    & $csc /nologo /optimize+ "/out:$exe" /r:System.Drawing.dll /r:System.IO.Compression.dll /r:System.IO.Compression.FileSystem.dll /r:System.Web.Extensions.dll $src
    if ($LASTEXITCODE -ne 0) { throw 'room_kr.cs did not compile' }
}
$report = Join-Path $root 'build\report'
New-Item -ItemType Directory -Force -Path $report | Out-Null
$args1 = @($game, (Join-Path $PSScriptRoot 'room_kr.json'), (Join-Path $root 'build\hd'), $report)
if ($Render) {
    $args1 += @('render', $Render, (Join-Path $report "room_${Render}_full.png"))
    $patched = Join-Path $root "build\hd\map\mapbin\$Render.chip2"
    if (Test-Path -LiteralPath $patched) { $args1 += $patched }
}
& $exe @args1
if ($LASTEXITCODE -ne 0) { throw "room_kr failed (exit $LASTEXITCODE)" }
