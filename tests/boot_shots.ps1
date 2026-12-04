# Quiet OpenCross check of the boot screens (the start-up notices of the mod's ui.dat, then the logo), which a route
# never shows: OpenCross skips them for [Debug] Script runs and for [Debug] Screenshot. OpenCross starts with OC_QUIET=1
# (the window stays behind every other window, takes no focus and plays no sound) and no route; every -Every ms its
# window's content is copied with PrintWindow (the window is not brought forward), then OpenCross is closed after
# -Seconds. Frames that differ from the one before: build\octest\boot\boot_<ms>.png; the log: build\octest\boot\boot.log.
# Saves go to build\octest\boot\saves. [Debug] ScriptMods=1 keeps the mods on in a --config run (checked with
# OpenCross v0.8.2; the log line "mods: 1 active mod(s)" says the mod was on).
#   powershell -ExecutionPolicy Bypass -File tests\boot_shots.ps1 [-GameDir <game folder>] [-TestExe <opencross.exe>]
param([string]$GameDir = 'C:\Program Files (x86)\Steam\steamapps\common\CHRONO CROSS  THE RADICAL DREAMERS EDITION',
      [string]$TestExe = '', [int]$Seconds = 22, [int]$Every = 400)
$ErrorActionPreference = 'Stop'
Add-Type -ReferencedAssemblies System.Drawing @'
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
public static class BootGrab {
    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
    [DllImport("user32.dll")] static extern bool PrintWindow(IntPtr hwnd, IntPtr hdc, uint flags);
    [DllImport("user32.dll")] static extern bool GetClientRect(IntPtr hwnd, out RECT r);
    // the client area's content (PW_CLIENTONLY | PW_RENDERFULLCONTENT); null when the window has none yet
    public static Bitmap Client(IntPtr hwnd) {
        RECT r; if (!GetClientRect(hwnd, out r)) return null;
        int w = r.Right - r.Left, h = r.Bottom - r.Top;
        if (w <= 0 || h <= 0) return null;
        var b = new Bitmap(w, h, PixelFormat.Format32bppArgb);
        using (var g = Graphics.FromImage(b)) {
            IntPtr dc = g.GetHdc();
            bool ok = PrintWindow(hwnd, dc, 3);
            g.ReleaseHdc(dc);
            if (!ok) { b.Dispose(); return null; }
        }
        return b;
    }
}
'@
$root = Split-Path -Parent $PSScriptRoot
$exe = Join-Path $GameDir 'opencross.exe'
if ($TestExe) { $exe = (Resolve-Path -LiteralPath $TestExe).Path }
if (-not (Test-Path -LiteralPath $exe)) { throw "opencross.exe not found: $exe" }
if (Get-Process -Name opencross -ErrorAction SilentlyContinue) { throw 'OpenCross is running: close it first' }
$out = Join-Path $root 'build\octest\boot'
# OpenCross opens no path with non-ASCII letters from its ini (tests\run_route.ps1): run in an ASCII folder then
$run = $out
if ($out -match '[^\x00-\x7F]') { $run = Join-Path ([IO.Path]::GetTempPath()) 'chronocross-kr-octest\boot' }
foreach ($d in @($out, $run)) { if (Test-Path -LiteralPath $d) { Remove-Item -LiteralPath $d -Recurse -Force } }
New-Item -ItemType Directory -Force -Path $out, (Join-Path $run 'saves') | Out-Null
$ini = Join-Path $run 'boot.ini'
$text = @(
    '[Debug]', 'Seed=1', 'ScriptMods=1',
    '[Video]', 'VSync=0', 'WindowMode=windowed', 'Width=1280', 'Height=960',
    '[Game]', 'Language=jp',
    '[Paths]', "SaveDir=$(Join-Path $run 'saves')", "GameDir=$GameDir",
    '[Mods]', 'ChronoCrossKorean=1,all')
[IO.File]::WriteAllLines($ini, [string[]]$text, (New-Object Text.UTF8Encoding($false)))

$env:OC_QUIET = '1'
try { $p = Start-Process -FilePath $exe -ArgumentList '--config', "`"$ini`"" -WorkingDirectory $run -PassThru }
finally { Remove-Item Env:OC_QUIET -ErrorAction SilentlyContinue }
$t0 = Get-Date
$md5 = [Security.Cryptography.MD5]::Create()
$prev = ''; $kept = 0; $seen = 0
try {
    while (((Get-Date) - $t0).TotalSeconds -lt $Seconds -and -not $p.HasExited) {
        $p.Refresh()
        if ($p.MainWindowHandle -ne [IntPtr]::Zero) {
            $b = [BootGrab]::Client($p.MainWindowHandle)
            if ($b) {
                $seen++
                $ms = New-Object IO.MemoryStream
                $b.Save($ms, [System.Drawing.Imaging.ImageFormat]::Png)
                $hash = [BitConverter]::ToString($md5.ComputeHash($ms.ToArray()))
                if ($hash -ne $prev) {
                    [IO.File]::WriteAllBytes((Join-Path $out ('boot_{0:D5}.png' -f [int]((Get-Date) - $t0).TotalMilliseconds)), $ms.ToArray())
                    $kept++; $prev = $hash
                }
                $b.Dispose(); $ms.Dispose()
            }
        }
        Start-Sleep -Milliseconds $Every
    }
} finally {
    if (-not $p.HasExited) { $p.Kill(); $p.WaitForExit(10000) | Out-Null }
}
if ($run -ne $out) { Copy-Item -LiteralPath (Join-Path $run 'boot.log') -Destination $out -Force -ErrorAction SilentlyContinue }
"$seen frames copied, $kept kept (each differs from the one before): $out"
Get-Content -LiteralPath (Join-Path $out 'boot.log') -ErrorAction SilentlyContinue |
    Select-String -Pattern "active mod|archive: ui|boot:|\[E\]" | ForEach-Object { $_.Line }
