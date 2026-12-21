# tests\installer_check.ps1: the packaged installer, run on a made-up game folder and never on the game.
#   powershell -ExecutionPolicy Bypass -File tests\installer_check.ps1 [-Package dist\ChronoCrossKorean]
#       [-From <earlier package folder>] [-OpenCross <opencross.exe>] [-Movies [-GameDir <game folder>]] [-Keep]
#
# The made-up game folder (%TEMP%\ChronoCrossKorean_installer_check\game) gets the game's original lang.dat, font.dat,
# radicaldreamers.dat, RADICALDREAMERS.exe and CHRONOCROSS.exe from backup\, a second copy of the RD exe standing for
# opencross.exe, or -OpenCross's exe (so the installer goes through its OpenCross steps: the mod folder, opencross.ini,
# the exe, the movies), and a
# launcher config.ini of its own. For a package that makes the mod's hd.dat and ui.dat from the game's, its data\hd.dat and data\ui.dat hold the
# members of the game's archive that the patch reads (from the game: -GameDir, or found through Steam; without the game
# it has neither and the installer is expected to leave them out of the mod). The installer that runs is a copy with one
# line changed: where it asks Windows for the Documents folder it gets the made-up one, so the player's own launcher
# settings stay as they are.
#
# Checked (by the files and their hashes, not by what the installer prints):
#   install -NoMovie   every data file is the package's (a package that carries patches: made from the original, the
#                      same as when the package was built, and noted in state.json), the originals are kept, the mod
#                      folder is complete, config.ini and opencross.ini are set; a second install rewrites nothing
#   CHRONOCROSS.exe    (a package with cc_exe_patch.json) patched as the spec says, the original kept, noted in
#                      state.json (a package without one: as it was); one an earlier version patched (state.json) is
#                      patched again from the kept original; one the package does not know (a game update) is left as
#                      it is and nothing else is written
#   the game's hd.dat, ui.dat  one the patch does not know: that archive of the mod is left out (the other is not), the
#                      log says why; made again with the right one
#   the movie step     without the game's bink2w32.dll and movie.dat, with a movie.dat that is a ZIP of other files and
#                      with one that is no ZIP at all: skipped, no movie and no temporary file left behind
#   uninstall          every original is back, the mod and backup folders are gone, the settings are as before
#   unknown data file  a data\lang.dat that is neither the original nor the patch's, and no backup: the installer stops
#                      and writes nothing
#   -From <package>    that earlier package is installed first and this one over it (an update): its movies are kept
#   -OpenCross <exe>   an unpatched opencross.exe (the spec's version, or a newer OpenCross release) in place of the stand-in
#                      (the RD exe, where the patch finds next to nothing): it is patched to what the package's own
#                      Patch-OpenCross makes of it in memory, kept in the backup folder as opencross_<sha8>.exe, both noted
#                      in state.json; a second install rewrites nothing; replaced by another build (OpenCross updated itself)
#                      that one is patched and kept in turn; uninstall puts back the one it was
#   -Movies            (several minutes; needs the game for data\movie.dat and bink2w32.dll) the movies are made, kept
#                      by a second install, and made again, the same pictures and sound, when one is deleted
param([string]$Package = '', [string]$From = '', [string]$GameDir = '', [string]$OpenCross = '', [switch]$Movies, [switch]$Keep)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression, System.IO.Compression.FileSystem
$root = Split-Path -Parent $PSScriptRoot
if (-not $Package) { $Package = Join-Path $root 'dist\ChronoCrossKorean' }
$Package = (Resolve-Path -LiteralPath $Package).Path
if ($From) { $From = (Resolve-Path -LiteralPath $From).Path }
if ($OpenCross) { $OpenCross = (Resolve-Path -LiteralPath $OpenCross).Path }
$GameName = 'CHRONO CROSS  THE RADICAL DREAMERS EDITION'
$ModName = 'ChronoCrossKorean'
$work = Join-Path ([IO.Path]::GetTempPath()) 'ChronoCrossKorean_installer_check'
$game = Join-Path $work 'game'
$docs = Join-Path $work 'docs'
$config = Join-Path $docs "My Games\$GameName\Steam\1\config.ini"
$mod = Join-Path $game "mods\$ModName"
$bak = Join-Path $game "${ModName}_backup"
$movieWork = Join-Path ([IO.Path]::GetTempPath()) 'ChronoCrossKorean_movie'
$patchWork = Join-Path ([IO.Path]::GetTempPath()) 'ChronoCrossKorean_patch'
$Ascii = [Text.Encoding]::ASCII
$script:passed = 0; $script:failed = 0

function Sha([string]$p) { (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToUpper() }
function Section([string]$t) { Write-Host ''; Write-Host "== $t" -ForegroundColor Cyan }
function Check([string]$what, [bool]$ok) {
    if ($ok) { $script:passed++; Write-Host "  ok    $what" }
    else { $script:failed++; Write-Host "  FAIL  $what" -ForegroundColor Red }
}
function Read-Json([string]$p) { Get-Content -LiteralPath $p -Raw -Encoding UTF8 | ConvertFrom-Json }
function Stamp([string]$p) { if (Test-Path -LiteralPath $p) { (Get-Item -LiteralPath $p).LastWriteTimeUtc.Ticks } else { 0 } }
function Get-Mp4 { @(Get-ChildItem -LiteralPath $mod -Filter '*.mp4' -ErrorAction SilentlyContinue) }

# SHA-256 of an mp4 apart from the times it was written at. Media Foundation stamps the creation and modification time
# into mvhd, tkhd and mdhd, so the same movie made twice differs in those few bytes and in nothing else.
function Get-BE32([byte[]]$b, [long]$o) { ([long]$b[$o] -shl 24) -bor ([long]$b[$o + 1] -shl 16) -bor ([long]$b[$o + 2] -shl 8) -bor [long]$b[$o + 3] }
function Clear-Mp4Times([byte[]]$b, [long]$from, [long]$to) {
    $pos = $from
    while ($pos + 8 -le $to) {
        $size = Get-BE32 $b $pos
        $type = $Ascii.GetString($b, $pos + 4, 4)
        if ($size -lt 8 -or $pos + $size -gt $to) { throw "mp4: a $type box of $size bytes does not fit" }
        if ($type -eq 'trak' -or $type -eq 'mdia') { Clear-Mp4Times $b ($pos + 8) ($pos + $size) }
        elseif ($type -eq 'mvhd' -or $type -eq 'tkhd' -or $type -eq 'mdhd') {
            # version (1 byte), flags (3), then the two times: 4 bytes each, 8 each in version 1
            $n = if ($b[$pos + 8] -eq 1) { 16 } else { 8 }
            [Array]::Clear($b, $pos + 12, $n)
            $script:mp4Times++
        }
        $pos += $size
    }
}
function Get-MovieSha([string]$p) {
    $fs = [IO.File]::OpenRead($p)
    $sha = New-Object Security.Cryptography.SHA256CryptoServiceProvider
    try {
        $len = $fs.Length; $pos = [long]0; $moov = 0; $script:mp4Times = 0
        $head = New-Object byte[] 16; $buf = New-Object byte[] 1048576
        while ($pos -lt $len) {
            $fs.Position = $pos
            if ($fs.Read($head, 0, 16) -lt 8) { throw "not an mp4: $p" }
            $size = Get-BE32 $head 0
            $type = $Ascii.GetString($head, 4, 4)
            if ($size -eq 1) { $size = ((Get-BE32 $head 8) -shl 32) -bor (Get-BE32 $head 12) } elseif ($size -eq 0) { $size = $len - $pos }
            if ($size -lt 8 -or $pos + $size -gt $len) { throw "not an mp4: $p (a $type box of $size bytes at $pos)" }
            $fs.Position = $pos
            if ($type -eq 'moov') {
                $m = New-Object byte[] $size
                $got = 0; while ($got -lt $size) { $n = $fs.Read($m, $got, $size - $got); if ($n -le 0) { throw "cannot read $p" }; $got += $n }
                Clear-Mp4Times $m 8 $size
                [void]$sha.TransformBlock($m, 0, $m.Length, $null, 0)
                $moov++
            } else {
                $left = $size
                while ($left -gt 0) {
                    $n = $fs.Read($buf, 0, [int][Math]::Min([long]$buf.Length, $left))
                    if ($n -le 0) { throw "cannot read $p" }
                    [void]$sha.TransformBlock($buf, 0, $n, $null, 0)
                    $left -= $n
                }
            }
            $pos += $size
        }
        # one movie header, and a header with its times in the movie and in each track (picture, sound)
        if ($moov -ne 1 -or $script:mp4Times -lt 3) { throw "not the mp4 expected: $p ($moov moov, $($script:mp4Times) headers with times)" }
        [void]$sha.TransformFinalBlock($buf, 0, 0)
        return ([BitConverter]::ToString($sha.Hash) -replace '-', '')
    } finally { $fs.Dispose(); $sha.Dispose() }
}

# a copy of a package's installer that looks for the launcher's config.ini under $docs
function New-Installer([string]$pkg, [string]$name) {
    $dir = Join-Path $work $name
    New-Item -ItemType Directory -Force -Path $dir | Out-Null
    Copy-Item -LiteralPath (Join-Path $pkg 'payload') -Destination $dir -Recurse
    $text = [IO.File]::ReadAllText((Join-Path $pkg 'installer.ps1'), [Text.Encoding]::UTF8)
    $ask = "[Environment]::GetFolderPath('MyDocuments')"
    if (([regex]::Matches($text, [regex]::Escape($ask))).Count -ne 1) { throw "$pkg\installer.ps1: expected one place that asks for the Documents folder" }
    [IO.File]::WriteAllText((Join-Path $dir 'installer.ps1'), $text.Replace($ask, "'" + $docs + "'"), (New-Object Text.UTF8Encoding($true)))
    return $dir
}

function Invoke-Installer([string]$dir, [string]$mode, [string[]]$more = @()) {
    $a = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', (Join-Path $dir 'installer.ps1'), $mode, '-GameDir', $game) + $more
    $out = & powershell.exe @a
    $code = $LASTEXITCODE
    foreach ($l in @($out)) { Write-Host "    | $l" -ForegroundColor DarkGray }
    return $code
}

function Find-Game {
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
    foreach ($c in $cands) { if (Test-Path -LiteralPath (Join-Path $c 'data\hd.dat')) { return $c } }
    return ''
}

# the members of the game's data\<archive> that a package's <archive>.krp reads (hd.dat, ui.dat), in an archive of their
# own; -Spoil: the first of them with other content
function New-MiniDat([string]$dest, [string]$krp, [string]$real, [switch]$Spoil) {
    $b = [IO.File]::ReadAllBytes($krp)
    if ($Ascii.GetString($b, 0, 8) -ne 'KRPATCH1') { throw "$krp is not a patch" }
    $head = [Text.Encoding]::UTF8.GetString($b, 12, [BitConverter]::ToInt32($b, 8)) | ConvertFrom-Json
    if (Test-Path -LiteralPath $dest) { Remove-Item -LiteralPath $dest -Force }
    $src = [IO.Compression.ZipFile]::OpenRead($real)
    $z = [IO.Compression.ZipFile]::Open($dest, 'Create')
    try {
        $first = $true
        foreach ($m in $head.members) {
            $e = $src.GetEntry($m.from)
            if (-not $e) { throw "$real has no member $($m.from)" }
            $n = $z.CreateEntry($m.from, [IO.Compression.CompressionLevel]::Optimal)
            $n.LastWriteTime = $e.LastWriteTime
            $o = $n.Open()
            try {
                if ($Spoil -and $first) { $x = $Ascii.GetBytes('not the game''s file'); $o.Write($x, 0, $x.Length) }
                else { $i = $e.Open(); try { $i.CopyTo($o) } finally { $i.Dispose() } }
            } finally { $o.Dispose() }
            $first = $false
        }
    } finally { $z.Dispose(); $src.Dispose() }
}

# CHRONOCROSS.exe: the package's name entry patch (cc_exe_patch.json), or as it was for a package without one
function Test-CcExe($cc, [string]$label) {
    if (-not $orig['CHRONOCROSS.exe']) { return }
    $cur = Sha (Join-Path $game 'CHRONOCROSS.exe')
    if (-not $cc) { Check "$label CHRONOCROSS.exe is as it was (the package does not patch it)" ($cur -eq $orig['CHRONOCROSS.exe']); return }
    $keep = Join-Path $bak 'CHRONOCROSS.exe'
    Check "$label CHRONOCROSS.exe is the exe the package describes (Hangul name entry)" ($cur -eq $cc.patched_sha256)
    Check "$label the original CHRONOCROSS.exe is kept" ((Test-Path -LiteralPath $keep) -and (Sha $keep) -eq $orig['CHRONOCROSS.exe'])
    Check "$label state.json notes the patched CHRONOCROSS.exe" ((Read-Json (Join-Path $bak 'state.json')).cc_exe_patched -eq $cc.patched_sha256)
}

# the files a package's installer leaves in the game folder
function Test-Installed($man, $rd, [string]$label, $cc) {
    Test-CcExe $cc $label
    if ($man.patches) { Test-MadeInstall $man $rd $label; return }
    foreach ($n in 'lang.dat', 'font.dat', 'radicaldreamers.dat') {
        Check "$label data\$n is the package's" ((Sha (Join-Path $game "data\$n")) -eq $man.files.$n.sha256)
        Check "$label the original $n is kept" ((Test-Path -LiteralPath (Join-Path $bak "data\$n")) -and (Sha (Join-Path $bak "data\$n")) -eq $orig[$n])
    }
    Check "$label RADICALDREAMERS.exe is the exe the package describes" ((Sha (Join-Path $game 'RADICALDREAMERS.exe')) -eq $rd.patched_sha256)
    Check "$label the original RADICALDREAMERS.exe is kept" ((Test-Path -LiteralPath (Join-Path $bak 'RADICALDREAMERS.exe')) -and (Sha (Join-Path $bak 'RADICALDREAMERS.exe')) -eq $orig['RADICALDREAMERS.exe'])
    $bad = @()
    foreach ($n in $man.files.PSObject.Properties.Name) {
        $p = Join-Path $mod $n
        if (@($man.data_only) -contains $n) { if (Test-Path -LiteralPath $p) { $bad += "$n (must not be in the mod)" } }
        elseif (-not (Test-Path -LiteralPath $p) -or (Sha $p) -ne $man.files.$n.sha256) { $bad += $n }
    }
    Check "$label the mod folder has the package's files$(if ($bad) { ': not ' + ($bad -join ', ') })" ($bad.Count -eq 0)
    $c = [IO.File]::ReadAllText($config)
    Check "$label config.ini: Language=5, the other lines as they were" ($c -match '(?m)^Language=5\r?$' -and $c -match '(?m)^Voice=5\r?$' -and $c -match '(?m)^WindowMode=0\r?$')
    $i = [IO.File]::ReadAllText((Join-Path $game 'opencross.ini'))
    Check "$label opencross.ini: Language=jp and the mod switched on" ($i -match '(?m)^Language=jp\r?$' -and $i -match "(?m)^$ModName=1,all\r?$")
    Check "$label state.json says version $($man.version)" ((Read-Json (Join-Path $bak 'state.json')).version -eq $man.version)
}

# a package that carries patches: each file made from the original, the same as what the package made from it when it
# was built (made_sha256: this PC's .NET compresses as it did then), and noted in state.json
function Test-MadeInstall($man, $rd, [string]$label) {
    $st = Read-Json (Join-Path $bak 'state.json')
    foreach ($n in 'lang.dat', 'font.dat', 'radicaldreamers.dat') {
        $cur = Sha (Join-Path $game "data\$n")
        Check "$label data\$n is made from the original, as when the package was built" ($cur -eq $man.patches.$n.made_sha256)
        Check "$label state.json notes data\$n as made by this patch" ($st.made.$n -eq "$($man.files.($man.patches.$n.patch).sha256):$cur")
        Check "$label the original $n is kept" ((Test-Path -LiteralPath (Join-Path $bak "data\$n")) -and (Sha (Join-Path $bak "data\$n")) -eq $orig[$n])
    }
    Check "$label RADICALDREAMERS.exe is the exe the package describes" ((Sha (Join-Path $game 'RADICALDREAMERS.exe')) -eq $rd.patched_sha256)
    Check "$label the original RADICALDREAMERS.exe is kept" ((Test-Path -LiteralPath (Join-Path $bak 'RADICALDREAMERS.exe')) -and (Sha (Join-Path $bak 'RADICALDREAMERS.exe')) -eq $orig['RADICALDREAMERS.exe'])
    $bad = @()
    foreach ($n in 'lang.dat', 'font.dat') {
        $p = Join-Path $mod $n
        if (-not (Test-Path -LiteralPath $p) -or (Sha $p) -ne (Sha (Join-Path $game "data\$n"))) { $bad += "$n (the same as data\$n)" }
    }
    $p = Join-Path $mod 'mod.ini'
    if (-not (Test-Path -LiteralPath $p) -or (Sha $p) -ne $man.files.'mod.ini'.sha256) { $bad += 'mod.ini' }
    $want = @('lang.dat', 'font.dat', 'mod.ini')
    foreach ($n in $ModDats) {
        if (-not $man.patches.$n) { continue }
        $p = Join-Path $mod $n
        if ($modKnown -notcontains $n) { if (Test-Path -LiteralPath $p) { $bad += "$n (the game has none)" }; continue }
        $want += $n
        if (-not (Test-Path -LiteralPath $p) -or (Sha $p) -ne $man.patches.$n.made_sha256) { $bad += "$n (made from the game's)" }
        elseif ($st.made.$n -ne "$($man.files.($man.patches.$n.patch).sha256):$(Sha $p)") { $bad += "$n (in state.json)" }
    }
    $other = @(Get-ChildItem -LiteralPath $mod -File | Where-Object { $want -notcontains $_.Name -and $_.Extension -ne '.mp4' })
    if ($other) { $bad += 'nothing else: ' + (($other | ForEach-Object { $_.Name }) -join ', ') }
    Check "$label the mod folder has $($want -join ', ')$(if ($bad) { ': not ' + ($bad -join ', ') })" ($bad.Count -eq 0)
    $c = [IO.File]::ReadAllText($config)
    Check "$label config.ini: Language=5, the other lines as they were" ($c -match '(?m)^Language=5\r?$' -and $c -match '(?m)^Voice=5\r?$' -and $c -match '(?m)^WindowMode=0\r?$')
    $i = [IO.File]::ReadAllText((Join-Path $game 'opencross.ini'))
    Check "$label opencross.ini: Language=jp and the mod switched on" ($i -match '(?m)^Language=jp\r?$' -and $i -match "(?m)^$ModName=1,all\r?$")
    Check "$label state.json says version $($man.version)" ($st.version -eq $man.version)
    Check "$label no file being made (*.tmp) is left" (@(Get-ChildItem -LiteralPath $game -Recurse -File -Filter '*.tmp').Count -eq 0)
}

# opencross.exe (-OpenCross): what the package's own Patch-OpenCross makes of it, the exe it was kept, both in state.json
function Test-OcExe([string]$label) {
    if (-not $OpenCross) { return }
    $st = Read-Json (Join-Path $bak 'state.json')
    $keep = Join-Path $bak ("opencross_{0}.exe" -f $standIn.Substring(0, 8))
    Check "$label opencross.exe is what the package's patch makes of it" ((Sha (Join-Path $game 'opencross.exe')) -eq $ocWant)
    Check "$label the opencross.exe it was is kept ($(Split-Path -Leaf $keep))" ((Test-Path -LiteralPath $keep) -and (Sha $keep) -eq $standIn)
    Check "$label state.json notes both" ($st.exe_original -eq $standIn -and $st.exe_patched -eq $ocWant -and $st.exe_backup -and (Split-Path -Leaf $st.exe_backup) -eq (Split-Path -Leaf $keep))
}

function Test-NoLeftovers([string]$label) {
    Check "$label no unfinished movie (*.tmp.mp4) in the mod folder" (@(Get-ChildItem -LiteralPath $mod -Filter '*.tmp.mp4' -ErrorAction SilentlyContinue).Count -eq 0)
    Check "$label the temporary movie folder is gone" (-not (Test-Path -LiteralPath $movieWork))
    Check "$label the temporary patch folder is gone" (-not (Test-Path -LiteralPath $patchWork))
}

function New-Zip([string]$path, [string]$member) {
    if (Test-Path -LiteralPath $path) { Remove-Item -LiteralPath $path -Force }
    $z = [IO.Compression.ZipFile]::Open($path, 'Create')
    try {
        $e = $z.CreateEntry($member, [IO.Compression.CompressionLevel]::NoCompression)
        $o = $e.Open(); try { $b = $Ascii.GetBytes('not a movie'); $o.Write($b, 0, $b.Length) } finally { $o.Dispose() }
    } finally { $z.Dispose() }
}

# ---------------------------------------------------------------- the made-up game folder
$man = Read-Json (Join-Path $Package 'payload\manifest.json')
$rd = Read-Json (Join-Path $Package 'payload\rd_exe_patch.json')
$orig = @{}
foreach ($n in 'lang.dat', 'font.dat', 'radicaldreamers.dat', 'RADICALDREAMERS.exe') {
    $p = Join-Path $root "backup\$n"
    if (-not (Test-Path -LiteralPath $p)) { throw "backup\$n is missing: the game's original files are needed (tools\setup.py, tools\rd_kr.ps1)" }
    $orig[$n] = Sha $p
    $known = if ($n -eq 'RADICALDREAMERS.exe') { @($rd.original_sha256) } else { @($man.game_originals.$n) }
    if ($known -notcontains $orig[$n]) { throw "backup\$n is not the original the package was made for" }
}
# the official exe: needed for a package that patches it (cc_exe_patch.json); for an older package, when it is there
$cc = $null
if (Test-Path -LiteralPath (Join-Path $Package 'payload\cc_exe_patch.json')) { $cc = Read-Json (Join-Path $Package 'payload\cc_exe_patch.json') }
$ccOrig = Join-Path $root 'backup\CHRONOCROSS.exe'
$orig['CHRONOCROSS.exe'] = $null
if (Test-Path -LiteralPath $ccOrig) {
    $orig['CHRONOCROSS.exe'] = Sha $ccOrig
    if ($cc -and $cc.original_sha256 -ne $orig['CHRONOCROSS.exe']) { throw 'backup\CHRONOCROSS.exe is not the original the package was made for' }
} elseif ($cc) { throw 'backup\CHRONOCROSS.exe is missing: the game''s original exe is needed (tools\setup.py)' }
if (Get-Process -Name CHRONOCROSS, CHRONOCROSS_LAUNCHER, RADICALDREAMERS, opencross -ErrorAction SilentlyContinue) { throw 'close the game first: the installer does not run while it is open' }
if (Test-Path -LiteralPath $work) { Remove-Item -LiteralPath $work -Recurse -Force }
New-Item -ItemType Directory -Force -Path (Join-Path $game 'data') | Out-Null
foreach ($n in 'lang.dat', 'font.dat', 'radicaldreamers.dat') { Copy-Item -LiteralPath (Join-Path $root "backup\$n") -Destination (Join-Path $game "data\$n") }
Copy-Item -LiteralPath (Join-Path $root 'backup\RADICALDREAMERS.exe') -Destination (Join-Path $game 'RADICALDREAMERS.exe')
if ($OpenCross) { Copy-Item -LiteralPath $OpenCross -Destination (Join-Path $game 'opencross.exe') }
else { Copy-Item -LiteralPath (Join-Path $root 'backup\RADICALDREAMERS.exe') -Destination (Join-Path $game 'opencross.exe') }
if ($orig['CHRONOCROSS.exe']) { Copy-Item -LiteralPath $ccOrig -Destination (Join-Path $game 'CHRONOCROSS.exe') }
[IO.File]::WriteAllText((Join-Path $game 'opencross.ini'), "[Game]`r`nLanguage=en`r`n", $Ascii)
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $config) | Out-Null
$config0 = "Language=1`r`nVoice=5`r`nRDLangKR=0`r`nWindowMode=0`r`n"
[IO.File]::WriteAllText($config, $config0, $Ascii)
$standIn = Sha (Join-Path $game 'opencross.exe')
# -OpenCross: what the package's own Patch-OpenCross (taken from its installer.ps1) makes of that exe, in memory
$ocWant = $null
if ($OpenCross) {
    $ocSpec = Read-Json (Join-Path $Package 'payload\opencross_patch.json')
    $Latin = [Text.Encoding]::GetEncoding(28591); $Utf8 = New-Object Text.UTF8Encoding($false)
    $ocAst = [Management.Automation.Language.Parser]::ParseFile((Join-Path $Package 'installer.ps1'), [ref]$null, [ref]$null)
    # (Test-NotText and Find-OcString: packages from 0.1.9 on)
    foreach ($fn in 'Get-HexBytes', 'Get-Rdata', 'Test-At', 'Test-NotText', 'Find-OcString', 'Patch-OpenCross') {
        $f = $ocAst.Find({ param($n) $n -is [Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -eq $fn }, $true)
        if (-not $f) {
            if ($fn -in 'Test-NotText', 'Find-OcString') { continue }
            throw "$Package\installer.ps1 has no function $fn"
        }
        . ([scriptblock]::Create($f.Extent.Text))
    }
    $ocBytes = [IO.File]::ReadAllBytes($OpenCross)
    $ocRes = Patch-OpenCross $ocBytes $ocSpec
    $ocWant = [BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash($ocBytes)).Replace('-', '')
    if ($ocWant -eq $standIn) { throw "$OpenCross`: the package's patch changes nothing in it (already patched, or not an OpenCross it knows)" }
    Write-Host ("opencross.exe for the test: $OpenCross ({0}); the package's patch, in memory: {1} string places, {2} strings not found, {3} name record codes, jamo name entry {4}, {5} byte edits" -f $standIn.Substring(0, 16), $ocRes.hits, $ocRes.missing, $ocRes.glyphs, [bool]$ocRes.jamo, $ocRes.edits)
}
# data\hd.dat, data\ui.dat: what the package's patches of the mod's archives read of the game's (when the game is here)
$ModDats = @('hd.dat', 'ui.dat')
$modKnown = @()
$modKrp = @{}
$real = Find-Game
foreach ($n in $ModDats) {
    if (-not ($man.patches -and $man.patches.$n)) { continue }
    $modKrp[$n] = Join-Path $Package "payload\$($man.patches.$n.patch)"
    if ($real) {
        New-MiniDat (Join-Path $game "data\$n") $modKrp[$n] (Join-Path $real "data\$n")
        $modKnown += $n
        Write-Host "data\$n for the test: the members the patch reads, from $real\data\$n"
    } else { Write-Host "no game found (-GameDir): the made-up game has no data\$n, and the mod is expected to have none" -ForegroundColor Yellow }
}
Write-Host "package: $Package (version $($man.version))"
Write-Host "game folder for the test: $game"
$new = New-Installer $Package 'new'

# ---------------------------------------------------------------- an earlier package first
$keptMovies = @{}
if ($From) {
    $manOld = Read-Json (Join-Path $From 'payload\manifest.json')
    $rdOld = Read-Json (Join-Path $From 'payload\rd_exe_patch.json')
    $ccOld = $null
    if (Test-Path -LiteralPath (Join-Path $From 'payload\cc_exe_patch.json')) { $ccOld = Read-Json (Join-Path $From 'payload\cc_exe_patch.json') }
    Section "install the earlier package ($($manOld.version))"
    $old = New-Installer $From 'old'
    Check 'the installer ends with 0' ((Invoke-Installer $old 'install') -eq 0)
    Test-Installed $manOld $rdOld "[$($manOld.version)]" $ccOld
    foreach ($f in Get-Mp4) { $keptMovies[$f.Name] = Sha $f.FullName }
    Write-Host "  movies of the earlier package in the mod folder: $($keptMovies.Count)"
}

# ---------------------------------------------------------------- install, and install again
Section "install -NoMovie ($($man.version))$(if ($From) { ' over it' })"
Check 'the installer ends with 0' ((Invoke-Installer $new 'install' @('-NoMovie')) -eq 0)
Test-Installed $man $rd "[$($man.version)]" $cc
Test-OcExe "[$($man.version)]"
Check 'config.ini: no RDLangKR line (0.1.3 - 0.1.4 used it)' (-not ([IO.File]::ReadAllText($config) -match '(?m)^RDLangKR='))
if ($From) {
    $same = $true
    foreach ($k in $keptMovies.Keys) { $p = Join-Path $mod $k; if (-not (Test-Path -LiteralPath $p) -or (Sha $p) -ne $keptMovies[$k]) { $same = $false } }
    Check "the earlier package's movies are kept as they are ($($keptMovies.Count))" ($same -and (Get-Mp4).Count -eq $keptMovies.Count)
} else {
    Check 'no movie was made (-NoMovie)' ((Get-Mp4).Count -eq 0)
    Check 'no movie log' (-not (Test-Path -LiteralPath (Join-Path $bak 'movie_log.txt')))
}

Section 'install again'
$watch = @('data\lang.dat', 'data\font.dat', 'data\radicaldreamers.dat', 'RADICALDREAMERS.exe', 'CHRONOCROSS.exe', 'opencross.exe') | ForEach-Object { Join-Path $game $_ }
$watch += @(Get-ChildItem -LiteralPath $mod -File | ForEach-Object { $_.FullName })
$watch += @(Get-ChildItem -LiteralPath $bak -Recurse -File | Where-Object { $_.Name -ne 'state.json' } | ForEach-Object { $_.FullName })
$before = @{}; foreach ($p in $watch) { $before[$p] = Stamp $p }
Check 'the installer ends with 0' ((Invoke-Installer $new 'install' @('-NoMovie')) -eq 0)
$touched = @($watch | Where-Object { (Stamp $_) -ne $before[$_] } | ForEach-Object { $_.Substring($game.Length + 1) })
Check "no file is written a second time (the kept originals included)$(if ($touched) { ': ' + ($touched -join ', ') })" ($touched.Count -eq 0)
Test-Installed $man $rd '[again]' $cc
Test-OcExe '[again]'
Test-NoLeftovers '[again]'

# ---------------------------------------------------------------- opencross.exe replaced (OpenCross updated itself)
if ($OpenCross) {
    Section 'opencross.exe replaced by a build the installer has not seen (OpenCross updated itself): patched, and that one kept'
    # the -OpenCross exe with another PE time stamp stands for the new release
    $ocPath = Join-Path $game 'opencross.exe'
    $upd = [IO.File]::ReadAllBytes($OpenCross)
    $pe = [BitConverter]::ToInt32($upd, 0x3C)
    $upd[$pe + 8] = $upd[$pe + 8] -bxor 0xFF
    [IO.File]::WriteAllBytes($ocPath, $upd)
    $updSha = Sha $ocPath
    $updB = [byte[]]$upd.Clone(); [void](Patch-OpenCross $updB $ocSpec)
    $updWant = [BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash($updB)).Replace('-', '')
    Check 'the installer ends with 0' ((Invoke-Installer $new 'install' @('-NoMovie')) -eq 0)
    $updKeep = Join-Path $bak ("opencross_{0}.exe" -f $updSha.Substring(0, 8))
    $st = Read-Json (Join-Path $bak 'state.json')
    Check "opencross.exe is what the package's patch makes of the new build" ((Sha $ocPath) -eq $updWant)
    Check "the new build is kept ($(Split-Path -Leaf $updKeep))" ((Test-Path -LiteralPath $updKeep) -and (Sha $updKeep) -eq $updSha)
    Check 'state.json notes the new build' ($st.exe_original -eq $updSha -and $st.exe_patched -eq $updWant -and $st.exe_backup -and (Split-Path -Leaf $st.exe_backup) -eq (Split-Path -Leaf $updKeep))
    Test-Installed $man $rd '[updated]' $cc

    Section 'opencross.exe back to the build it was: patched again'
    Copy-Item -LiteralPath $OpenCross -Destination $ocPath -Force
    Check 'the installer ends with 0' ((Invoke-Installer $new 'install' @('-NoMovie')) -eq 0)
    Test-OcExe '[back]'
    Remove-Item -LiteralPath $updKeep -Force
}

# ---------------------------------------------------------------- CHRONOCROSS.exe: an earlier version's patch, a game update
if ($cc) {
    $ccPath = Join-Path $game 'CHRONOCROSS.exe'; $ccKeep = Join-Path $bak 'CHRONOCROSS.exe'; $statePath = Join-Path $bak 'state.json'
    Section 'a CHRONOCROSS.exe an earlier version patched (noted in state.json): patched again from the kept original'
    # the original with the spec's first edit only, standing for what an earlier version made
    $b = [IO.File]::ReadAllBytes($ccOrig)
    $e = $cc.edits[0]; $at = [Convert]::ToInt32([string]$e[0], 16); $hex = [string]$e[2]
    for ($k = 0; $k -lt $hex.Length; $k += 2) { $b[$at + $k / 2] = [Convert]::ToByte($hex.Substring($k, 2), 16) }
    [IO.File]::WriteAllBytes($ccPath, $b)
    $st = Read-Json $statePath
    $st.cc_exe_patched = Sha $ccPath
    [IO.File]::WriteAllText($statePath, ($st | ConvertTo-Json -Depth 4), (New-Object Text.UTF8Encoding($false)))
    Check 'the installer ends with 0' ((Invoke-Installer $new 'install' @('-NoMovie')) -eq 0)
    Test-CcExe $cc '[earlier exe]'

    Section 'a CHRONOCROSS.exe the package does not know (a game update): left as it is, nothing written'
    [IO.File]::WriteAllBytes($ccPath, $Ascii.GetBytes('an updated CHRONOCROSS.exe'))
    $upd = Sha $ccPath
    $watch = @('data\lang.dat', 'data\font.dat', 'data\radicaldreamers.dat', 'RADICALDREAMERS.exe', 'CHRONOCROSS.exe', 'opencross.exe') | ForEach-Object { Join-Path $game $_ }
    $watch += @(Get-ChildItem -LiteralPath $bak -Recurse -File | Where-Object { $_.Name -ne 'state.json' } | ForEach-Object { $_.FullName })
    $before = @{}; foreach ($p in $watch) { $before[$p] = Stamp $p }
    Check 'the installer ends with 0' ((Invoke-Installer $new 'install' @('-NoMovie')) -eq 0)
    Check 'CHRONOCROSS.exe is left as it is' ((Sha $ccPath) -eq $upd)
    $touched = @($watch | Where-Object { (Stamp $_) -ne $before[$_] } | ForEach-Object { $_.Substring($game.Length + 1) })
    Check "no file is written (the kept original included)$(if ($touched) { ': ' + ($touched -join ', ') })" ($touched.Count -eq 0)
    Check 'the kept CHRONOCROSS.exe is still the original' ((Sha $ccKeep) -eq $orig['CHRONOCROSS.exe'])

    Section 'the original CHRONOCROSS.exe again (Steam: verify the game files): patched'
    Copy-Item -LiteralPath $ccOrig -Destination $ccPath -Force
    Check 'the installer ends with 0' ((Invoke-Installer $new 'install' @('-NoMovie')) -eq 0)
    Test-Installed $man $rd '[exe]' $cc
}

# ---------------------------------------------------------------- the game's hd.dat / ui.dat is not the one the patch knows
foreach ($n in $modKnown) {
    Section "the game's data\$n has a member the patch does not know: the mod's $n is left out"
    $datGame = Join-Path $game "data\$n"
    New-MiniDat $datGame $modKrp[$n] (Join-Path $real "data\$n") -Spoil
    Remove-Item -LiteralPath (Join-Path $mod $n) -Force
    $log = Join-Path $bak 'patch_log.txt'
    if (Test-Path -LiteralPath $log) { Remove-Item -LiteralPath $log -Force }
    $watch = @('data\lang.dat', 'data\font.dat', 'data\radicaldreamers.dat') | ForEach-Object { Join-Path $game $_ }
    $watch += @($modKnown | Where-Object { $_ -ne $n } | ForEach-Object { Join-Path $mod $_ })
    $before = @{}; foreach ($p in $watch) { $before[$p] = Stamp $p }
    Check 'the installer ends with 0' ((Invoke-Installer $new 'install' @('-NoMovie')) -eq 0)
    Check "no $n in the mod folder" (-not (Test-Path -LiteralPath (Join-Path $mod $n)))
    Check "no $n being made is left" (-not (Test-Path -LiteralPath (Join-Path $mod "$n.tmp")))
    $why = @(if (Test-Path -LiteralPath $log) { Get-Content -LiteralPath $log -Encoding UTF8 | Where-Object { $_ -like '!!*' } })
    Check "the log says why: $($why -join ' / ')" ($why.Count -gt 0)
    Check "the data files$(if ($modKnown.Count -gt 1) { ' and the mod''s other archive' }) are not written again" (@($watch | Where-Object { (Stamp $_) -ne $before[$_] }).Count -eq 0)
    Test-NoLeftovers ''

    Section "the game's data\$n as the patch knows it again"
    New-MiniDat $datGame $modKrp[$n] (Join-Path $real "data\$n")
    Check 'the installer ends with 0' ((Invoke-Installer $new 'install' @('-NoMovie')) -eq 0)
    Test-Installed $man $rd "[$n]" $cc
}

# ---------------------------------------------------------------- the movie step when the movies cannot be made
Get-Mp4 | Remove-Item -Force
Section 'the movie step: no bink2w32.dll and no data\movie.dat in the game folder'
Check 'the installer ends with 0' ((Invoke-Installer $new 'install') -eq 0)
Check 'no movie' ((Get-Mp4).Count -eq 0)
Test-NoLeftovers ''
Test-Installed $man $rd '[still]' $cc
Test-OcExe '[still]'

[IO.File]::WriteAllBytes((Join-Path $game 'bink2w32.dll'), [byte[]](1, 2, 3, 4))
foreach ($case in @(@('a ZIP of other files', 'zip'), @('not a ZIP', 'raw'))) {
    Section "the movie step: data\movie.dat is $($case[0])"
    $dat = Join-Path $game 'data\movie.dat'
    if ($case[1] -eq 'zip') { New-Zip $dat 'other.bk2' } else { [IO.File]::WriteAllBytes($dat, (New-Object byte[] 4096)) }
    $log = Join-Path $bak 'movie_log.txt'
    if (Test-Path -LiteralPath $log) { Remove-Item -LiteralPath $log -Force }
    Check 'the installer ends with 0' ((Invoke-Installer $new 'install') -eq 0)
    Check 'no movie' ((Get-Mp4).Count -eq 0)
    Test-NoLeftovers ''
    $why = @(if (Test-Path -LiteralPath $log) { Get-Content -LiteralPath $log -Encoding UTF8 | Where-Object { $_ -like '!!*' } })
    Check "the log says why: $($why -join ' / ')" ($why.Count -gt 0)
    $st = Read-Json (Join-Path $bak 'state.json')
    Check 'state.json lists no movie as made' (-not $st.movies -or @($st.movies.PSObject.Properties).Count -eq 0)
}
Remove-Item -LiteralPath (Join-Path $game 'data\movie.dat'), (Join-Path $game 'bink2w32.dll') -Force

# ---------------------------------------------------------------- the movies for real
if ($Movies) {
    if (-not $real -or -not (Test-Path -LiteralPath (Join-Path $real 'bink2w32.dll')) -or -not (Test-Path -LiteralPath (Join-Path $real 'data\movie.dat'))) { throw '-Movies needs the game (data\movie.dat, bink2w32.dll): pass -GameDir <game folder>' }
    Section "the movies, from $real\data\movie.dat"
    Copy-Item -LiteralPath (Join-Path $real 'bink2w32.dll') -Destination (Join-Path $game 'bink2w32.dll')
    Copy-Item -LiteralPath (Join-Path $real 'data\movie.dat') -Destination (Join-Path $game 'data\movie.dat')
    $t0 = Get-Date
    Check 'the installer ends with 0' ((Invoke-Installer $new 'install') -eq 0)
    Write-Host ("  took {0:F0} s" -f ((Get-Date) - $t0).TotalSeconds)
    $names = @($man.movies.names | ForEach-Object { "${_}_jp.mp4" })
    Check "the mod folder has $($names -join ', ')" (@($names | Where-Object { -not (Test-Path -LiteralPath (Join-Path $mod $_)) }).Count -eq 0 -and (Get-Mp4).Count -eq $names.Count)
    Test-NoLeftovers ''
    $st = Read-Json (Join-Path $bak 'state.json')
    $made = @{}; $ok = $true
    foreach ($n in $names) {
        $p = Join-Path $mod $n
        if (-not (Test-Path -LiteralPath $p)) { $ok = $false; continue }
        $made[$n] = Get-MovieSha $p
        if ($st.movies.$n -ne "$($man.movies.key):$(Sha $p)") { $ok = $false }
        # (not a check: build\movie_install is there only after tools\movie_kr.ps1 -AsInstalled, which compares every
        # frame with the build's, and may be older than the package)
        $ref = Join-Path $root "build\movie_install\$n"
        if (Test-Path -LiteralPath $ref) { Write-Host ("  {0}: {1:F1} MB, {2} build\movie_install\{0}" -f $n, ((Get-Item -LiteralPath $p).Length / 1e6), $(if ((Get-MovieSha $ref) -eq $made[$n]) { 'the same pictures and sound as' } else { 'NOT the pictures and sound of' })) }
    }
    Check 'state.json lists each movie with the key of the files it was made from and its hash' $ok
    Test-Installed $man $rd '[movies]' $cc

    Section 'install again: the movies are kept'
    $before = @{}; foreach ($n in $names) { $before[$n] = Stamp (Join-Path $mod $n) }
    Check 'the installer ends with 0' ((Invoke-Installer $new 'install') -eq 0)
    Check 'no movie is made a second time' (@($names | Where-Object { (Stamp (Join-Path $mod $_)) -ne $before[$_] }).Count -eq 0)

    $last = $names[$names.Count - 1]
    Section "install again without $last"
    Remove-Item -LiteralPath (Join-Path $mod $last) -Force
    Check 'the installer ends with 0' ((Invoke-Installer $new 'install') -eq 0)
    Check "$last is made again: the same pictures and sound" ((Test-Path -LiteralPath (Join-Path $mod $last)) -and (Get-MovieSha (Join-Path $mod $last)) -eq $made[$last])
    $st = Read-Json (Join-Path $bak 'state.json')
    Check "state.json has the hash of the new $last" ((Test-Path -LiteralPath (Join-Path $mod $last)) -and $st.movies.$last -eq "$($man.movies.key):$(Sha (Join-Path $mod $last))")
    Check 'the other movies are not touched' (@($names | Where-Object { $_ -ne $last -and (Stamp (Join-Path $mod $_)) -ne $before[$_] }).Count -eq 0)
    Test-NoLeftovers ''
}

# ---------------------------------------------------------------- uninstall
Section 'uninstall'
Check 'the installer ends with 0' ((Invoke-Installer $new 'uninstall') -eq 0)
foreach ($n in 'lang.dat', 'font.dat', 'radicaldreamers.dat') { Check "data\$n is the original" ((Sha (Join-Path $game "data\$n")) -eq $orig[$n]) }
Check 'RADICALDREAMERS.exe is the original' ((Sha (Join-Path $game 'RADICALDREAMERS.exe')) -eq $orig['RADICALDREAMERS.exe'])
if ($orig['CHRONOCROSS.exe']) { Check 'CHRONOCROSS.exe is the original' ((Sha (Join-Path $game 'CHRONOCROSS.exe')) -eq $orig['CHRONOCROSS.exe']) }
Check $(if ($OpenCross) { 'opencross.exe is the one it was again' } else { 'the file standing for opencross.exe is as it was' }) ((Sha (Join-Path $game 'opencross.exe')) -eq $standIn)
Check 'the mod folder is gone' (-not (Test-Path -LiteralPath $mod))
Check 'the backup folder is gone' (-not (Test-Path -LiteralPath $bak))
$c = [IO.File]::ReadAllText($config)
Check 'config.ini: Language=1 again, the other lines as they were' ($c -match '(?m)^Language=1\r?$' -and $c -match '(?m)^Voice=5\r?$' -and $c -match '(?m)^WindowMode=0\r?$' -and -not ($c -match '(?m)^RDLangKR='))
$i = [IO.File]::ReadAllText((Join-Path $game 'opencross.ini'))
Check 'opencross.ini: Language=en again, no line for the mod' ($i -match '(?m)^Language=en\r?$' -and -not ($i -match "(?m)^$ModName="))
Test-NoLeftovers ''

# ---------------------------------------------------------------- a data file the package does not know, and no backup
Section 'install over a data\lang.dat that is neither the original nor the patch''s (no backup): the installer stops'
$langPath = Join-Path $game 'data\lang.dat'
[IO.File]::WriteAllBytes($langPath, $Ascii.GetBytes('not the game''s lang.dat'))
$watch = @('data\lang.dat', 'data\font.dat', 'data\radicaldreamers.dat', 'RADICALDREAMERS.exe', 'CHRONOCROSS.exe', 'opencross.exe', 'opencross.ini') | ForEach-Object { Join-Path $game $_ }
$before = @{}; foreach ($p in $watch) { $before[$p] = Stamp $p }
Check 'the installer ends with 1' ((Invoke-Installer $new 'install' @('-NoMovie')) -eq 1)
Check 'no file is written' (@($watch | Where-Object { (Stamp $_) -ne $before[$_] }).Count -eq 0)
Check 'no backup folder and no mod folder' (-not (Test-Path -LiteralPath $bak) -and -not (Test-Path -LiteralPath $mod))
Check 'config.ini is as it was' ([IO.File]::ReadAllText($config) -match '(?m)^Language=1\r?$')
Test-NoLeftovers ''
Copy-Item -LiteralPath (Join-Path $root 'backup\lang.dat') -Destination $langPath -Force

Write-Host ''
Write-Host ("{0} checks passed, {1} failed" -f $script:passed, $script:failed) -ForegroundColor $(if ($script:failed) { 'Red' } else { 'Green' })
if ($Keep) { Write-Host "kept: $work" } else { Remove-Item -LiteralPath $work -Recurse -Force }
if ($script:failed) { exit 1 }
