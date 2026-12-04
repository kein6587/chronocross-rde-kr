# Installer package for players -> dist\ChronoCrossKorean\ (tools\make_package.py runs this).
#   설치.bat / 제거.bat, installer.ps1 (with a BOM), 읽어보기.txt, 라이선스.txt (the notices and license texts of what the
#   package carries), payload\:
#     <archive>.krp   lang.dat, font.dat, radicaldreamers.dat, hd.dat, ui.dat: patches (tools\kr_patch.cs) that the installer
#                     applies on the player's PC to the player's own game files. The package carries none of the game's
#                     files: a patch holds the bytes that are new (the Korean text, the Hangul glyphs, the Korean
#                     pixels) and, for the rest, where to copy it from in the original.
#     kr_patch.cs     tools\kr_patch.cs (the installer compiles it with the .NET Framework's csc.exe)
#     mod.ini, opencross_patch.json, rd_exe_patch.json, cc_exe_patch.json (tools\cc_exe_patch.py), manifest.json
#     movie\          no movie is shipped either: what the installer makes them from on the player's PC
#                     (tools\movie_kr.cs, tools\movie_kr.json, build\movie\<name>.layers from tools\movie_kr.ps1)
#   Files over 49 MB are split into .001, .002, ... (GitHub takes files up to 100 MB; the installer joins them).
#   powershell -ExecutionPolicy Bypass -File tools\make_package.ps1 -Version 0.1.6 [-Reuse <earlier package folder>]
#       [-GameDir <game folder>]
# What the installer makes, and from what (backup\: the game's originals, tools\setup.py and tools\rd_kr.ps1 keep them):
#   lang.dat             build\lang.dat                    from backup\lang.dat
#   font.dat             build\font.dat                    from backup\font.dat
#   radicaldreamers.dat  build\rd\radicaldreamers.dat      from backup\radicaldreamers.dat
#   hd.dat (OpenCross)   build\hd\** over the earlier      from the game's data\hd.dat (members of that name)
#                        package's hd.dat
#   ui.dat (OpenCross)   build\ui\** over the earlier      from the game's data\ui.dat (members of that name)
#                        package's ui.dat (build\ui: the
#                        start-up notices, tools\img_notice.ps1)
# Every patch is checked before it goes in: applied here to the original it must give back the members of the archive
# it was made from (PNG images: the same pixels, header, chunks and row filters; only their deflate stream may differ).
# The manifest keeps the SHA-256 of what it made here (made_sha256): the installer takes a file of that hash, or of the
# hash it noted in state.json when it made it, as made by this version.
# -Reuse: what build\ lacks comes from an earlier package: its archives (from a package that carries patches: made here
#   from the originals with its patches), opencross_patch.json, movie\*.layers. For a PC without Python or without the
#   fonts' tools, when those files are the same as in that package.
param([Parameter(Mandatory = $true)][string]$Version, [string]$Reuse = '', [string]$GameDir = '')
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression, System.IO.Compression.FileSystem
$root = Split-Path -Parent $PSScriptRoot
$out = Join-Path $root 'dist\ChronoCrossKorean'
$tmp = Join-Path $root 'build\package_tmp'
$Part = 49MB
$Utf8 = New-Object Text.UTF8Encoding($false)
$Utf8Bom = New-Object Text.UTF8Encoding($true)
$Movies = 'a01op', 'b28end', 'final'
$GameName = 'CHRONO CROSS  THE RADICAL DREAMERS EDITION'

function Sha([string]$p) { (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToUpper() }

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
    throw 'game folder not found (its data\hd.dat is the original of the mod''s hd.dat): pass -GameDir "<game folder>"'
}

if (Test-Path -LiteralPath $tmp) { Remove-Item -LiteralPath $tmp -Recurse -Force }
New-Item -ItemType Directory -Force -Path $tmp | Out-Null

# tools\kr_patch.cs -> build\tools\kr_patch.exe
$runtime = [Runtime.InteropServices.RuntimeEnvironment]::GetRuntimeDirectory()
$csc = Join-Path $runtime 'csc.exe'
if (-not (Test-Path -LiteralPath $csc)) { throw "no csc.exe in $runtime" }
New-Item -ItemType Directory -Force -Path (Join-Path $root 'build\tools') | Out-Null
$tool = Join-Path $root 'build\tools\kr_patch.exe'
$o = & $csc /nologo /optimize+ /platform:anycpu "/out:$tool" /r:System.IO.Compression.dll /r:System.Web.Extensions.dll (Join-Path $PSScriptRoot 'kr_patch.cs')
if ($LASTEXITCODE -ne 0) { $o | ForEach-Object { Write-Host $_ }; throw 'tools\kr_patch.cs did not compile' }

function Invoke-Tool {
    $lines = & $tool @args
    $code = $LASTEXITCODE
    foreach ($l in @($lines)) { if ($l -notmatch '^@ ') { Write-Host "    $l" } }
    if ($code -ne 0) { throw "kr_patch $($args[0]) ended with $code" }
}

# the originals the installer makes the archives from
$originals = [ordered]@{}
foreach ($name in 'lang.dat', 'font.dat', 'radicaldreamers.dat') {
    $p = Join-Path $root "backup\$name"
    if (-not (Test-Path -LiteralPath $p)) { throw "missing backup\$name, the game's original (python -I tools\setup.py; RADICAL DREAMERS: tools\rd_kr.ps1)" }
    $originals[$name] = $p
}
$rdConf = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'rd_kr.json') -Raw -Encoding UTF8 | ConvertFrom-Json
if ((Sha $originals['radicaldreamers.dat']) -ne $rdConf.dat_sha256) { throw 'backup\radicaldreamers.dat is not the original tools\rd_kr.json knows' }
$game = Find-GameDir
# the OpenCross mod's archives that hold only some members of the game's archive of that name: build\<folder>\**
$ModDats = [ordered]@{ 'hd.dat' = 'hd'; 'ui.dat' = 'ui' }
foreach ($name in $ModDats.Keys) {
    $originals[$name] = Join-Path $game "data\$name"
    if (-not (Test-Path -LiteralPath $originals[$name])) { throw "the game folder has no data\$name : $game" }
}
Write-Host "game folder (for data\hd.dat, data\ui.dat): $game"

$reusePay = $null; $reuseMan = $null
if ($Reuse) {
    $reusePay = Join-Path $Reuse 'payload'
    $reuseMan = Get-Content -LiteralPath (Join-Path $reusePay 'manifest.json') -Raw -Encoding UTF8 | ConvertFrom-Json
    Write-Host "reusing files of package $($reuseMan.version): $Reuse"
}

# a payload file of the earlier package, joined and checked against its manifest ($null: not in its manifest)
function Join-Reused([string]$name) {
    $f = $reuseMan.files.$name
    if (-not $f) { return $null }
    $dest = Join-Path $tmp ('reused_' + ($name -replace '[\\/]', '_'))
    $o = [IO.File]::Create($dest)
    try { foreach ($p in $f.parts) { $i = [IO.File]::OpenRead((Join-Path $reusePay $p)); try { $i.CopyTo($o) } finally { $i.Dispose() } } }
    finally { $o.Dispose() }
    if ((Sha $dest) -ne $f.sha256) { throw "reused $name does not match the manifest of $Reuse" }
    return $dest
}

# a file of the earlier package: an archive it makes from the game's files (made here with its patch), a payload file,
# or a file next to its manifest (opencross_patch.json)
function Get-Reused([string]$name) {
    if (-not $reuseMan) { return $null }
    if ($reuseMan.patches -and $reuseMan.patches.$name) {
        $krp = Join-Reused $reuseMan.patches.$name.patch
        if (-not $krp) { throw "package $($reuseMan.version) lists no payload file $($reuseMan.patches.$name.patch)" }
        $dest = Join-Path $tmp "reused_$name"
        Invoke-Tool apply $krp $originals[$name] $dest
        Write-Host "  $name : made with the patch of package $($reuseMan.version)"
        return $dest
    }
    $joined = Join-Reused $name
    if ($joined) { Write-Host "  $name : from package $($reuseMan.version)"; return $joined }
    $plain = Join-Path $reusePay $name
    if (-not (Test-Path -LiteralPath $plain)) { return $null }
    Write-Host "  $name : from package $($reuseMan.version)"
    return $plain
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

# a mod archive (hd.dat, ui.dat): build\<folder>\** (over the earlier package's archive of that name with -Reuse).
# Every member keeps its time (the file's, or the one it has in that archive) instead of taking the time of packaging;
# with nothing in build\<folder> it is that archive as it is. Every member must be a member of the game's archive of
# that name: the installer makes each from the game's member of its name.
function New-ModDat([string]$name, [string]$dest) {
    $folder = $ModDats[$name]
    $hd = Join-Path $root "build\$folder"
    $ownFiles = @(if (Test-Path -LiteralPath $hd) { Get-ChildItem -LiteralPath $hd -Recurse -File })
    $reused = if ($reuseMan) { Get-Reused $name } else { $null }
    if ($ownFiles.Count -eq 0) {
        $how = if ($name -eq 'ui.dat') { 'powershell -File tools\img_notice.ps1, or pass -Reuse <earlier package with a ui.dat>' } else { 'pass -Reuse <earlier package folder>' }
        if (-not $reused) { throw "no files for $name : build\$folder is empty ($how)" }
        Copy-Item -LiteralPath $reused -Destination $dest
        Write-Host "  $name : as it is in package $($reuseMan.version) (nothing in build\$folder)"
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
    Write-Host ("  {0} : {1} members, {2} from build\{3}" -f $name, $members.Count, $own, $folder)
}

$manifest = [ordered]@{ version = $Version; files = [ordered]@{}; patches = [ordered]@{}; game_originals = [ordered]@{} }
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
    Write-Host ("  {0,-24} {1,6:F1} MB  {2}" -f $name, ($size / 1e6), ($parts -join ', '))
}

# <name>.krp into payload\: made from the original and $new, applied to the original again and compared with $new
function Add-Patch([string]$name, [string]$mode, [string]$new) {
    Write-Host "  $name : patch ($mode) from $($originals[$name])"
    $krp = Join-Path $tmp "$name.krp"
    Invoke-Tool make $krp $name $mode $originals[$name] $new
    $made = Join-Path $tmp "made_$name"
    Invoke-Tool apply $krp $originals[$name] $made
    Invoke-Tool compare $made $new
    Add-Payload "$name.krp" $krp
    $manifest.patches[$name] = [ordered]@{ patch = "$name.krp"; made_sha256 = (Sha $made) }
    Remove-Item -LiteralPath $made, $krp -Force
}

if (Test-Path -LiteralPath $out) { Remove-Item -LiteralPath $out -Recurse -Force }
New-Item -ItemType Directory -Force -Path (Join-Path $out 'payload') | Out-Null

# the game's original lang.dat / font.dat / radicaldreamers.dat, which the installer accepts
foreach ($name in 'lang.dat', 'font.dat') { $manifest.game_originals[$name] = @(Sha $originals[$name]) }
$manifest.game_originals['radicaldreamers.dat'] = @($rdConf.dat_sha256)
Add-Patch 'lang.dat' 'replace' (Get-Source 'build\lang.dat' 'lang.dat')
Add-Patch 'font.dat' 'replace' (Get-Source 'build\font.dat' 'font.dat')
# RADICAL DREAMERS (tools\rd_kr.ps1): into the game's data folder only, never the OpenCross mod
Add-Patch 'radicaldreamers.dat' 'replace' (Get-Source 'build\rd\radicaldreamers.dat' 'radicaldreamers.dat')
Copy-Item -LiteralPath (Get-Source 'build\rd\rd_exe_patch.json' 'rd_exe_patch.json') -Destination (Join-Path $out 'payload\rd_exe_patch.json')
# the official CHRONOCROSS.exe's name entry (tools\cc_exe_patch.py): byte edits the installer checks and applies
Copy-Item -LiteralPath (Get-Source 'build\cc\cc_exe_patch.json' 'cc_exe_patch.json') -Destination (Join-Path $out 'payload\cc_exe_patch.json')
# the OpenCross mod's hd.dat (guides, status and menu words, room writing) and ui.dat (the start-up notices)
foreach ($name in $ModDats.Keys) {
    $new = Join-Path $tmp "new_$name"
    New-ModDat $name $new
    Add-Patch $name 'only' $new
}
Add-Payload 'kr_patch.cs' (Join-Path $PSScriptRoot 'kr_patch.cs')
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
foreach ($name in @('읽어보기.txt', '라이선스.txt')) {
    Write-Text (Join-Path $out $name) ([IO.File]::ReadAllText((Join-Path $src $name), $Utf8).Replace('{VERSION}', $Version)) $true
}
foreach ($pair in @(@('설치.bat', 'install'), @('제거.bat', 'uninstall'))) {
    [IO.File]::WriteAllText((Join-Path $out $pair[0]), "@echo off`r`npowershell -NoProfile -ExecutionPolicy Bypass -File `"%~dp0installer.ps1`" $($pair[1]) %*`r`necho.`r`npause`r`n", [Text.Encoding]::ASCII)
}
Remove-Item -LiteralPath $tmp -Recurse -Force
$total = (Get-ChildItem -LiteralPath $out -Recurse -File | Measure-Object Length -Sum).Sum
Write-Host ("-> {0}  (version {1}, {2:F1} MB)" -f $out, $Version, ($total / 1e6))
