# Quiet OpenCross check: runs tests\routes\<name>.txt in the installed game with OC_QUIET=1 (the window stays behind every
# other window, takes no focus and plays no sound). The ini is written to build\octest\<name>.ini, screenshots land in
# build\octest\shots, the log in build\octest\<name>.log. Saves go to build\octest\saves, never to the real save folder.
# A route's "# ini Section.Key=Value" comment lines add to the ini (OpenCross docs: docs/formats/routes.md).
#   powershell -ExecutionPolicy Bypass -File tests\run_route.ps1 <name> [-GameDir <game folder>]
param([Parameter(Mandatory = $true, Position = 0)][string]$Name,
      [string]$GameDir = 'C:\Program Files (x86)\Steam\steamapps\common\CHRONO CROSS  THE RADICAL DREAMERS EDITION',
      [string]$TestExe = '')   # another opencross.exe (a patched test copy) run on the game folder's data

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$route = Join-Path $PSScriptRoot "routes\$Name.txt"
if (-not (Test-Path -LiteralPath $route)) { throw "no route: $route" }
$exe = Join-Path $GameDir 'opencross.exe'
if ($TestExe) { $exe = (Resolve-Path -LiteralPath $TestExe).Path }
if (-not (Test-Path -LiteralPath $exe)) { throw "opencross.exe not found: $exe" }
$out = Join-Path $root 'build\octest'
# OpenCross opens no path with non-ASCII letters from its ini (Script, SaveDir, the log next to the ini): with the
# repository in such a folder (a Korean Windows' OneDrive documents folder) the run is staged in an ASCII folder and
# its results copied back
$run = $out
if ($out -match '[^\x00-\x7F]') {
    $run = Join-Path ([IO.Path]::GetTempPath()) 'chronocross-kr-octest'
    if ($run -match '[^\x00-\x7F]') { $run = Join-Path $env:PUBLIC 'chronocross-kr-octest' }
    New-Item -ItemType Directory -Force -Path $run | Out-Null
    Copy-Item -LiteralPath $route -Destination (Join-Path $run "$Name.txt") -Force
    $route = Join-Path $run "$Name.txt"
    "staged in $run (non-ASCII repository path)"
}
New-Item -ItemType Directory -Force -Path (Join-Path $out 'saves'), (Join-Path $run 'saves') | Out-Null
Remove-Item -LiteralPath (Join-Path $run "$Name.log") -ErrorAction SilentlyContinue

$ini = [ordered]@{
    Debug = [ordered]@{ Seed = '1'; Script = $route; ScriptSpeed = '2'; ScriptMods = '1' }
    Video = [ordered]@{ VSync = '0'; WindowMode = 'windowed'; Width = '1280'; Height = '960' }
    Game  = [ordered]@{ Language = 'jp' }
    Paths = [ordered]@{ SaveDir = (Join-Path $run 'saves'); GameDir = $GameDir }
    Mods  = [ordered]@{ ChronoCrossKorean = '1,all' }
}
foreach ($l in Get-Content -LiteralPath $route) {
    if ($l -match '^#\s*ini\s+(\w+)\.(\w+)=(.*)$') {
        if (-not $ini.Contains($Matches[1])) { $ini[$Matches[1]] = [ordered]@{} }
        $ini[$Matches[1]][$Matches[2]] = $Matches[3].Trim()
    }
}
$text = foreach ($s in $ini.Keys) { "[$s]"; foreach ($k in $ini[$s].Keys) { "$k=$($ini[$s][$k])" } }
$iniPath = Join-Path $run "$Name.ini"
[IO.File]::WriteAllLines($iniPath, [string[]]$text, (New-Object Text.UTF8Encoding($false)))

$env:OC_QUIET = '1'
try { $p = Start-Process -FilePath $exe -ArgumentList '--config', "`"$iniPath`"" -WorkingDirectory $run -PassThru -Wait }
finally { Remove-Item Env:OC_QUIET -ErrorAction SilentlyContinue }
if ($run -ne $out) {
    New-Item -ItemType Directory -Force -Path (Join-Path $out 'shots') | Out-Null
    Copy-Item -LiteralPath (Join-Path $run "$Name.log"), $iniPath -Destination $out -Force -ErrorAction SilentlyContinue
    if (Test-Path -LiteralPath (Join-Path $run 'shots')) { Copy-Item -Path (Join-Path $run 'shots\*') -Destination (Join-Path $out 'shots') -Force }
}
"exit code $($p.ExitCode)"
Get-Content -LiteralPath (Join-Path $out "$Name.log") | Select-String -Pattern "route|mods: '|\[E\]" | ForEach-Object { $_.Line } | Select-Object -Last 25
