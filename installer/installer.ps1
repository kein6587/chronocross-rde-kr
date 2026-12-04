# 크로노 크로스 RDE 한글 패치 설치·제거 (설치.bat / 제거.bat이 실행합니다)
#   powershell -NoProfile -ExecutionPolicy Bypass -File installer.ps1 install|uninstall [-GameDir <게임 폴더>]
# 바꾸는 것 (원본은 <게임 폴더>\ChronoCrossKorean_backup 에 보관, 제거하면 되돌립니다)
#   - data\lang.dat, data\font.dat (공식 실행 파일의 일본어 슬롯 = 한국어)
#   - 공식 런처 설정 config.ini 의 Language=5 (일본어 슬롯)
#   - OpenCross가 있으면: mods\ChronoCrossKorean 모드, opencross.ini 의 [Mods]/[Game] Language=jp,
#     opencross.exe 안의 일본어 UI 문자열, 설정 창(Esc)의 영어 문자열과 한글 글꼴, 이름 입력표
#     (payload\opencross_patch.json, tools\oc_exe_patch.ps1 이 만듭니다)
#   - RADICAL DREAMERS (payload\radicaldreamers.dat, payload\rd_exe_patch.json: tools\rd_kr.ps1 이 만듭니다):
#     data\radicaldreamers.dat 의 일본어 칸 = 한국어(+ 한글 글꼴), RADICALDREAMERS.exe 는 런처 언어가 일본어(5)일 때
#     번역 표를 읽는 모드로 돌면서 일본어 칸의 글·메뉴 문구·부제 그림을 쓰게 고칩니다(RD의 원래 일본어 모드는
#     translate.txt 를 읽지 않고 롬의 글을 그대로 그립니다). 다른 언어는 원래대로입니다.
#     0.1.3~0.1.4가 config.ini 에 쓰던 RDLangKR 줄은 지웁니다.
#   - 오프닝·엔딩 영상(OpenCross 전용): 패치에는 영상 파일이 없습니다. 설치할 때 게임의 data\movie.dat 으로 이 PC에서
#     mods\ChronoCrossKorean\<이름>_jp.mp4 를 만듭니다 (payload\movie: 만드는 프로그램의 소스 movie_kr.cs, 설정
#     movie_kr.json, 한국어 줄을 그려 둔 <이름>.layers. tools\movie_kr.ps1 이 만듭니다). 만들 수 없으면 건너뛰고,
#     그때는 영상 속 글만 일본어로 남습니다. -NoMovie 로 이 단계를 뺄 수 있습니다.
param([Parameter(Position = 0)][ValidateSet('install', 'uninstall')][string]$Mode = 'install',
      [string]$GameDir = '', [switch]$NoMovie)

$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$payload = Join-Path $here 'payload'
$GameName = 'CHRONO CROSS  THE RADICAL DREAMERS EDITION'
$ModName = 'ChronoCrossKorean'
$BackupName = 'ChronoCrossKorean_backup'
$Latin = [Text.Encoding]::GetEncoding(28591)      # 바이트 1개 = 문자 1개
$Utf8 = New-Object Text.UTF8Encoding($false)

function Say([string]$text, [string]$color = 'Gray') { Write-Host $text -ForegroundColor $color }
function Fail([string]$text) { Say ''; Say "오류: $text" 'Red'; exit 1 }
function Sha([string]$path) { (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToUpper() }

# ---------------------------------------------------------------- 게임 폴더
function Find-GameDir {
    if ($GameDir) {
        if (Test-Path -LiteralPath (Join-Path $GameDir 'data\lang.dat')) { return (Resolve-Path -LiteralPath $GameDir).Path }
        Fail "게임 폴더가 아닙니다: $GameDir"
    }
    $cands = New-Object System.Collections.Generic.List[string]
    try {
        $steam = (Get-ItemProperty -Path 'HKCU:\Software\Valve\Steam' -ErrorAction Stop).SteamPath
        if ($steam) {
            $steam = $steam -replace '/', '\'
            $cands.Add((Join-Path $steam "steamapps\common\$GameName"))
            $vdf = Join-Path $steam 'steamapps\libraryfolders.vdf'
            if (Test-Path -LiteralPath $vdf) {
                foreach ($m in [regex]::Matches((Get-Content -LiteralPath $vdf -Raw), '"path"\s+"([^"]+)"')) {
                    $cands.Add((Join-Path ($m.Groups[1].Value -replace '\\\\', '\') "steamapps\common\$GameName"))
                }
            }
        }
    } catch { }
    $cands.Add("C:\Program Files (x86)\Steam\steamapps\common\$GameName")
    foreach ($c in $cands) { if (Test-Path -LiteralPath (Join-Path $c 'data\lang.dat')) { return $c } }
    Add-Type -AssemblyName System.Windows.Forms
    $dlg = New-Object System.Windows.Forms.FolderBrowserDialog
    $dlg.Description = '크로노 크로스 게임 폴더를 골라 주세요 (data 폴더가 들어 있는 폴더)'
    if ($dlg.ShowDialog() -eq [System.Windows.Forms.DialogResult]::OK -and (Test-Path -LiteralPath (Join-Path $dlg.SelectedPath 'data\lang.dat'))) {
        return $dlg.SelectedPath
    }
    Fail '게임 폴더를 찾지 못했습니다. 설치.bat 대신 installer.ps1 -GameDir "<게임 폴더>" 로 실행해 주세요.'
}

function Assert-Closed {
    $p = Get-Process -Name CHRONOCROSS, CHRONOCROSS_LAUNCHER, RADICALDREAMERS, opencross -ErrorAction SilentlyContinue
    if ($p) { Fail ('게임을 먼저 종료해 주세요: ' + (($p | ForEach-Object { $_.Name }) -join ', ')) }
}

function Assert-Writable([string]$dir) {
    $probe = Join-Path $dir ('.write_test_' + [guid]::NewGuid().ToString('N'))
    try { [IO.File]::WriteAllBytes($probe, [byte[]](1)); Remove-Item -LiteralPath $probe -Force }
    catch { Fail "게임 폴더에 쓸 수 없습니다. 설치.bat 을 마우스 오른쪽 버튼 > 관리자 권한으로 실행해 주세요.`n($dir)" }
}

# ---------------------------------------------------------------- 패치 파일 (나뉜 조각을 이어 붙여 쓰고 해시 확인)
function Write-Payload([string]$name, [string]$dest) {
    $f = $Manifest.files.$name
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $dest) | Out-Null
    $tmp = "$dest.tmp"
    $out = [IO.File]::Create($tmp)
    try {
        foreach ($part in $f.parts) {
            $in = [IO.File]::OpenRead((Join-Path $payload $part))
            try { $in.CopyTo($out) } finally { $in.Dispose() }
        }
    } finally { $out.Dispose() }
    if ((Sha $tmp) -ne $f.sha256) { Remove-Item -LiteralPath $tmp -Force; Fail "패치 파일이 손상되었습니다: $name (다시 내려받아 주세요)" }
    Move-Item -LiteralPath $tmp -Destination $dest -Force
}

# ---------------------------------------------------------------- 설정 파일
function Read-Lines([string]$path) {
    $list = New-Object System.Collections.Generic.List[string]
    if (Test-Path -LiteralPath $path) { foreach ($l in [IO.File]::ReadAllLines($path)) { $list.Add($l) } }
    return , $list
}

function Get-IniValue($lines, [string]$section, [string]$key) {
    $in = $false
    foreach ($l in $lines) {
        if ($l -match '^\s*\[(.+)\]\s*$') { $in = ($Matches[1] -ieq $section); continue }
        if ($in -and $l -match "^\s*$([regex]::Escape($key))\s*=(.*)$") { return $Matches[1].Trim() }
    }
    return $null
}

# [section] 의 key=value 를 넣거나 바꾸고, $value가 $null이면 지웁니다
function Set-IniValue($lines, [string]$section, [string]$key, $value) {
    $out = New-Object System.Collections.Generic.List[string]
    foreach ($l in $lines) { $out.Add($l) }
    $start = -1; $end = $out.Count
    for ($i = 0; $i -lt $out.Count; $i++) {
        if ($out[$i] -match '^\s*\[(.+)\]\s*$') {
            if ($start -ge 0) { $end = $i; break }
            if ($Matches[1] -ieq $section) { $start = $i }
        }
    }
    if ($start -lt 0) {
        if ($null -ne $value) {
            if ($out.Count -and $out[$out.Count - 1].Trim()) { $out.Add('') }
            $out.Add("[$section]"); $out.Add("$key=$value")
        }
        return , $out
    }
    $at = -1
    for ($i = $end - 1; $i -gt $start; $i--) {
        if ($out[$i] -match "^\s*$([regex]::Escape($key))\s*=") { $out.RemoveAt($i); $end--; $at = $i }
    }
    if ($null -ne $value) {
        if ($at -lt 0) { $at = $end; while ($at - 1 -gt $start -and -not $out[$at - 1].Trim()) { $at-- } }
        $out.Insert($at, "$key=$value")
    }
    return , $out
}

function Write-Lines([string]$path, $lines) { [IO.File]::WriteAllLines($path, [string[]]$lines, $Utf8) }

# 공식 런처 설정 (Documents\My Games\<게임>\Steam\<id>\config.ini)
function Get-LauncherConfigs {
    $docs = [Environment]::GetFolderPath('MyDocuments')
    $base = Join-Path $docs 'My Games'
    if (-not (Test-Path -LiteralPath $base)) { return @() }
    return @(Get-ChildItem -LiteralPath $base -Directory | Where-Object { $_.Name -like 'CHRONO CROSS*RADICAL DREAMERS*' } |
             ForEach-Object { Get-ChildItem -LiteralPath $_.FullName -Recurse -Filter config.ini -File })
}

function Set-LauncherLanguage([string]$path, [string]$value) {
    $text = $Latin.GetString([IO.File]::ReadAllBytes($path))
    $m = [regex]::Match($text, '(?m)^Language=(\d+)')
    if (-not $m.Success) { return $null }
    $old = $m.Groups[1].Value
    if ($old -ne $value) { [IO.File]::WriteAllBytes($path, $Latin.GetBytes($text.Substring(0, $m.Groups[1].Index) + $value + $text.Substring($m.Groups[1].Index + $m.Groups[1].Length))) }
    return $old
}

# config.ini 의 key=value 줄을 넣거나 바꾸고, $value가 $null이면 지웁니다 (줄바꿈 모양은 파일 그대로). 바뀌었으면 $true
function Set-ConfigKey([string]$path, [string]$key, $value) {
    $text = $Latin.GetString([IO.File]::ReadAllBytes($path))
    $m = [regex]::Match($text, "(?m)^$([regex]::Escape($key))=[^\r\n]*(\r?\n)?")
    if ($null -eq $value) {
        if (-not $m.Success) { return $false }
        $text = $text.Remove($m.Index, $m.Length)
    } elseif ($m.Success) {
        if ($m.Value.TrimEnd("`r", "`n") -eq "$key=$value") { return $false }
        $text = $text.Substring(0, $m.Index) + "$key=$value" + $m.Groups[1].Value + $text.Substring($m.Index + $m.Length)
    } else {
        $nl = "`n"; if ($text.Contains("`r`n") -or -not $text) { $nl = "`r`n" }
        if ($text -and -not $text.EndsWith("`n")) { $text += $nl }
        $text += "$key=$value$nl"
    }
    [IO.File]::WriteAllBytes($path, $Latin.GetBytes($text))
    return $true
}

# ---------------------------------------------------------------- RADICALDREAMERS.exe: rd_exe_patch.json 의 바이트 고침
function Get-HexBytes([string]$h) { return [byte[]]@(for ($k = 0; $k -lt $h.Length; $k += 2) { [Convert]::ToByte($h.Substring($k, 2), 16) }) }

function Patch-RdExe([byte[]]$b, $spec) {
    foreach ($e in $spec.edits) {
        $at = [Convert]::ToInt32([string]$e[0], 16)
        $old = Get-HexBytes ([string]$e[1]); $new = Get-HexBytes ([string]$e[2])
        if ($at + $old.Length -gt $b.Length -or -not (Test-At $b $at $old)) { return $false }
        [Array]::Copy($new, 0, $b, $at, $new.Length)
    }
    return $true
}

# ---------------------------------------------------------------- opencross.exe 문자열·이름 입력표 패치
function Get-Rdata([byte[]]$b) {
    $pe = [BitConverter]::ToInt32($b, 0x3C)
    $n = [BitConverter]::ToUInt16($b, $pe + 6); $opt = [BitConverter]::ToUInt16($b, $pe + 20)
    for ($i = 0; $i -lt $n; $i++) {
        $s = $pe + 24 + $opt + 40 * $i
        if ([Text.Encoding]::ASCII.GetString($b, $s, 8).TrimEnd([char]0) -eq '.rdata') {
            $size = [BitConverter]::ToUInt32($b, $s + 16); $ptr = [BitConverter]::ToUInt32($b, $s + 20)
            return @([int]$ptr, [int]($ptr + $size))
        }
    }
    throw '.rdata 없음'
}

function Test-At([byte[]]$b, [int]$i, [byte[]]$pat) {
    for ($k = 0; $k -lt $pat.Length; $k++) { if ($b[$i + $k] -ne $pat[$k]) { return $false } }
    return $true
}

function Patch-OpenCross([byte[]]$b, $spec) {
    $r = Get-Rdata $b; $lo = $r[0]; $hi = $r[1]
    $text = $Latin.GetString($b)
    $u32 = New-Object Text.UTF32Encoding($false, $false)
    $hits = 0; $missing = 0
    foreach ($s in $spec.strings) {
        if ($s[0] -eq 'u8') { $old = [byte[]]($Utf8.GetBytes([string]$s[1]) + [byte[]](0)); $new = $Utf8.GetBytes([string]$s[2]); $step = 1 }
        else { $old = [byte[]]($u32.GetBytes([string]$s[1]) + [byte[]](0, 0, 0, 0)); $new = $u32.GetBytes([string]$s[2]); $step = 4 }
        if ($new.Length -gt $old.Length - $step) { $missing++; continue }
        $pat = $Latin.GetString($old)
        $loose = New-Object System.Collections.Generic.List[int]; $strict = New-Object System.Collections.Generic.List[int]
        $pos = $lo
        while ($pos -lt $hi) {
            $i = $text.IndexOf($pat, $pos, $hi - $pos, [StringComparison]::Ordinal)
            if ($i -lt 0) { break }
            # 앞 문자열의 끝(NUL) 바로 뒤에서 시작하고, 앞서 바꾼 자리가 아닌 것만
            if ($i % $step -eq 0 -and $b[$i - 1] -eq 0 -and (Test-At $b $i $old)) {
                $loose.Add($i)
                $zero = $true; for ($k = 1; $k -le $step; $k++) { if ($b[$i - $k] -ne 0) { $zero = $false } }
                if ($zero) { $strict.Add($i) }
            }
            $pos = $i + 1
        }
        $use = $strict; if ($loose.Count -eq 1) { $use = $loose }
        if ($use.Count -eq 0) { $missing++; continue }
        foreach ($i in $use) {
            [Array]::Copy($new, 0, $b, $i, $new.Length)
            for ($k = $new.Length; $k -lt $old.Length; $k++) { $b[$i + $k] = 0 }
        }
        $hits += $use.Count
    }
    # 바이트 고침 (설정 창 글꼴의 글자 범위에 한글): 그 바이트열이 파일에 한 번만 있을 때만
    $edits = 0
    foreach ($p in @($spec.bytes)) {
        if (-not $p) { continue }
        $old = [byte[]]@(for ($k = 0; $k -lt $p[0].Length; $k += 2) { [Convert]::ToByte($p[0].Substring($k, 2), 16) })
        $new = [byte[]]@(for ($k = 0; $k -lt $p[1].Length; $k += 2) { [Convert]::ToByte($p[1].Substring($k, 2), 16) })
        $pat = $Latin.GetString($old)
        $i = $text.IndexOf($pat, [StringComparison]::Ordinal)
        if ($i -ge 0 -and $text.IndexOf($pat, $i + 1, [StringComparison]::Ordinal) -lt 0) { [Array]::Copy($new, 0, $b, $i, $new.Length); $edits++ }
    }
    # 이름 입력표: kJpGlyphChars {u16 code, u16 0, u32 문자}
    $head = [byte[]]@(for ($k = 0; $k -lt $spec.glyph_table_head.Length; $k += 2) { [Convert]::ToByte($spec.glyph_table_head.Substring($k, 2), 16) })
    $t = $text.IndexOf($Latin.GetString($head), $lo, $hi - $lo, [StringComparison]::Ordinal)
    $glyphs = 0
    if ($t -ge 0) {
        $entries = @{}; $prev = -1; $i = $t
        while ($i + 8 -le $hi) {
            $key = [BitConverter]::ToUInt16($b, $i); $pad = [BitConverter]::ToUInt16($b, $i + 2); $cp = [BitConverter]::ToUInt32($b, $i + 4)
            if ($pad -ne 0 -or $cp -gt 0x10FFFF -or $key -le $prev) { break }
            $entries[[int]$key] = $i; $prev = $key; $i += 8
        }
        foreach ($g in $spec.glyphs) {
            if ($entries.ContainsKey([int]$g[0])) { [Array]::Copy([BitConverter]::GetBytes([uint32]$g[1]), 0, $b, $entries[[int]$g[0]] + 4, 4); $glyphs++ }
        }
    }
    return @{ hits = $hits; missing = $missing; glyphs = $glyphs; edits = $edits }
}

# ---------------------------------------------------------------- 자막 영상: 설치할 때 이 PC에서 만듭니다
# 게임의 영상은 글이 그림에 박혀 있고 언어판마다 따로 있습니다. movie_kr.cs 를 .NET Framework 의 csc.exe 로 컴파일해
# (게임의 bink2w32.dll 을 쓰려고 x86) 돌리면, movie.dat 에서 여섯 언어판을 임시 폴더에 꺼내 일본어 글 밑의 그림을 다른
# 언어판으로 되살리고 한국어 줄(<이름>.layers)을 얹어 H.264 mp4 로 씁니다. movie.dat 이 이 패치가 아는 것과 다르거나
# Windows 에 인코더가 없으면 아무것도 쓰지 않고 끝납니다.
function Install-Movies([string]$game, [string]$mod, [string]$bak, $state) {
    $mv = $Manifest.movies
    if (-not $mv) { return }
    $dir = Join-Path $payload 'movie'
    $made = @{}
    if ($state.ContainsKey('movies') -and $state['movies']) {
        if ($state['movies'] -is [hashtable]) { $made = $state['movies'] }
        else { $state['movies'].PSObject.Properties | ForEach-Object { $made[$_.Name] = $_.Value } }
    }
    $state['movies'] = $made
    # 만들다 만 것(창을 닫는 등)이 남아 있으면 지웁니다
    Get-ChildItem -LiteralPath $mod -Filter '*.tmp.mp4' -ErrorAction SilentlyContinue | Remove-Item -Force -ErrorAction SilentlyContinue
    $need = @()
    foreach ($name in @($mv.names)) {
        $file = "${name}_jp.mp4"; $dest = Join-Path $mod $file
        if (Test-Path -LiteralPath $dest) {
            $cur = Sha $dest
            # 이 판의 재료로 만든 영상이거나 예전 판(0.1~0.1.4)이 넣어 준 영상이면 그대로 둡니다
            if (($made.ContainsKey($file) -and $made[$file] -eq "$($mv.key):$cur") -or (@($mv.accept.$file) -contains $cur)) { continue }
        }
        $need += $name
    }
    if ($need.Count -eq 0) { Say '  자막 영상 : 이미 있음'; return }
    $left = '오프닝·엔딩 영상 속 글만 일본어로 남고, 나머지는 한국어로 나옵니다'
    if ($NoMovie) { Say "  자막 영상 : 만들지 않음 (-NoMovie). $left." 'Yellow'; return }
    $csc = $null
    foreach ($d in 'Framework', 'Framework64') {
        $p = Join-Path $env:WINDIR "Microsoft.NET\$d\v4.0.30319\csc.exe"
        if (-not $csc -and (Test-Path -LiteralPath $p)) { $csc = $p }
    }
    $work = Join-Path ([IO.Path]::GetTempPath()) 'ChronoCrossKorean_movie'
    $why = $null
    if (-not $csc) { $why = '.NET Framework 4 의 csc.exe 가 없음' }
    elseif (-not (Test-Path -LiteralPath (Join-Path $game 'bink2w32.dll'))) { $why = '게임 폴더에 bink2w32.dll 이 없음' }
    elseif (-not (Test-Path -LiteralPath (Join-Path $game 'data\movie.dat'))) { $why = '게임 폴더에 data\movie.dat 이 없음' }
    else {
        foreach ($f in $mv.files.PSObject.Properties) {
            $p = Join-Path $dir $f.Name
            if (-not (Test-Path -LiteralPath $p) -or (Sha $p) -ne $f.Value) { $why = "패치 파일이 없거나 손상됨: payload\movie\$($f.Name) (다시 내려받아 주세요)"; break }
        }
    }
    if (-not $why) {
        # 임시 폴더에 언어판 6개(가장 큰 오프닝이 420 MB쯤), 게임 폴더에 영상 3개(220 MB쯤)
        try {
            if ((New-Object IO.DriveInfo ([IO.Path]::GetPathRoot($work))).AvailableFreeSpace -lt 700MB) { $why = "임시 폴더가 있는 드라이브에 빈 공간이 모자람 (700 MB 필요): $work" }
            elseif ((New-Object IO.DriveInfo ([IO.Path]::GetPathRoot($mod))).AvailableFreeSpace -lt 400MB) { $why = '게임이 있는 드라이브에 빈 공간이 모자람 (400 MB 필요)' }
        } catch { }
    }
    if ($why) { Say "  자막 영상 : 만들지 못해 건너뜀 ($why). $left." 'Yellow'; return }

    $log = Join-Path $bak 'movie_log.txt'
    $lines = New-Object System.Collections.Generic.List[string]
    $done = New-Object System.Collections.Generic.List[string]
    $code = -1
    Say '  자막 영상 : 게임의 영상(data\movie.dat)으로 이 PC에서 만듭니다. PC에 따라 3~15분쯤 걸립니다.' 'Cyan'
    Say '              끝날 때까지 이 창을 닫지 말아 주세요. (다른 한국어는 이미 설치됐습니다)' 'Cyan'
    try {
        if (Test-Path -LiteralPath $work) { Remove-Item -LiteralPath $work -Recurse -Force }
        New-Item -ItemType Directory -Force -Path $work | Out-Null
        $tool = Join-Path $work 'movie_kr.exe'
        $out = & $csc /nologo /platform:x86 /optimize+ /nowarn:649 "/out:$tool" /r:System.Drawing.dll /r:System.Web.Extensions.dll (Join-Path $dir 'movie_kr.cs')
        foreach ($l in @($out)) { $lines.Add([string]$l) }
        if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $tool)) { $lines.Add('!! movie_kr.cs did not compile'); $code = 1 }
        else {
            $activity = '한국어 자막 영상 만드는 중'
            & $tool install $game $dir $mod (Join-Path $work 'bk2') @need | ForEach-Object {
                $l = [string]$_
                if ($l -match '^@ (\S+) (\d+)$') {
                    $n = $Matches[1]; $pc = [int]$Matches[2]
                    Write-Progress -Activity $activity -Status ("{0}_jp.mp4 ({1}/{2})" -f $n, ([array]::IndexOf($need, $n) + 1), $need.Count) -PercentComplete $pc
                    if ($pc -eq 100) { $done.Add($n); Say "    ${n}_jp.mp4 만듦" 'Green' }
                } else { $lines.Add($l) }
            }
            $code = $LASTEXITCODE
            Write-Progress -Activity $activity -Completed
        }
    } catch { $lines.Add("!! $($_.Exception.Message)"); $code = 1 }
    finally {
        if (Test-Path -LiteralPath $work) { Remove-Item -LiteralPath $work -Recurse -Force -ErrorAction SilentlyContinue }
        Get-ChildItem -LiteralPath $mod -Filter '*.tmp.mp4' -ErrorAction SilentlyContinue | Remove-Item -Force -ErrorAction SilentlyContinue
    }
    foreach ($n in $done) { $file = "${n}_jp.mp4"; $made[$file] = "$($mv.key):$(Sha (Join-Path $mod $file))" }
    try { [IO.File]::WriteAllLines($log, [string[]]$lines, $Utf8) } catch { }
    if ($code -eq 0) { Say "  자막 영상 : 오프닝·엔딩 영상 $($done.Count)개 (mods\$ModName)" 'Green'; return }
    $why = '영상을 만드는 중에 오류'
    if ($code -eq 2) { $why = '게임의 영상 파일이 이 패치가 아는 것과 다름 (게임 업데이트?)' }
    elseif ($code -eq 3) { $why = 'Windows 에 H.264 인코더가 없음 (N·KN 에디션은 "미디어 기능 팩"을 설치한 뒤 다시 실행)' }
    Say "  자막 영상 : 만들지 못해 건너뜀 ($why). $left." 'Yellow'
    Say "              자세한 내용: $log" 'Yellow'
}

# ---------------------------------------------------------------- 설치
function Install-Patch {
    Say "크로노 크로스 RDE 한글 패치 $($Manifest.version) 설치" 'Cyan'
    $game = Find-GameDir; Say "게임 폴더: $game"
    Assert-Closed; Assert-Writable (Join-Path $game 'data')
    $bak = Join-Path $game $BackupName
    $statePath = Join-Path $bak 'state.json'
    $state = @{}
    if (Test-Path -LiteralPath $statePath) { (Get-Content -LiteralPath $statePath -Raw -Encoding UTF8 | ConvertFrom-Json).PSObject.Properties | ForEach-Object { $state[$_.Name] = $_.Value } }

    # 1) 게임 데이터: 원본·패치본이 아닌 파일(게임 업데이트 등)이 있으면 아무것도 바꾸지 않고 멈춥니다
    $plan = @()
    foreach ($name in 'lang.dat', 'font.dat') {
        $path = Join-Path $game "data\$name"
        $keep = Join-Path $bak "data\$name"
        $cur = Sha $path
        if ($cur -eq $Manifest.files.$name.sha256) { $plan += , @($name, 'done') }
        elseif ($Manifest.game_originals.$name -contains $cur) { $plan += , @($name, 'install') }
        elseif ((Test-Path -LiteralPath $keep) -and ($Manifest.game_originals.$name -contains (Sha $keep))) { $plan += , @($name, 'update') }
        else { Fail "data\$name 이 이 패치가 아는 원본과 다릅니다 (게임 업데이트?). Steam에서 '게임 파일 무결성 확인' 뒤 다시 실행하거나 새 패치를 받아 주세요." }
    }
    New-Item -ItemType Directory -Force -Path (Join-Path $bak 'data') | Out-Null
    foreach ($p in $plan) {
        $name = $p[0]; $path = Join-Path $game "data\$name"
        if ($p[1] -eq 'done') { Say "  data\$name : 이미 한글 패치" ; continue }
        $keep = Join-Path $bak "data\$name"
        # 원본일 때만 백업 (예전 패치 위에 덮어쓸 때는 이미 있는 원본 백업을 그대로 둡니다)
        if ($p[1] -eq 'install' -and (-not (Test-Path -LiteralPath $keep) -or (Sha $keep) -ne (Sha $path))) { Copy-Item -LiteralPath $path -Destination $keep -Force }
        Write-Payload $name $path
        Say "  data\$name : 한글 패치 적용 (원본은 $BackupName\data)" 'Green'
    }

    # 1b) RADICAL DREAMERS: data\radicaldreamers.dat 과 RADICALDREAMERS.exe 가 둘 다 이 패치가 아는 원본(또는 이 패치의 것)일
    #     때만. 아니면 RD는 건드리지 않고 넘어갑니다 (크로노 크로스 한국어는 그대로 설치)
    $rd = $false
    if ($Manifest.files.'radicaldreamers.dat' -and $RdSpec) {
        $datPath = Join-Path $game 'data\radicaldreamers.dat'; $datKeep = Join-Path $bak 'data\radicaldreamers.dat'
        $exePath = Join-Path $game 'RADICALDREAMERS.exe'; $exeKeep = Join-Path $bak 'RADICALDREAMERS.exe'
        $rdOrig = @($Manifest.game_originals.'radicaldreamers.dat')
        $datCur = Sha $datPath; $exeCur = Sha $exePath
        $datOk = $datCur -eq $Manifest.files.'radicaldreamers.dat'.sha256 -or $rdOrig -contains $datCur -or
                 ((Test-Path -LiteralPath $datKeep) -and $rdOrig -contains (Sha $datKeep))
        # exe: 원본, 이 패치가 고친 것, 또는 예전 판이 고친 것(보관한 원본에서 다시 고침)
        $exeBase = $null
        if ($exeCur -eq $RdSpec.original_sha256) { $exeBase = $exePath }
        elseif ($exeCur -ne $RdSpec.patched_sha256 -and $state.ContainsKey('rd_exe_patched') -and $exeCur -eq $state['rd_exe_patched'] -and
                (Test-Path -LiteralPath $exeKeep) -and (Sha $exeKeep) -eq $RdSpec.original_sha256) { $exeBase = $exeKeep }
        if ($datOk -and ($exeCur -eq $RdSpec.patched_sha256 -or $exeBase)) {
            if ($datCur -eq $Manifest.files.'radicaldreamers.dat'.sha256) { Say '  data\radicaldreamers.dat : 이미 한글 패치' }
            else {
                if ($rdOrig -contains $datCur -and (-not (Test-Path -LiteralPath $datKeep) -or (Sha $datKeep) -ne $datCur)) { Copy-Item -LiteralPath $datPath -Destination $datKeep -Force }
                Write-Payload 'radicaldreamers.dat' $datPath
                Say "  data\radicaldreamers.dat : RADICAL DREAMERS 대사·글꼴 한국어 (원본은 $BackupName\data)" 'Green'
            }
            if ($exeCur -eq $RdSpec.patched_sha256) { Say '  RADICALDREAMERS.exe : 이미 한글 패치' }
            else {
                $bytes = [IO.File]::ReadAllBytes($exeBase)
                $tmp = "$exePath.tmp"
                if (-not (Patch-RdExe $bytes $RdSpec)) { Fail 'RADICALDREAMERS.exe 를 고치지 못했습니다 (예상한 문자열이 없음)' }
                [IO.File]::WriteAllBytes($tmp, $bytes)
                if ((Sha $tmp) -ne $RdSpec.patched_sha256) { Remove-Item -LiteralPath $tmp -Force; Fail 'RADICALDREAMERS.exe 고친 결과가 예상과 다릅니다' }
                if ($exeBase -eq $exePath) { Copy-Item -LiteralPath $exePath -Destination $exeKeep -Force }
                Move-Item -LiteralPath $tmp -Destination $exePath -Force
                Say "  RADICALDREAMERS.exe : 일본어 슬롯에서 한국어가 나오게 고침, 메뉴 한국어 (원본은 $BackupName)" 'Green'
            }
            $state['rd_exe_patched'] = $RdSpec.patched_sha256
            $rd = $true
        } else {
            Say '  RADICAL DREAMERS : 이 패치가 아는 원본 파일이 아니라 건너뜀 (게임 업데이트?)' 'Yellow'
        }
    }

    # 2) 공식 런처 언어 = 일본어 슬롯
    $langs = @{}
    if ($state.ContainsKey('launcher_language')) { $state['launcher_language'].PSObject.Properties | ForEach-Object { $langs[$_.Name] = $_.Value } }
    foreach ($cfg in Get-LauncherConfigs) {
        $old = Set-LauncherLanguage $cfg.FullName '5'
        if ($null -ne $old -and $old -ne '5' -and -not $langs.ContainsKey($cfg.FullName)) { $langs[$cfg.FullName] = $old; Say "  런처 언어를 일본어 슬롯(한국어)으로 바꿈: $($cfg.Directory.Name)" 'Green' }
        # RADICAL DREAMERS 도 이제 Language 를 읽습니다. 예전 판(0.1.3~0.1.4)이 쓰던 줄은 지웁니다
        if ($rd) {
            foreach ($k in @($RdSpec.legacy_config_keys)) {
                if ($k -and (Set-ConfigKey $cfg.FullName ([string]$k) $null)) { Say "  런처 설정에서 예전 판의 $k 줄 지움: $($cfg.Directory.Name)" 'Green' }
            }
        }
    }
    $state['launcher_language'] = $langs

    # 3) OpenCross
    $exe = Join-Path $game 'opencross.exe'
    if (Test-Path -LiteralPath $exe) {
        $mod = Join-Path $game "mods\$ModName"
        # 패키지의 파일 모두 (lang.dat, font.dat, hd.dat, mod.ini). data_only(radicaldreamers.dat)는 빼고
        foreach ($name in $Manifest.files.PSObject.Properties.Name) {
            if (@($Manifest.data_only) -contains $name) { continue }
            $dest = Join-Path $mod $name
            if (-not (Test-Path -LiteralPath $dest) -or (Sha $dest) -ne $Manifest.files.$name.sha256) { Write-Payload $name $dest }
        }
        Say "  OpenCross 모드: mods\$ModName (안내 이미지, 배경 글씨, 글꼴)" 'Green'
        $ini = Join-Path $game 'opencross.ini'
        $lines = Read-Lines $ini
        if (-not $state.ContainsKey('opencross_language')) { $state['opencross_language'] = Get-IniValue $lines 'Game' 'Language' }
        $lines = Set-IniValue $lines 'Game' 'Language' 'jp'
        $lines = Set-IniValue $lines 'Mods' $ModName '1,all'
        Write-Lines $ini $lines
        Say '  opencross.ini: [Game] Language=jp, [Mods] 모드 켜기' 'Green'
        $cur = Sha $exe
        # 이 패치(예전 판 포함)가 고친 exe면 보관해 둔 원본에서 다시 고칩니다: 새 판에서 늘어난 문자열까지 들어갑니다
        $base = $exe
        if ($state.ContainsKey('exe_patched') -and $cur -eq $state['exe_patched'] -and $state.ContainsKey('exe_backup') -and
            (Test-Path -LiteralPath $state['exe_backup'])) { $base = $state['exe_backup'] }
        $baseSha = Sha $base
        $bytes = [IO.File]::ReadAllBytes($base)
        $res = Patch-OpenCross $bytes $Spec
        $tmp = "$exe.tmp"; [IO.File]::WriteAllBytes($tmp, $bytes)
        $new = Sha $tmp
        if ($new -eq $cur) {
            Remove-Item -LiteralPath $tmp -Force; Say '  opencross.exe : 이미 한글 UI'
        } elseif ($baseSha -eq $Spec.opencross_original_sha256 -and $new -ne $Spec.opencross_patched_sha256) {
            Remove-Item -LiteralPath $tmp -Force; Say '  opencross.exe : 결과가 예상과 달라 건너뜀 (게임 텍스트는 한국어로 나옵니다)' 'Yellow'
        } elseif ($res.hits -eq 0) {
            Remove-Item -LiteralPath $tmp -Force; Say '  opencross.exe : 이 버전에서는 바꿀 문자열을 찾지 못해 건너뜀' 'Yellow'
        } else {
            if ($base -eq $exe) {
                $keep = Join-Path $bak ("opencross_{0}.exe" -f $cur.Substring(0, 8))
                Copy-Item -LiteralPath $exe -Destination $keep -Force
                $state['exe_original'] = $cur; $state['exe_backup'] = $keep
            }
            Move-Item -LiteralPath $tmp -Destination $exe -Force
            $state['exe_patched'] = $new
            $note = ''; if ($res.missing) { $note = " (이 버전에 없는 문자열 $($res.missing)개는 원래대로 남음)" }
            $font = ''; if ($res.edits) { $font = ', 설정 창 한글 글꼴' }
            Say ("  opencross.exe : UI 문자열 {0}곳(설정 창 포함), 이름 입력표 {1}칸 한국어{2}{3}" -f $res.hits, $res.glyphs, $font, $note) 'Green'
        }
        # 영상은 몇 분 걸립니다: 여기까지 한 일을 먼저 적어 둡니다 (도중에 창을 닫아도 제거.bat 이 되돌릴 수 있게)
        $state['version'] = $Manifest.version
        [IO.File]::WriteAllText($statePath, ($state | ConvertTo-Json -Depth 4), $Utf8)
        Install-Movies $game $mod $bak $state
    } else {
        Say '  OpenCross 없음: 공식 실행 파일용 한국어만 적용 (조작 안내 이미지·오프닝/엔딩 자막·배경 글씨는 OpenCross 전용)' 'Yellow'
    }
    $state['version'] = $Manifest.version
    [IO.File]::WriteAllText($statePath, ($state | ConvertTo-Json -Depth 4), $Utf8)
    Say ''
    Say '설치가 끝났습니다.' 'Cyan'
    Say '  - 공식 런처: 언어(Text)가 日本語 로 되어 있으면 한국어로 나옵니다.'
    if ($rd) { Say '  - RADICAL DREAMERS: 런처의 RADICAL DREAMERS 버튼. 크로노 크로스처럼 런처 언어가 日本語 일 때 한국어로 나옵니다 (주인공 이름은 세르쥬로 고정).' }
    if (Test-Path -LiteralPath $exe) {
        if (Test-Path -LiteralPath (Join-Path $game 'XINPUT9_1_0.dll')) { Say '  - OpenCross: Steam에서 플레이 > 런처 맨 위의 OPENCROSS 버튼 (Enter)' }
        else {
            Say '  - OpenCross: opencross.exe 를 실행하면 됩니다.'
            Say '    Steam 플레이 버튼으로 켜려면 OpenCross 릴리스의 XINPUT9_1_0.dll 도 게임 폴더에 넣으세요.' 'Yellow'
            Say '    런처에 OPENCROSS 버튼이 생깁니다. OpenCross 안의 Esc > 갱신(Update) 탭에서도 설치할 수 있습니다.' 'Yellow'
        }
    }
    Say '  - 되돌리기: 제거.bat'
}

# ---------------------------------------------------------------- 제거
function Uninstall-Patch {
    Say "크로노 크로스 RDE 한글 패치 제거" 'Cyan'
    $game = Find-GameDir; Say "게임 폴더: $game"
    Assert-Closed; Assert-Writable (Join-Path $game 'data')
    $bak = Join-Path $game $BackupName
    $statePath = Join-Path $bak 'state.json'
    $state = @{}
    if (Test-Path -LiteralPath $statePath) { (Get-Content -LiteralPath $statePath -Raw -Encoding UTF8 | ConvertFrom-Json).PSObject.Properties | ForEach-Object { $state[$_.Name] = $_.Value } }
    $left = 0
    foreach ($name in 'lang.dat', 'font.dat') {
        $path = Join-Path $game "data\$name"; $keep = Join-Path $bak "data\$name"
        $cur = Sha $path
        if ($Manifest.game_originals.$name -contains $cur) { Say "  data\$name : 이미 원본" ; continue }
        if ((Test-Path -LiteralPath $keep) -and ($Manifest.game_originals.$name -contains (Sha $keep))) {
            Copy-Item -LiteralPath $keep -Destination $path -Force; Say "  data\$name : 원본으로 되돌림" 'Green'
        } else { $left++; Say "  data\$name : 백업이 없습니다. Steam에서 '게임 파일 무결성 확인'으로 되돌려 주세요." 'Yellow' }
    }
    if ($state.ContainsKey('launcher_language')) {
        $state['launcher_language'].PSObject.Properties | ForEach-Object {
            if (Test-Path -LiteralPath $_.Name) { $null = Set-LauncherLanguage $_.Name ([string]$_.Value); Say "  런처 언어 되돌림: $($_.Value)" 'Green' }
        }
    }
    # RADICAL DREAMERS: radicaldreamers.dat, RADICALDREAMERS.exe, 예전 판이 config.ini 에 쓴 줄(RDLangKR)
    $datPath = Join-Path $game 'data\radicaldreamers.dat'; $datKeep = Join-Path $bak 'data\radicaldreamers.dat'
    $rdOrig = @($Manifest.game_originals.'radicaldreamers.dat')
    if ($rdOrig.Count -and (Test-Path -LiteralPath $datPath)) {
        $cur = Sha $datPath
        if ($rdOrig -contains $cur) { }
        elseif ((Test-Path -LiteralPath $datKeep) -and $rdOrig -contains (Sha $datKeep)) {
            Copy-Item -LiteralPath $datKeep -Destination $datPath -Force; Say '  data\radicaldreamers.dat : 원본으로 되돌림' 'Green'
        } elseif ($Manifest.files.'radicaldreamers.dat' -and $cur -eq $Manifest.files.'radicaldreamers.dat'.sha256) {
            $left++; Say "  data\radicaldreamers.dat : 백업이 없습니다. Steam에서 '게임 파일 무결성 확인'으로 되돌려 주세요." 'Yellow'
        }
    }
    $exePath = Join-Path $game 'RADICALDREAMERS.exe'; $exeKeep = Join-Path $bak 'RADICALDREAMERS.exe'
    if ($RdSpec -and (Test-Path -LiteralPath $exePath)) {
        $cur = Sha $exePath
        if ($cur -eq $RdSpec.patched_sha256 -or ($state.ContainsKey('rd_exe_patched') -and $cur -eq $state['rd_exe_patched'])) {
            if ((Test-Path -LiteralPath $exeKeep) -and (Sha $exeKeep) -eq $RdSpec.original_sha256) {
                Copy-Item -LiteralPath $exeKeep -Destination $exePath -Force; Say '  RADICALDREAMERS.exe 원본으로 되돌림' 'Green'
            } else { $left++; Say "  RADICALDREAMERS.exe : 백업이 없습니다. Steam에서 '게임 파일 무결성 확인'으로 되돌려 주세요." 'Yellow' }
        }
    }
    if ($RdSpec) {
        foreach ($cfg in Get-LauncherConfigs) {
            foreach ($k in @($RdSpec.legacy_config_keys)) {
                if ($k -and (Set-ConfigKey $cfg.FullName ([string]$k) $null)) { Say "  런처 설정의 $k 지움: $($cfg.Directory.Name)" 'Green' }
            }
        }
    }
    $mod = Join-Path $game "mods\$ModName"
    if (Test-Path -LiteralPath $mod) { Remove-Item -LiteralPath $mod -Recurse -Force; Say "  OpenCross 모드 삭제: mods\$ModName" 'Green' }
    $ini = Join-Path $game 'opencross.ini'
    if (Test-Path -LiteralPath $ini) {
        $lines = Read-Lines $ini
        $lines = Set-IniValue $lines 'Mods' $ModName $null
        if ($state.ContainsKey('opencross_language') -and (Get-IniValue $lines 'Game' 'Language') -eq 'jp') {
            $lines = Set-IniValue $lines 'Game' 'Language' $state['opencross_language']
        }
        Write-Lines $ini $lines; Say '  opencross.ini 되돌림' 'Green'
    }
    $exe = Join-Path $game 'opencross.exe'
    if ((Test-Path -LiteralPath $exe) -and $state.ContainsKey('exe_patched')) {
        if ((Sha $exe) -eq $state['exe_patched'] -and (Test-Path -LiteralPath $state['exe_backup'])) {
            Copy-Item -LiteralPath $state['exe_backup'] -Destination $exe -Force; Say '  opencross.exe 원본으로 되돌림' 'Green'
        } else { Say '  opencross.exe : 그 사이 업데이트되어 그대로 둠' }
    }
    if ($left -eq 0 -and (Test-Path -LiteralPath $bak)) { Remove-Item -LiteralPath $bak -Recurse -Force }
    Say ''
    Say '제거가 끝났습니다.' 'Cyan'
}

if (-not (Test-Path -LiteralPath (Join-Path $payload 'manifest.json'))) { Fail "payload 폴더가 없습니다: $payload (압축을 모두 푼 뒤 실행해 주세요)" }
$Manifest = Get-Content -LiteralPath (Join-Path $payload 'manifest.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$Spec = Get-Content -LiteralPath (Join-Path $payload 'opencross_patch.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$RdSpec = $null
if (Test-Path -LiteralPath (Join-Path $payload 'rd_exe_patch.json')) { $RdSpec = Get-Content -LiteralPath (Join-Path $payload 'rd_exe_patch.json') -Raw -Encoding UTF8 | ConvertFrom-Json }
try {
    if ($Mode -eq 'install') { Install-Patch } else { Uninstall-Patch }
} catch { Fail $_.Exception.Message }
