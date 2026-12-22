# Adds the characters of OpenCross's jamo name entry (the Hangul letters, the special characters: tools\oc_name_kr.py
# writes build\opencross\oc_name_chars.txt) to the Korean font.dat: tools\font_jamo.cs, compiled with the .NET Framework's
# csc.exe. Needs Noto Sans KR on this PC (SIL OFL 1.1) and fonts\neodgm.
#   powershell -ExecutionPolicy Bypass -File tools\font_jamo.ps1                          build\font.dat (tools\cc_font.py) + letters
#   powershell -ExecutionPolicy Bypass -File tools\font_jamo.ps1 -FromPackage <package>   that package's font.dat + letters
#       (its font.dat.krp applied to backup\font.dat: no need to build the fonts again)
#   -> build\font.dat, build\report\font_jamo_preview.png (the letters in the six fonts, with some syllables)
param([string]$FromPackage = '')
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$out = Join-Path $root 'build\font.dat'
$work = Join-Path $root 'build\font_jamo_tmp.dat'
$chars = Join-Path $root 'build\opencross\oc_name_chars.txt'
if (-not (Test-Path -LiteralPath $chars)) { throw 'no build\opencross\oc_name_chars.txt: run python -I tools\oc_name_kr.py first' }
$fw = [Runtime.InteropServices.RuntimeEnvironment]::GetRuntimeDirectory()
$csc = Join-Path $fw 'csc.exe'
New-Item -ItemType Directory -Force -Path (Join-Path $root 'build\tools'), (Join-Path $root 'build\report') | Out-Null

function Build-Tool([string]$name, [string[]]$refs, [string]$platform) {
    $exe = Join-Path $root "build\tools\$name.exe"
    $o = & $csc /nologo /nowarn:0649 /optimize+ "/platform:$platform" "/lib:$(Join-Path $fw 'WPF')" "/out:$exe" @($refs | ForEach-Object { "/r:$_" }) (Join-Path $PSScriptRoot "$name.cs")
    if ($LASTEXITCODE -ne 0) { $o | ForEach-Object { Write-Host $_ }; throw "tools\$name.cs did not compile" }
    return $exe
}

$jamo = Build-Tool 'font_jamo' @('System.Drawing.dll', 'System.IO.Compression.dll', 'PresentationCore.dll', 'WindowsBase.dll', 'System.Xaml.dll') 'x64'
if ($FromPackage) {
    $krp = Join-Path $FromPackage 'payload\font.dat.krp'
    if (-not (Test-Path -LiteralPath $krp)) { throw "no payload\font.dat.krp in $FromPackage" }
    $patch = Build-Tool 'kr_patch' @('System.IO.Compression.dll', 'System.Web.Extensions.dll') 'anycpu'
    & $patch apply $krp (Join-Path $root 'backup\font.dat') $work | Where-Object { $_ -notmatch '^@ ' }
    if ($LASTEXITCODE -ne 0) { throw "kr_patch apply ended with $LASTEXITCODE" }
} else {
    if (-not (Test-Path -LiteralPath $out)) { throw 'no build\font.dat: run tools\cc_font.py, or pass -FromPackage <package folder>' }
    Move-Item -LiteralPath $out -Destination $work -Force
}
try {
    & $jamo $work $out $chars (Join-Path $root 'build\report\font_jamo_preview.png')
    if ($LASTEXITCODE -ne 0) { throw "font_jamo ended with $LASTEXITCODE" }
} catch {
    if (-not $FromPackage) { Move-Item -LiteralPath $work -Destination $out -Force }
    throw
}
Remove-Item -LiteralPath $work -Force
