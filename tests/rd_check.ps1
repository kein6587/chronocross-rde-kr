# RADICAL DREAMERS screen check: starts RADICALDREAMERS.exe directly (no launcher), presses keys and takes screenshots.
# RD reads keys only from real keyboard input while its window is in front (posted messages are ignored), so the steps
# bring the game window to the front for their duration and give the focus back afterwards.
#   powershell -ExecutionPolicy Bypass -File tests\rd_check.ps1 start [-Dat <radicaldreamers.dat>] [-Exe <RADICALDREAMERS.exe>]
#   powershell -ExecutionPolicy Bypass -File tests\rd_check.ps1 steps "wait:3;key:enter;key:down*2;shot:menu"
#   powershell -ExecutionPolicy Bypass -File tests\rd_check.ps1 stop
# start: keeps copies of the launcher settings (config.ini) and of save.dat (both Chrono Cross memory cards and, once
#   RD has run, RD's save: RD adds an rd_save.dat entry to this ZIP when it closes); -Dat / -Exe put a test build in
#   the game folder first (the files there are copied to build\rdtest\ and put back by stop).
#   The launcher starts RD (RD started directly restarts itself through Steam, which opens the launcher): start opens
#   the launcher if needed and picks RADICAL DREAMERS (third button, below OPENCROSS and CHRONO CROSS).
# steps: wait:<seconds>  key:<name>[*count]  hold:<name>*<ms>  shot:<name> (build\rdtest\shots\<name>.png)
# stop: closes RD and the launcher, puts back config.ini, save.dat and the files -Dat / -Exe replaced.
param([Parameter(Mandatory = $true, Position = 0)][ValidateSet('start', 'steps', 'stop')][string]$Mode,
      [Parameter(Position = 1)][string]$Steps = '',
      [string]$Dat = '', [string]$Exe = '',
      [string]$GameDir = 'C:\Program Files (x86)\Steam\steamapps\common\CHRONO CROSS  THE RADICAL DREAMERS EDITION')

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$out = Join-Path $root 'build\rdtest'
$shots = Join-Path $out 'shots'
$statePath = Join-Path $out 'state.json'
New-Item -ItemType Directory -Force -Path $shots | Out-Null

Add-Type -AssemblyName System.Drawing
Add-Type @'
using System;
using System.Runtime.InteropServices;
public static class RdWin {
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int L, T, R, B; }
  [StructLayout(LayoutKind.Sequential)] public struct POINT { public int X, Y; }
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int cmd);
  [DllImport("user32.dll")] public static extern bool IsIconic(IntPtr h);
  [DllImport("user32.dll")] public static extern bool IsWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("kernel32.dll")] public static extern uint GetCurrentThreadId();
  [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint a, uint b, bool attach);
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte scan, uint flags, UIntPtr extra);
  [DllImport("user32.dll")] public static extern uint MapVirtualKey(uint code, uint type);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr h, ref POINT p);
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);

  public static bool Front(IntPtr h) {
    if (IsIconic(h)) ShowWindow(h, 9);   // SW_RESTORE
    IntPtr fg = GetForegroundWindow();
    if (fg == h) return true;
    uint pid, me = GetCurrentThreadId(), other = GetWindowThreadProcessId(fg, out pid);
    bool att = other != 0 && other != me && AttachThreadInput(me, other, true);
    BringWindowToTop(h); SetForegroundWindow(h);
    if (att) AttachThreadInput(me, other, false);
    return GetForegroundWindow() == h;
  }

  public static void Key(byte vk, int holdMs) {
    byte sc = (byte)MapVirtualKey(vk, 0);
    uint ext = (vk >= 0x21 && vk <= 0x28) ? 1u : 0u;   // arrows, page keys: extended
    keybd_event(vk, sc, ext, UIntPtr.Zero);
    System.Threading.Thread.Sleep(holdMs);
    keybd_event(vk, sc, ext | 2u, UIntPtr.Zero);
  }
}
'@

$Keys = @{ up = 0x26; down = 0x28; left = 0x25; right = 0x27; enter = 0x0D; esc = 0x1B; space = 0x20; backspace = 0x08; tab = 0x09
           f = 0x46; i = 0x49; h = 0x48; j = 0x4A; x = 0x58; z = 0x5A; a = 0x41; s = 0x53; d = 0x44; w = 0x57; r = 0x52; q = 0x51; e = 0x45
           f1 = 0x70; f2 = 0x71 }

function Get-RdWindow {
    foreach ($n in 'RADICALDREAMERS', 'CHRONOCROSS_LAUNCHER') {
        $p = Get-Process -Name $n -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowHandle -ne 0 } | Select-Object -First 1
        if ($p) { return $p.MainWindowHandle }
    }
    return [IntPtr]::Zero
}

function Get-LauncherConfig {
    $docs = [Environment]::GetFolderPath('MyDocuments')
    $base = Join-Path $docs 'My Games'
    if (-not (Test-Path -LiteralPath $base)) { return @() }
    return @(Get-ChildItem -LiteralPath $base -Directory | Where-Object { $_.Name -like 'CHRONO CROSS*RADICAL DREAMERS*' } |
             ForEach-Object { Get-ChildItem -LiteralPath $_.FullName -Recurse -Filter config.ini -File })
}

function Save-Shot([IntPtr]$h, [string]$name) {
    $wr = New-Object RdWin+RECT; [void][RdWin]::GetWindowRect($h, [ref]$wr)
    $cr = New-Object RdWin+RECT; [void][RdWin]::GetClientRect($h, [ref]$cr)
    $pt = New-Object RdWin+POINT; [void][RdWin]::ClientToScreen($h, [ref]$pt)
    $w = $cr.R - $cr.L; $hgt = $cr.B - $cr.T
    if ($w -le 0 -or $hgt -le 0) { Write-Host "  shot $name skipped (no client area)"; return }
    $bmp = New-Object System.Drawing.Bitmap $w, $hgt
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    if ([RdWin]::GetForegroundWindow() -eq $h) {
        # the game in front: its pixels from the screen (PrintWindow gives a blank image for RD's D3D window)
        $g.CopyFromScreen($pt.X, $pt.Y, 0, 0, (New-Object System.Drawing.Size $w, $hgt))
    } else {
        $full = New-Object System.Drawing.Bitmap ($wr.R - $wr.L), ($wr.B - $wr.T)
        $g2 = [System.Drawing.Graphics]::FromImage($full)
        $hdc = $g2.GetHdc(); [void][RdWin]::PrintWindow($h, $hdc, 2); $g2.ReleaseHdc($hdc); $g2.Dispose()   # PW_RENDERFULLCONTENT
        $g.DrawImage($full, -($pt.X - $wr.L), -($pt.Y - $wr.T)); $full.Dispose()
        Write-Host '  (the game was not in front: PrintWindow, may be blank)'
    }
    $g.Dispose()
    $path = Join-Path $shots "$name.png"
    $bmp.Save($path, [System.Drawing.Imaging.ImageFormat]::Png); $bmp.Dispose()
    Write-Host "  shot -> $path"
}

function Get-Window([string]$name) {
    $p = Get-Process -Name $name -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowHandle -ne 0 } | Select-Object -First 1
    if ($p) { return $p.MainWindowHandle }
    return [IntPtr]::Zero
}

function Wait-Window([string]$name, [int]$seconds) {
    for ($k = 0; $k -lt 2 * $seconds; $k++) { $h = Get-Window $name; if ($h -ne [IntPtr]::Zero) { return $h }; Start-Sleep -Milliseconds 500 }
    return [IntPtr]::Zero
}

if ($Mode -eq 'start') {
    if (Get-Process -Name RADICALDREAMERS -ErrorAction SilentlyContinue) { throw 'RADICALDREAMERS is already running (stop first)' }
    if (Test-Path -LiteralPath $statePath) { throw 'an earlier check was not stopped (run stop first)' }
    if (-not (Get-Process -Name steam -ErrorAction SilentlyContinue)) { throw 'Steam is not running' }
    $state = [ordered]@{ configs = @(); files = @() }
    $n = 0
    foreach ($cfg in Get-LauncherConfig) {
        $keep = Join-Path $out ("config_{0}.ini" -f $n)
        Copy-Item -LiteralPath $cfg.FullName -Destination $keep -Force
        $state.configs += , @($cfg.FullName, $keep)
        $save = Join-Path $cfg.Directory.FullName 'save.dat'
        if (Test-Path -LiteralPath $save) {
            $keep = Join-Path $out ("save_{0}.dat" -f $n)
            Copy-Item -LiteralPath $save -Destination $keep -Force
            $state.files += , @($save, $keep)
        }
        $n++
    }
    foreach ($pair in @(@($Dat, 'data\radicaldreamers.dat'), @($Exe, 'RADICALDREAMERS.exe'))) {
        if (-not $pair[0]) { continue }
        $dest = Join-Path $GameDir $pair[1]
        $keep = Join-Path $out ('orig_' + (Split-Path -Leaf $pair[1]))
        Copy-Item -LiteralPath $dest -Destination $keep -Force
        Copy-Item -LiteralPath $pair[0] -Destination $dest -Force
        $state.files += , @($dest, $keep)
        Write-Host "  test file: $($pair[1]) <- $($pair[0])"
    }
    [IO.File]::WriteAllText($statePath, (ConvertTo-Json -InputObject $state -Depth 5), (New-Object Text.UTF8Encoding($false)))
    $l = Get-Window 'CHRONOCROSS_LAUNCHER'
    if ($l -eq [IntPtr]::Zero) {
        Start-Process 'steam://rungameid/1133760'
        $l = Wait-Window 'CHRONOCROSS_LAUNCHER' 60
        if ($l -eq [IntPtr]::Zero) { throw 'the launcher did not open' }
        Start-Sleep -Seconds 4
    }
    $prev = [RdWin]::GetForegroundWindow()
    [void][RdWin]::Front($l); Start-Sleep -Milliseconds 500
    $downs = 2; if (-not (Test-Path -LiteralPath (Join-Path $GameDir 'XINPUT9_1_0.dll'))) { $downs = 1 }   # no OPENCROSS button
    for ($k = 0; $k -lt $downs; $k++) { [void][RdWin]::Front($l); [RdWin]::Key(0x28, 90); Start-Sleep -Milliseconds 300 }
    [void][RdWin]::Front($l); [RdWin]::Key(0x0D, 90)
    $h = Wait-Window 'RADICALDREAMERS' 30
    if ($h -eq [IntPtr]::Zero) { throw 'RADICALDREAMERS did not start (is RADICAL DREAMERS the third launcher button?)' }
    if ($prev -ne [IntPtr]::Zero -and [RdWin]::IsWindow($prev)) { [void][RdWin]::Front($prev) }
    Write-Host 'started RADICALDREAMERS from the launcher'
    return
}

if ($Mode -eq 'steps') {
    $h = Get-RdWindow
    if ($h -eq [IntPtr]::Zero) { throw 'RADICALDREAMERS is not running' }
    $prev = [RdWin]::GetForegroundWindow()
    try {
        if (-not [RdWin]::Front($h)) { Start-Sleep -Milliseconds 300; if (-not [RdWin]::Front($h)) { Write-Host '  (could not bring the game to the front)' } }
        Start-Sleep -Milliseconds 300
        foreach ($step in $Steps.Split(';')) {
            $s = $step.Trim(); if (-not $s) { continue }
            $op, $val = $s.Split(':', 2)
            switch ($op) {
                'wait' { Start-Sleep -Milliseconds ([int]([double]$val * 1000)) }
                'key' {
                    $count = 1; if ($val -match '^(.+)\*(\d+)$') { $val = $Matches[1]; $count = [int]$Matches[2] }
                    for ($k = 0; $k -lt $count; $k++) { [void][RdWin]::Front($h); [RdWin]::Key([byte]$Keys[$val], 90); Start-Sleep -Milliseconds 250 }
                }
                'hold' { $name, $ms = $val.Split('*'); [void][RdWin]::Front($h); [RdWin]::Key([byte]$Keys[$name], [int]$ms) }
                'shot' { [void][RdWin]::Front($h); Start-Sleep -Milliseconds 150; Save-Shot $h $val }
                default { throw "unknown step: $s" }
            }
        }
    } finally {
        if ($prev -ne [IntPtr]::Zero -and $prev -ne $h -and [RdWin]::IsWindow($prev)) { [void][RdWin]::Front($prev) }
    }
    return
}

if ($Mode -eq 'stop') {
    # RD first (it writes its save into save.dat as it closes, then shows the launcher again), then the launcher
    foreach ($n in 'RADICALDREAMERS', 'CHRONOCROSS_LAUNCHER') {
        Get-Process -Name $n -ErrorAction SilentlyContinue | ForEach-Object { $_.CloseMainWindow() | Out-Null }
        for ($k = 0; $k -lt 20 -and (Get-Process -Name $n -ErrorAction SilentlyContinue); $k++) { Start-Sleep -Milliseconds 500 }
        Get-Process -Name $n -ErrorAction SilentlyContinue | Stop-Process -Force
    }
    Start-Sleep -Milliseconds 500
    if (Test-Path -LiteralPath $statePath) {
        $state = Get-Content -LiteralPath $statePath -Raw -Encoding UTF8 | ConvertFrom-Json
        foreach ($c in @($state.configs) + @($state.files)) {
            if (-not $c) { continue }
            if ((Get-FileHash -LiteralPath $c[0]).Hash -ne (Get-FileHash -LiteralPath $c[1]).Hash) { Copy-Item -LiteralPath $c[1] -Destination $c[0] -Force; Write-Host "  put back: $($c[0])" }
        }
        Remove-Item -LiteralPath $statePath -Force
    }
    Write-Host 'stopped'
}
