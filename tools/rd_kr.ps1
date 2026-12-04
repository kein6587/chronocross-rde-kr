# Korean RADICAL DREAMERS (the text adventure in the RDE): build\rd\radicaldreamers.dat and build\rd\rd_exe_patch.json
# (what the installer applies to RADICALDREAMERS.exe), from tools\rd_kr.json, text\rd\rd_*.json and the game's originals.
# Needs only Windows (the .NET Framework's csc.exe compiles tools\rd_kr.cs).
#   powershell -ExecutionPolicy Bypass -File tools\rd_kr.ps1 [-GameDir <game folder>]
# The originals: backup\radicaldreamers.dat and backup\RADICALDREAMERS.exe, copied from the game folder the first time
# (only when they are the originals tools\rd_kr.json names).
# Also: build\rd\RADICALDREAMERS.exe (the patched exe, for tests\rd_check.ps1 -Exe), build\rd\fonts\*.ttf (the fonts
# before encryption), build\report\rd_title.png (the subtitle: English, Japanese, Korean).
param([string]$GameDir = '')
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$GameName = 'CHRONO CROSS  THE RADICAL DREAMERS EDITION'
$cfg = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'rd_kr.json') -Raw -Encoding UTF8 | ConvertFrom-Json

function Find-GameDir {
    if ($GameDir) { return $GameDir }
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
    foreach ($c in $cands) { if (Test-Path -LiteralPath (Join-Path $c 'data\radicaldreamers.dat')) { return $c } }
    return ''
}

# backup\<name>: the original, from the game folder when it is still the original
$backup = Join-Path $root 'backup'
New-Item -ItemType Directory -Force -Path $backup | Out-Null
foreach ($pair in @(@('radicaldreamers.dat', 'data\radicaldreamers.dat', $cfg.dat_sha256), @('RADICALDREAMERS.exe', 'RADICALDREAMERS.exe', $cfg.exe_sha256))) {
    $keep = Join-Path $backup $pair[0]
    if ((Test-Path -LiteralPath $keep) -and (Get-FileHash -LiteralPath $keep).Hash -eq $pair[2]) { continue }
    $game = Find-GameDir
    $src = if ($game) { Join-Path $game $pair[1] } else { '' }
    if (-not $src -or -not (Test-Path -LiteralPath $src) -or (Get-FileHash -LiteralPath $src).Hash -ne $pair[2]) {
        throw "need the original $($pair[1]) (SHA-256 $($pair[2])) in backup\ or the game folder: uninstall the patch or verify the game files in Steam first"
    }
    Copy-Item -LiteralPath $src -Destination $keep -Force
    Write-Host "backup\$($pair[0]) <- $src"
}

$src = Join-Path $PSScriptRoot 'rd_kr.cs'
$exe = Join-Path $root 'build\tools\rd_kr.exe'
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $exe) | Out-Null
if (-not (Test-Path -LiteralPath $exe) -or (Get-Item -LiteralPath $src).LastWriteTimeUtc -gt (Get-Item -LiteralPath $exe).LastWriteTimeUtc) {
    $csc = Join-Path ([Runtime.InteropServices.RuntimeEnvironment]::GetRuntimeDirectory()) 'csc.exe'
    & $csc /nologo /optimize+ "/out:$exe" /r:System.Drawing.dll /r:System.IO.Compression.dll /r:System.IO.Compression.FileSystem.dll /r:System.Web.Extensions.dll $src
    if ($LASTEXITCODE -ne 0) { throw 'rd_kr.cs did not compile' }
}
& $exe build $root (Join-Path $backup 'radicaldreamers.dat') (Join-Path $backup 'RADICALDREAMERS.exe') (Join-Path $root 'build\rd') (Join-Path $root 'build\report')
if ($LASTEXITCODE -ne 0) { throw "rd_kr failed (exit $LASTEXITCODE)" }
