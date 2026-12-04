# Korean opening and ending movies for OpenCross (a01op, b28end, final). Their Japanese text is burned into the picture
# of every language version; tools\movie_kr.cs rebuilds the picture under it from the other five languages and draws
# the Korean lines (text\movie_kr.tsv) with the Japanese lines' fade (settings: tools\movie_kr.json).
#
# The patch ships no movie. This script makes, per movie:
#   build\movie\<name>.layers   the Korean lines as drawn here: this is what the package carries (tools\make_package)
#   build\movie\<name>_jp.mp4   the movie, to look at (H.264 + AAC, the shipped movie's length and sound)
# and the installer makes the mp4 on the player's PC from the game's movie.dat, the layers and tools\movie_kr.cs.
#
# Needs only Windows and the game: the game's own bink2w32.dll decodes the Bink 2 movies, the .NET Framework's csc.exe
# compiles tools\movie_kr.cs (x86, for that DLL) and Media Foundation encodes. No Python, no RAD Video Tools.
# Fonts: Noto Serif KR and Noto Sans KR (their Black weight) installed in Windows (only here: the layers hold the drawn
# lines).
#   powershell -ExecutionPolicy Bypass -File tools\movie_kr.ps1 [-Movie a01op,b28end,final] [-GameDir <game folder>]
#     -Preview      layers, reports and before / after sheets only (build\report\kr_<movie>_*), no mp4
#     -Timeline     per-frame text pixel counts of each language (build\report\kr_<movie>_timeline.csv), to pick frames
#     -AsInstalled  what the installer does: build\movie_install\<name>_jp.mp4 from movie.dat and build\movie\*.layers,
#                   then every frame compared with this script's own build of the movie (run that first, with -Hashes)
#     -Hashes       also build\report\kr_<movie>_hashes.csv, a hash of every frame
# The language versions are taken out of data\movie.dat into %TEMP%\chronocross-kr-movie (about 700 MB, kept for the
# next run; delete it when done).
param([string[]]$Movie = @('a01op', 'b28end', 'final'), [string]$GameDir = '', [switch]$Preview, [switch]$Timeline,
      [switch]$AsInstalled, [switch]$Hashes)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$GameName = 'CHRONO CROSS  THE RADICAL DREAMERS EDITION'
$Langs = 'jp', 'en', 'fr', 'it', 'de', 'es'
$Movie = @($Movie | ForEach-Object { $_ -split ',' } | Where-Object { $_ })   # -File passes a,b as one string

function Find-GameDir {
    if ($GameDir) {
        if (Test-Path -LiteralPath (Join-Path $GameDir 'data\movie.dat')) { return (Resolve-Path -LiteralPath $GameDir).Path }
        throw "not the game folder (no data\movie.dat): $GameDir"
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
    foreach ($c in $cands) { if (Test-Path -LiteralPath (Join-Path $c 'data\movie.dat')) { return $c } }
    throw 'game folder not found: pass -GameDir "<game folder>"'
}

$game = Find-GameDir
"game: $game"

# compile the x86 tool when the source is newer (the installer compiles the same file the same way)
$src = Join-Path $PSScriptRoot 'movie_kr.cs'
$exe = Join-Path $root 'build\tools\movie_kr.exe'
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $exe) | Out-Null
if (-not (Test-Path -LiteralPath $exe) -or (Get-Item -LiteralPath $src).LastWriteTimeUtc -gt (Get-Item -LiteralPath $exe).LastWriteTimeUtc) {
    $csc = Join-Path ([Runtime.InteropServices.RuntimeEnvironment]::GetRuntimeDirectory()) 'csc.exe'
    & $csc /nologo /platform:x86 /optimize+ /nowarn:649 "/out:$exe" /r:System.Drawing.dll /r:System.Web.Extensions.dll $src
    if ($LASTEXITCODE -ne 0) { throw 'movie_kr.cs did not compile' }
}

$config = Join-Path $PSScriptRoot 'movie_kr.json'
$tsv = Join-Path $root 'text\movie_kr.tsv'
$out = Join-Path $root 'build\movie'
$report = Join-Path $root 'build\report'
New-Item -ItemType Directory -Force -Path $out, $report | Out-Null

if ($AsInstalled) {
    # the installer's way: a folder with what the package carries, the movies straight from movie.dat
    $pkg = Join-Path $root 'build\movie_install\package'
    $dest = Join-Path $root 'build\movie_install'
    $work = Join-Path $root 'build\movie_install\work'
    New-Item -ItemType Directory -Force -Path $pkg | Out-Null
    Copy-Item -LiteralPath $config -Destination $pkg -Force
    foreach ($name in $Movie) {
        $layers = Join-Path $out "$name.layers"
        if (-not (Test-Path -LiteralPath $layers)) { throw "no build\movie\$name.layers: build the movie first (without -AsInstalled)" }
        Copy-Item -LiteralPath $layers -Destination $pkg -Force
    }
    foreach ($name in $Movie) {
        $h = Join-Path $report "kr_${name}_hashes_install.csv"
        & $exe install $game $pkg $dest $work $name --hashes $h | Where-Object { $_ -notmatch '^(frame |@ )' -or $_ -match '^@ \S+ \d*0$' }
        if ($LASTEXITCODE -ne 0) { throw "movie_kr install $name failed (exit $LASTEXITCODE)" }
        $ref = Join-Path $report "kr_${name}_hashes.csv"
        if (Test-Path -LiteralPath $ref) {
            $a = [IO.File]::ReadAllText($ref); $b = [IO.File]::ReadAllText($h)
            if ($a -ceq $b) { "${name}: every frame is the frame of this script's build ($(@($a -split "`n").Count - 1) frames)" }
            else { throw "${name}: frames differ from this script's build (compare $ref and $h)" }
        } else { "${name}: no $ref to compare with (build the movie with -Hashes)" }
    }
    return
}

# the six language versions of each movie, out of movie.dat (a stored ZIP)
$work = Join-Path ([IO.Path]::GetTempPath()) 'chronocross-kr-movie'
New-Item -ItemType Directory -Force -Path $work | Out-Null
Add-Type -AssemblyName System.IO.Compression, System.IO.Compression.FileSystem
$zip = [IO.Compression.ZipFile]::OpenRead((Join-Path $game 'data\movie.dat'))
try {
    foreach ($name in $Movie) {
        foreach ($l in $Langs) {
            $member = "${name}_$l.bk2"
            $e = $zip.Entries | Where-Object { $_.FullName -eq $member -or $_.FullName -eq "movie/$member" } | Select-Object -First 1
            if (-not $e) { throw "movie.dat has no $member" }
            $dest = Join-Path $work $member
            if (-not (Test-Path -LiteralPath $dest) -or (Get-Item -LiteralPath $dest).Length -ne $e.Length) {
                [IO.Compression.ZipFileExtensions]::ExtractToFile($e, $dest, $true)
            }
        }
    }
} finally { $zip.Dispose() }

foreach ($name in $Movie) {
    $cmd = if ($Timeline) { 'timeline' } else { 'build' }
    $args1 = @($game, $work, $config, $tsv, $out, $report, $name, $cmd)
    if ($Preview) { $args1 += '--no-encode' }
    if ($Hashes) { $args1 += @('--hashes', (Join-Path $report "kr_${name}_hashes.csv")) }
    "== $name ($cmd) =="
    & $exe @args1 | Where-Object { $_ -notmatch '^frame ' }
    if ($LASTEXITCODE -ne 0) { throw "movie_kr $name failed (exit $LASTEXITCODE)" }
}
