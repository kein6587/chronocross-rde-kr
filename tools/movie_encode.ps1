# Korean opening for OpenCross: build\movie\a01op_jp.mp4 (H.264 + AAC, the shipped movie's length).
# Video: frames 1-249 and 871-2162 of the shipped a01op_jp.bk2, 250-870 from work\movie\kr\k%04d.png (movie_poem.py
# render), joined by a RAD list file and encoded video-only. Sound: the shipped movie's, taken from a straight
# conversion (build\movie_test\a01op_jp.mp4, made here when missing) and muxed in by mp4mux.py.
#   powershell -ExecutionPolicy Bypass -File tools\movie_encode.ps1
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$rad = Join-Path $root 'ext\radvideo\radvideo64.exe'
$orig = Join-Path $root 'work\movie\orig\a01op_jp.bk2'
$kr = Join-Path $root 'work\movie\kr'
$out = Join-Path $root 'build\movie'
$tmp = Join-Path $root 'build\movie_test'
New-Item -ItemType Directory -Force $out, $tmp | Out-Null

function Invoke-Rad([string[]]$a) {
    $p = Start-Process -FilePath $rad -ArgumentList $a -PassThru -Wait -WindowStyle Minimized
    if ($p.ExitCode -ne 0) { throw "radvideo64 $($a -join ' ') -> exit $($p.ExitCode)" }
}

$missing = 250..870 | Where-Object { -not (Test-Path -LiteralPath (Join-Path $kr ('k{0:D4}.png' -f $_))) }
if ($missing) { throw "missing poem frames, e.g. k$('{0:D4}' -f $missing[0]).png (run: python -I tools\movie_poem.py render)" }

$sound = Join-Path $tmp 'a01op_jp.mp4'
if (-not (Test-Path -LiteralPath $sound)) {
    Write-Output 'straight conversion for the sound...'
    Invoke-Rad @('binkconv', "`"$orig`"", "`"$sound`"", '/Overwrite', '/#')
}
$lst = Join-Path $tmp 'a01op_jp_kr.lst'
@("$orig /Include(1-249)", "$kr\k????.png*250-870", "$orig /Include(871-2162)") | Set-Content -LiteralPath $lst -Encoding ascii
$video = Join-Path $tmp 'a01op_jp_video.mp4'
Write-Output 'encoding the video...'
Invoke-Rad @('binkconv', "`"$lst`"", "`"$video`"", '/NoAudio', '/Overwrite', '/#')
python -I (Join-Path $PSScriptRoot 'mp4mux.py') $video $sound (Join-Path $out 'a01op_jp.mp4')
if ($LASTEXITCODE -ne 0) { throw 'mp4mux failed' }
