# Installer package for players -> dist\ChronoCrossKorean\ : what tools\make_package.py makes, without Python.
#   설치.bat / 제거.bat, installer.ps1 (with a BOM), 읽어보기.txt, payload\ (lang.dat, font.dat, radicaldreamers.dat,
#   hd.dat, mod.ini, opencross_patch.json, rd_exe_patch.json, manifest.json, movie\). Files over 49 MB are split into
#   .001, .002, ... (GitHub takes files up to 100 MB; the installer joins them).
#   No movie is shipped: payload\movie\ holds what the installer makes them from on the player's PC (tools\movie_kr.cs,
#   tools\movie_kr.json, build\movie\<name>.layers from tools\movie_kr.ps1).
#   RADICAL DREAMERS (build\rd\, tools\rd_kr.ps1) is always taken from build\: no earlier package has it.
#   powershell -ExecutionPolicy Bypass -File tools\make_package.ps1 -Version 0.1.2 [-Reuse <earlier package folder>]
# -Reuse: what build\ lacks comes from an earlier package (its payload, checked against its manifest): lang.dat,
#   font.dat, opencross_patch.json, movie\*.layers and the game originals' hashes; build\hd\** is laid over that package's
#   hd.dat (with no build\hd, that hd.dat as it is). For a PC without Python or without the fonts' tools, when those
#   files are the same as in that package.
param([Parameter(Mandatory = $true)][string]$Version, [string]$Reuse = '')
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression, System.IO.Compression.FileSystem
$root = Split-Path -Parent $PSScriptRoot
$out = Join-Path $root 'dist\ChronoCrossKorean'
$tmp = Join-Path $root 'build\package_tmp'
$Part = 49MB
$Utf8 = New-Object Text.UTF8Encoding($false)
$Utf8Bom = New-Object Text.UTF8Encoding($true)
$Movies = 'a01op', 'b28end', 'final'

function Sha([string]$p) { (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToUpper() }

$reusePay = $null; $reuseMan = $null
if ($Reuse) {
    $reusePay = Join-Path $Reuse 'payload'
    $reuseMan = Get-Content -LiteralPath (Join-Path $reusePay 'manifest.json') -Raw -Encoding UTF8 | ConvertFrom-Json
    Write-Host "reusing files of package $($reuseMan.version): $Reuse"
}
if (Test-Path -LiteralPath $tmp) { Remove-Item -LiteralPath $tmp -Recurse -Force }
New-Item -ItemType Directory -Force -Path $tmp | Out-Null

# a payload file of the earlier package, joined and checked
function Get-Reused([string]$name) {
    if (-not $reuseMan) { return $null }
    if (-not $reuseMan.files.$name) {
        # opencross_patch.json is copied next to the manifest, not listed in it
        $plain = Join-Path $reusePay $name
        if (-not (Test-Path -LiteralPath $plain)) { return $null }
        Write-Host "  $name : from package $($reuseMan.version)"
        return $plain
    }
    $f = $reuseMan.files.$name
    $dest = Join-Path $tmp $name
    $o = [IO.File]::Create($dest)
    try { foreach ($p in $f.parts) { $i = [IO.File]::OpenRead((Join-Path $reusePay $p)); try { $i.CopyTo($o) } finally { $i.Dispose() } } }
    finally { $o.Dispose() }
    if ((Sha $dest) -ne $f.sha256) { throw "reused $name does not match the manifest of $Reuse" }
    Write-Host "  $name : from package $($reuseMan.version)"
    return $dest
}

function Get-Source([string]$built, [string]$name) {
    $p = Join-Path $root $built
    if (Test-Path -LiteralPath $p) { return $p }
    $r = Get-Reused $name
    if ($r) { return $r }
    throw "missing build file: $built (build it, or pass -Reuse <earlier package folder>)"
}

function Write-Text([string]$path, [string]$text, [bool]$bom) {
    $text = $text.Replace("`r`n", "`n").Replace("`n", "`r`n")
    [IO.File]::WriteAllText($path, $text, $(if ($bom) { $Utf8Bom } else { $Utf8 }))
}

# hd.dat: build\hd\** (over the earlier package's hd.dat with -Reuse), members stored. The same files make the same
# hd.dat, so that an update does not copy it for nothing: with nothing in build\hd it is the earlier package's hd.dat as
# it is, and otherwise every member keeps its time (the file's, or the one it has in that hd.dat) instead of taking
# the time of packaging.
function New-HdDat([string]$dest) {
    $hd = Join-Path $root 'build\hd'
    $ownFiles = @(if (Test-Path -LiteralPath $hd) { Get-ChildItem -LiteralPath $hd -Recurse -File })
    $reused = if ($reuseMan) { Get-Reused 'hd.dat' } else { $null }
    if ($ownFiles.Count -eq 0) {
        if (-not $reused) { throw 'no hd files: build\hd is empty (pass -Reuse <earlier package folder>)' }
        Copy-Item -LiteralPath $reused -Destination $dest
        Write-Host "  hd.dat : as it is in package $($reuseMan.version) (nothing in build\hd)"
        return
    }
    $members = New-Object 'System.Collections.Generic.SortedDictionary[string,object]' ([StringComparer]::Ordinal)
    $base = $null
    if ($reused) {
        $base = [IO.Compression.ZipFile]::OpenRead($reused)
        foreach ($e in $base.Entries) { if ($e.Length -gt 0 -or -not $e.FullName.EndsWith('/')) { $members[$e.FullName] = $e } }
    }
    $own = $ownFiles.Count
    foreach ($f in $ownFiles) { $members[$f.FullName.Substring($hd.Length + 1).Replace('\', '/')] = $f.FullName }
    $z = [IO.Compression.ZipFile]::Open($dest, 'Create')
    try {
        foreach ($kv in $members.GetEnumerator()) {
            $e = $z.CreateEntry($kv.Key, [IO.Compression.CompressionLevel]::NoCompression)
            $e.LastWriteTime = if ($kv.Value -is [string]) { [DateTimeOffset](Get-Item -LiteralPath $kv.Value).LastWriteTime } else { $kv.Value.LastWriteTime }
            $o = $e.Open()
            try {
                if ($kv.Value -is [string]) { $i = [IO.File]::OpenRead($kv.Value) } else { $i = $kv.Value.Open() }
                try { $i.CopyTo($o) } finally { $i.Dispose() }
            } finally { $o.Dispose() }
        }
    } finally { $z.Dispose(); if ($base) { $base.Dispose() } }
    Write-Host ("  hd.dat : {0} members, {1} from build\hd" -f $members.Count, $own)
}

$manifest = [ordered]@{ version = $Version; files = [ordered]@{}; game_originals = [ordered]@{} }
# copy src into payload\ as name (or name.001, .002, ... when large)
function Add-Payload([string]$name, [string]$src) {
    $size = (Get-Item -LiteralPath $src).Length
    $parts = @(if ($size -le $Part) { $name } else { for ($k = 1; $k -le [Math]::Ceiling($size / $Part); $k++) { '{0}.{1:D3}' -f $name, $k } })
    $buf = New-Object byte[] (1MB)
    $i = [IO.File]::OpenRead($src)
    try {
        foreach ($p in $parts) {
            $o = [IO.File]::Create((Join-Path $out "payload\$p"))
            try {
                $left = if ($parts.Count -gt 1) { $Part } else { $size }
                while ($left -gt 0) { $n = $i.Read($buf, 0, [int][Math]::Min($buf.Length, $left)); if ($n -le 0) { break }; $o.Write($buf, 0, $n); $left -= $n }
            } finally { $o.Dispose() }
        }
    } finally { $i.Dispose() }
    $manifest.files[$name] = [ordered]@{ sha256 = (Sha $src); size = $size; parts = $parts }
    Write-Host ("  {0,-14} {1,6:F1} MB  {2}" -f $name, ($size / 1e6), ($parts -join ', '))
}

if (Test-Path -LiteralPath $out) { Remove-Item -LiteralPath $out -Recurse -Force }
New-Item -ItemType Directory -Force -Path (Join-Path $out 'payload') | Out-Null

# the game's original lang.dat / font.dat, which the installer accepts
foreach ($name in 'lang.dat', 'font.dat') {
    $b = Join-Path $root "backup\$name"
    if (Test-Path -LiteralPath $b) { $manifest.game_originals[$name] = @(Sha $b) }
    elseif ($reuseMan) { $manifest.game_originals[$name] = @($reuseMan.game_originals.$name) }
    else { throw "missing backup\$name (python -I tools\setup.py, or pass -Reuse <earlier package folder>)" }
}
Add-Payload 'lang.dat' (Get-Source 'build\lang.dat' 'lang.dat')
Add-Payload 'font.dat' (Get-Source 'build\font.dat' 'font.dat')
# RADICAL DREAMERS (tools\rd_kr.ps1): into the game's data folder only, never the OpenCross mod (data_only); the
# original's hash from tools\rd_kr.json
$manifest.game_originals['radicaldreamers.dat'] = @((Get-Content -LiteralPath (Join-Path $PSScriptRoot 'rd_kr.json') -Raw -Encoding UTF8 | ConvertFrom-Json).dat_sha256)
$manifest['data_only'] = @('radicaldreamers.dat')
Add-Payload 'radicaldreamers.dat' (Get-Source 'build\rd\radicaldreamers.dat' 'radicaldreamers.dat')
Copy-Item -LiteralPath (Get-Source 'build\rd\rd_exe_patch.json' 'rd_exe_patch.json') -Destination (Join-Path $out 'payload\rd_exe_patch.json')
New-HdDat (Join-Path $tmp 'hd_new.dat')
Add-Payload 'hd.dat' (Join-Path $tmp 'hd_new.dat')
# the movies: made by the installer on the player's PC (installer.ps1, Install-Movies) from payload\movie\. manifest:
#   names   <name>.layers -> mods\ChronoCrossKorean\<name>_jp.mp4
#   files   every file of payload\movie and its SHA-256
#   key     changes when any of them does: the installer makes a movie again when the one in the mod folder was made
#           from other files
#   accept  the movies earlier packages shipped (tools\movie_kr.json, "shipped"): left as they are
New-Item -ItemType Directory -Force -Path (Join-Path $out 'payload\movie') | Out-Null
$movieConf = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'movie_kr.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$movieFiles = [ordered]@{}
$movieSrc = @(@('movie_kr.cs', (Join-Path $PSScriptRoot 'movie_kr.cs')), @('movie_kr.json', (Join-Path $PSScriptRoot 'movie_kr.json')))
foreach ($m in $Movies) { $movieSrc += , @("$m.layers", (Get-Source "build\movie\$m.layers" "movie\$m.layers")) }
foreach ($pair in $movieSrc) {
    Copy-Item -LiteralPath $pair[1] -Destination (Join-Path $out "payload\movie\$($pair[0])")
    $movieFiles[$pair[0]] = Sha $pair[1]
    Write-Host ("  movie\{0,-15} {1,6:F0} KB" -f $pair[0], ((Get-Item -LiteralPath $pair[1]).Length / 1KB))
}
$sha = [Security.Cryptography.SHA256]::Create()
$movieKey = ([BitConverter]::ToString($sha.ComputeHash($Utf8.GetBytes((($movieFiles.GetEnumerator() | ForEach-Object { "$($_.Key)=$($_.Value)" }) -join "`n")))) -replace '-', '').Substring(0, 16)
$accept = [ordered]@{}
foreach ($m in $Movies) {
    $conf = $movieConf.movies | Where-Object { $_.name -eq $m }
    if (-not $conf) { throw "tools\movie_kr.json has no movie $m" }
    $accept["${m}_jp.mp4"] = @($conf.shipped | Where-Object { $_ })
}
$manifest['movies'] = [ordered]@{ names = @($Movies); files = $movieFiles; key = $movieKey; accept = $accept }
$ini = Join-Path $tmp 'mod.ini'
Write-Text $ini "; OpenCross mod: Korean translation of Chrono Cross (Japanese slot: [Game] Language=jp)`n[Mod]`nName=Chrono Cross Korean`nVersion=$Version`nAuthor=hospi0 (Korean text, chronocross-kr-patch); PC port`n" $false
Add-Payload 'mod.ini' $ini
Copy-Item -LiteralPath (Get-Source 'build\opencross\opencross_patch.json' 'opencross_patch.json') -Destination (Join-Path $out 'payload\opencross_patch.json')
[IO.File]::WriteAllText((Join-Path $out 'payload\manifest.json'), (ConvertTo-Json -InputObject $manifest -Depth 6), $Utf8)

$src = Join-Path $root 'installer'
Write-Text (Join-Path $out 'installer.ps1') ([IO.File]::ReadAllText((Join-Path $src 'installer.ps1'), $Utf8)) $true
Write-Text (Join-Path $out '읽어보기.txt') ([IO.File]::ReadAllText((Join-Path $src '읽어보기.txt'), $Utf8).Replace('{VERSION}', $Version)) $true
foreach ($pair in @(@('설치.bat', 'install'), @('제거.bat', 'uninstall'))) {
    [IO.File]::WriteAllText((Join-Path $out $pair[0]), "@echo off`r`npowershell -NoProfile -ExecutionPolicy Bypass -File `"%~dp0installer.ps1`" $($pair[1]) %*`r`necho.`r`npause`r`n", [Text.Encoding]::ASCII)
}
Remove-Item -LiteralPath $tmp -Recurse -Force
$total = (Get-ChildItem -LiteralPath $out -Recurse -File | Measure-Object Length -Sum).Sum
Write-Host ("-> {0}  (version {1}, {2:F1} MB)" -f $out, $Version, ($total / 1e6))
