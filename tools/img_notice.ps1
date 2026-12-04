# Korean versions of the start-up notices: the game's data\ui.dat notice.png and notice2.png, the two Japanese caution
# screens shown before the title in the Japanese slot (OpenCross shows them too) -> build\ui\notice.png, notice2.png
# and build\report\notice_preview.png (the originals beside the Korean ones).
# The Japanese text is painted out (black, as around it) and the Korean drawn where it was: the header word in its
# colour and size (notice.png's warning sign moves with it, the pair centred), the body lines in the same colour, size,
# line pitch and alignment. The lines and their glow stay as they are.
# Font: Noto Sans KR Black and Medium (SIL OFL 1.1, https://fonts.google.com/noto/specimen/Noto+Sans+KR), installed on
# the PC that builds; the package carries only the pictures' new pixels.
#   powershell -ExecutionPolicy Bypass -File tools\img_notice.ps1 [-GameDir <game folder>]
param([string]$GameDir = '')
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing, System.IO.Compression, System.IO.Compression.FileSystem
$root = Split-Path -Parent $PSScriptRoot
$GameName = 'CHRONO CROSS  THE RADICAL DREAMERS EDITION'

# ---------------------------------------------------------------- the Korean text ('_': a space the lines do not break at)
$Head = '주의'
$Notice = @(
    '게임 소프트웨어를 권리자의 허락 없이 인터넷을 통해 전송하거나 배포하는 것은 저작권을 침해하는 불법 행위이며, 민사상·형사상 법적 제재를 받을_수_있습니다.',
    '또한 불법 인터넷 전송인 줄 알면서 내려받는 행위도 사적 이용을 위한 복제로 인정되지 않으며, 불법입니다.',
    '여러분의 이해와 협조를 부탁드립니다.')
$Notice2Sub = '－ 미성년자 여러분께 －'
$Notice2 = @(
    '미리 보호자의 동의를 얻은 뒤 이 게임을 이용해 주세요.',
    '게임 이용 방법(이용 시간 등)은 보호자와 잘 상의해서 정해 주세요.')

# ---------------------------------------------------------------- the originals' layout (1280 x 960)
# header: between the lines (their glow ends at row 213 and starts again at 307); notice.png's sign at x 477-561
# body: notice.png left-aligned from x 100 (up to 1180), Japanese line ink centres 416 + 43.5 per line, 68.5 to the
#       next paragraph; notice2.png centred, the subtitle's centre 440, its lines' 514.5 and 557.5
$HeadRows = 216, 304
$Sign = 477, 561                  # notice.png's warning sign (columns), 18 px before the word
$SignGap = 18
$BodyLeft = 100; $BodyWidth = 1080
$Pitch = 43.5; $ParaStep = 68.5; $FirstCentre = 416.0
$Body = [System.Drawing.Color]::FromArgb(248, 248, 248)
$White = [System.Drawing.Color]::FromArgb(255, 255, 255)
$Red = [System.Drawing.Color]::FromArgb(255, 0, 0)
# Hangul ink height / the Japanese ink height: a little smaller than kanji reads the same size; the header word beside
# the sign smaller still. The header in Noto Sans KR Black (the Japanese one is that heavy), the body in Medium
$HeadScale = 0.92
$BodyScale = 0.95

Add-Type -ReferencedAssemblies System.Drawing @'
using System;
using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.Drawing.Text;
using System.IO;
using System.IO.Compression;
using System.Text;

// an 8-bit RGB PNG read by hand (GDI+ would scale it by its pHYs resolution and may apply its gAMA): the pixels as a
// 24-bit bitmap, the rest kept to write the new pixels back with the same header, chunks and row filters
public class NoticePng {
    public byte[] Ihdr, Filters;
    public int W, H;
    public List<KeyValuePair<string, byte[]>> Before = new List<KeyValuePair<string, byte[]>>(), After = new List<KeyValuePair<string, byte[]>>();
    public Bitmap Bmp;

    static readonly byte[] Sig = { 137, 80, 78, 71, 13, 10, 26, 10 };
    static uint[] crcTable;

    static uint Crc(uint c, byte[] b, int o, int n) {
        if (crcTable == null) {
            var t = new uint[256];
            for (uint i = 0; i < 256; i++) { uint k = i; for (int j = 0; j < 8; j++) k = (k & 1) != 0 ? 0xEDB88320u ^ (k >> 1) : k >> 1; t[i] = k; }
            crcTable = t;
        }
        for (int i = 0; i < n; i++) c = crcTable[(c ^ b[o + i]) & 0xFF] ^ (c >> 8);
        return c;
    }

    static int BE(byte[] b, int p) { return (b[p] << 24) | (b[p + 1] << 16) | (b[p + 2] << 8) | b[p + 3]; }
    static void PutBE(Stream o, uint v) { o.WriteByte((byte)(v >> 24)); o.WriteByte((byte)(v >> 16)); o.WriteByte((byte)(v >> 8)); o.WriteByte((byte)v); }

    static int Paeth(int a, int b, int c) {
        int p = a + b - c, pa = Math.Abs(p - a), pb = Math.Abs(p - b), pc = Math.Abs(p - c);
        return pa <= pb && pa <= pc ? a : pb <= pc ? b : c;
    }

    static int Predict(int ft, byte[] px, int o, int prev, int x) {
        int left = x >= 3 ? px[o + x - 3] : 0, up = prev >= 0 ? px[prev + x] : 0;
        switch (ft) {
            case 0: return 0;
            case 1: return left;
            case 2: return up;
            case 3: return (left + up) >> 1;
            case 4: return Paeth(left, up, prev >= 0 && x >= 3 ? px[prev + x - 3] : 0);
            default: throw new Exception("PNG: filter type " + ft);
        }
    }

    public static NoticePng Load(byte[] f) {
        for (int i = 0; i < 8; i++) if (f[i] != Sig[i]) throw new Exception("not a PNG");
        var img = new NoticePng();
        var idat = new MemoryStream();
        bool seen = false, end = false;
        int p = 8;
        while (!end) {
            int len = BE(f, p);
            string type = Encoding.ASCII.GetString(f, p + 4, 4);
            if ((Crc(0xFFFFFFFFu, f, p + 4, 4 + len) ^ 0xFFFFFFFFu) != (uint)BE(f, p + 8 + len)) throw new Exception("PNG: bad CRC in " + type);
            var data = new byte[len];
            Array.Copy(f, p + 8, data, 0, len);
            p += 12 + len;
            if (type == "IHDR") img.Ihdr = data;
            else if (type == "IDAT") { idat.Write(data, 0, len); seen = true; }
            else if (type == "IEND") end = true;
            else (seen ? img.After : img.Before).Add(new KeyValuePair<string, byte[]>(type, data));
        }
        var h = img.Ihdr;
        img.W = BE(h, 0); img.H = BE(h, 4);
        if (h[8] != 8 || h[9] != 2 || h[10] != 0 || h[11] != 0 || h[12] != 0) throw new Exception("PNG: not 8-bit RGB, non-interlaced");
        int rb = 3 * img.W, stride = rb + 1;
        var raw = new byte[stride * img.H];
        var z = idat.ToArray();
        using (var d = new DeflateStream(new MemoryStream(z, 2, z.Length - 2), CompressionMode.Decompress)) {
            int got = 0, n;
            while (got < raw.Length && (n = d.Read(raw, got, raw.Length - got)) > 0) got += n;
            if (got != raw.Length) throw new Exception("PNG: short image data");
        }
        img.Filters = new byte[img.H];
        var px = new byte[rb * img.H];
        for (int y = 0; y < img.H; y++) {
            int ft = raw[y * stride], o = y * rb, prev = y > 0 ? o - rb : -1;
            img.Filters[y] = (byte)ft;
            for (int x = 0; x < rb; x++) px[o + x] = (byte)(raw[y * stride + 1 + x] + Predict(ft, px, o, prev, x));
        }
        img.Bmp = new Bitmap(img.W, img.H, PixelFormat.Format24bppRgb);
        var bd = img.Bmp.LockBits(new Rectangle(0, 0, img.W, img.H), ImageLockMode.WriteOnly, PixelFormat.Format24bppRgb);
        var row = new byte[bd.Stride];
        for (int y = 0; y < img.H; y++) {
            for (int x = 0; x < img.W; x++) { int s = y * rb + 3 * x; row[3 * x] = px[s + 2]; row[3 * x + 1] = px[s + 1]; row[3 * x + 2] = px[s]; }
            System.Runtime.InteropServices.Marshal.Copy(row, 0, bd.Scan0 + y * bd.Stride, bd.Stride);
        }
        img.Bmp.UnlockBits(bd);
        return img;
    }

    static void Chunk(Stream o, string type, byte[] data) {
        var t = Encoding.ASCII.GetBytes(type);
        PutBE(o, (uint)data.Length);
        o.Write(t, 0, 4);
        o.Write(data, 0, data.Length);
        PutBE(o, Crc(Crc(0xFFFFFFFFu, t, 0, 4), data, 0, data.Length) ^ 0xFFFFFFFFu);
    }

    // b's pixels with this image's header, chunks and row filters
    public byte[] Encode(Bitmap b) {
        if (b.Width != W || b.Height != H) throw new Exception("PNG: size differs");
        int rb = 3 * W, stride = rb + 1;
        var px = new byte[rb * H];
        var bd = b.LockBits(new Rectangle(0, 0, W, H), ImageLockMode.ReadOnly, PixelFormat.Format24bppRgb);
        var row = new byte[bd.Stride];
        for (int y = 0; y < H; y++) {
            System.Runtime.InteropServices.Marshal.Copy(bd.Scan0 + y * bd.Stride, row, 0, bd.Stride);
            for (int x = 0; x < W; x++) { int s = y * rb + 3 * x; px[s] = row[3 * x + 2]; px[s + 1] = row[3 * x + 1]; px[s + 2] = row[3 * x]; }
        }
        b.UnlockBits(bd);
        var f = new byte[stride * H];
        for (int y = 0; y < H; y++) {
            int ft = Filters[y], o = y * rb, prev = y > 0 ? o - rb : -1;
            f[y * stride] = (byte)ft;
            for (int x = 0; x < rb; x++) f[y * stride + 1 + x] = (byte)(px[o + x] - Predict(ft, px, o, prev, x));
        }
        uint a = 1, s2 = 0;
        foreach (byte v in f) { a = (a + v) % 65521; s2 = (s2 + a) % 65521; }
        byte[] z;
        using (var m = new MemoryStream()) {
            m.WriteByte(0x78); m.WriteByte(0x9C);
            using (var d = new DeflateStream(m, CompressionLevel.Optimal, true)) d.Write(f, 0, f.Length);
            PutBE(m, (s2 << 16) | a);
            z = m.ToArray();
        }
        using (var o = new MemoryStream()) {
            o.Write(Sig, 0, 8);
            Chunk(o, "IHDR", Ihdr);
            foreach (var c in Before) Chunk(o, c.Key, c.Value);
            Chunk(o, "IDAT", z);
            foreach (var c in After) Chunk(o, c.Key, c.Value);
            Chunk(o, "IEND", new byte[0]);
            return o.ToArray();
        }
    }
}

public static class NoticeKr {
    static byte[] Bytes(Bitmap b, out int stride) {
        var d = b.LockBits(new Rectangle(0, 0, b.Width, b.Height), ImageLockMode.ReadOnly, PixelFormat.Format24bppRgb);
        stride = d.Stride;
        var buf = new byte[d.Stride * b.Height];
        System.Runtime.InteropServices.Marshal.Copy(d.Scan0, buf, 0, buf.Length);
        b.UnlockBits(d);
        return buf;
    }

    // the brightest channel's maximum in [x0, x1) x [y0, y1)
    public static int Max(Bitmap b, int x0, int y0, int x1, int y1) {
        int stride; var buf = Bytes(b, out stride); int m = 0;
        for (int y = y0; y < y1; y++) for (int x = x0; x < x1; x++) for (int c = 0; c < 3; c++) m = Math.Max(m, buf[y * stride + 3 * x + c]);
        return m;
    }

    // ink rows (first, last) of [x0, x1) x [y0, y1): pixels brighter than 12
    public static int[] Rows(Bitmap b, int x0, int y0, int x1, int y1) {
        int stride; var buf = Bytes(b, out stride); int t = -1, bot = -1;
        for (int y = y0; y < y1; y++) for (int x = x0; x < x1; x++) {
            int i = y * stride + 3 * x;
            if (Math.Max(buf[i], Math.Max(buf[i + 1], buf[i + 2])) > 12) { if (t < 0) t = y; bot = y; break; }
        }
        return new[] { t, bot };
    }

    public static Font MakeFont(string family, float px, bool bold) {
        return new Font(new FontFamily(family), px, bold ? FontStyle.Bold : FontStyle.Regular, GraphicsUnit.Pixel);
    }

    static void Draw(Graphics g, string text, Font f, Color c, float x, float y) {
        g.TextRenderingHint = TextRenderingHint.AntiAlias;
        g.SmoothingMode = SmoothingMode.AntiAlias;
        using (var br = new SolidBrush(c)) g.DrawString(text, f, br, x, y, StringFormat.GenericTypographic);
    }

    // the ink box {l, t, r, b} (r, b exclusive) of text drawn with its layout origin at (0, 0)
    public static int[] Ink(string text, Font f) {
        int pad = (int)Math.Ceiling(f.Size), w = (int)Math.Ceiling(f.Size * (text.Length + 2)) + 2 * pad, h = (int)Math.Ceiling(f.Size * 2.5f) + 2 * pad;
        using (var b = new Bitmap(w, h, PixelFormat.Format24bppRgb)) {
            using (var g = Graphics.FromImage(b)) { g.Clear(Color.Black); Draw(g, text, f, Color.White, pad, pad); }
            int stride; var buf = Bytes(b, out stride);
            int l = int.MaxValue, t = int.MaxValue, r = -1, bot = -1;
            for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) {
                if (buf[y * stride + 3 * x] > 0) { l = Math.Min(l, x); r = Math.Max(r, x); t = Math.Min(t, y); bot = Math.Max(bot, y); }
            }
            if (r < 0) return null;
            return new[] { l - pad, t - pad, r + 1 - pad, bot + 1 - pad };
        }
    }

    // text with its ink's left edge (align 0) or centre (align 1) at x and Hangul's ink centre (refTop/refBottom: the
    // ink rows of a reference syllable) on cy; whole pixels, so the drawing is the one Ink measured
    public static void Put(Bitmap b, string text, Font f, Color c, float x, float cy, int align, int refTop, int refBottom) {
        var ink = Ink(text, f);
        float ox = align == 0 ? x - ink[0] : x - (ink[0] + ink[2]) / 2f;
        float oy = cy - (refTop + refBottom) / 2f;
        using (var g = Graphics.FromImage(b)) Draw(g, text, f, c, (float)Math.Round(ox), (float)Math.Round(oy));
    }

    public static void Fill(Bitmap b, int x0, int y0, int x1, int y1, Color c) {
        using (var g = Graphics.FromImage(b)) using (var br = new SolidBrush(c)) g.FillRectangle(br, x0, y0, x1 - x0, y1 - y0);
    }

    public static void Copy(Bitmap src, Bitmap dst, int x0, int y0, int x1, int y1, int dx) {
        using (var g = Graphics.FromImage(dst)) {
            g.CompositingMode = CompositingMode.SourceCopy;
            g.InterpolationMode = InterpolationMode.NearestNeighbor;
            g.PixelOffsetMode = PixelOffsetMode.Half;
            g.DrawImage(src, new Rectangle(x0 + dx, y0, x1 - x0, y1 - y0), new Rectangle(x0, y0, x1 - x0, y1 - y0), GraphicsUnit.Pixel);
        }
    }
}
'@

function Find-GameDir {
    if ($GameDir) {
        if (Test-Path -LiteralPath (Join-Path $GameDir 'data\ui.dat')) { return (Resolve-Path -LiteralPath $GameDir).Path }
        throw "not the game folder (no data\ui.dat): $GameDir"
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
    foreach ($c in $cands) { if (Test-Path -LiteralPath (Join-Path $c 'data\ui.dat')) { return $c } }
    throw 'game folder not found: pass -GameDir "<game folder>"'
}

$families = @((New-Object System.Drawing.Text.InstalledFontCollection).Families | ForEach-Object { $_.Name })
foreach ($f in 'Noto Sans KR Black', 'Noto Sans KR Medium') {
    if ($families -notcontains $f) { throw "font '$f' is not installed (Noto Sans KR, SIL OFL: https://fonts.google.com/noto/specimen/Noto+Sans+KR)" }
}

function Read-Member([string]$dat, [string]$name) {
    $z = [IO.Compression.ZipFile]::OpenRead($dat)
    try {
        $e = $z.GetEntry($name)
        if (-not $e) { throw "$dat has no $name" }
        $ms = New-Object IO.MemoryStream
        $s = $e.Open(); try { $s.CopyTo($ms) } finally { $s.Dispose() }
        return , $ms.ToArray()
    } finally { $z.Dispose() }
}

# paint rows y0..y1 black; they may hold only text: the original's first and last rows there must already be black
function Clear-Rows($b, $orig, [string]$name, [int]$y0, [int]$y1) {
    foreach ($edge in @(@($y0, ($y0 + 4)), @(($y1 - 3), ($y1 + 1)))) {
        $m = [NoticeKr]::Max($orig, 0, $edge[0], 1280, $edge[1])
        if ($m -gt 3) { throw "${name}: rows $($edge[0])-$($edge[1] - 1) are not black ($m): not the expected picture" }
    }
    [NoticeKr]::Fill($b, 0, $y0, 1280, $y1 + 1, [System.Drawing.Color]::Black)
}

# a font of `family` whose Hangul ink is `inkH` px tall, and that ink's rows for the reference syllable
function Get-SizedFont([string]$family, [bool]$bold, [double]$inkH) {
    $probe = [NoticeKr]::MakeFont($family, 100, $bold)
    $r = [NoticeKr]::Ink('한', $probe); $probe.Dispose()
    $f = [NoticeKr]::MakeFont($family, [float](100 * $inkH / ($r[3] - $r[1])), $bold)
    $r = [NoticeKr]::Ink('한', $f)
    return @{ font = $f; top = $r[1]; bottom = $r[3] }
}

# greedy wrap at spaces (not at '_', drawn as a space) to lines whose ink is at most `width` wide
function Split-Lines([string]$text, $font, [int]$width) {
    $lines = New-Object System.Collections.Generic.List[string]
    $line = ''
    foreach ($w in $text.Split(' ')) {
        $w = $w.Replace('_', ' ')
        $cand = if ($line) { "$line $w" } else { $w }
        $ink = [NoticeKr]::Ink($cand, $font)
        if ($line -and ($ink[2] - $ink[0]) -gt $width) { $lines.Add($line); $line = $w } else { $line = $cand }
    }
    if ($line) { $lines.Add($line) }
    foreach ($l in $lines) {
        $ink = [NoticeKr]::Ink($l, $font)
        if (($ink[2] - $ink[0]) -gt $width) { throw "line too wide: $l" }
    }
    return , $lines
}

# the header word in place of the Japanese one (rows $HeadRows), centred; with notice.png's sign before it
function Set-Header($b, $orig, [System.Drawing.Color]$color, [int]$x0, [int]$x1, [bool]$withSign) {
    $rows = [NoticeKr]::Rows($orig, $x0, $HeadRows[0], $x1 + 1, $HeadRows[1] + 1)
    $inkH = ($rows[1] - $rows[0] + 1) * $HeadScale
    $cy = ($rows[0] + $rows[1]) / 2.0
    Clear-Rows $b $orig 'header' $HeadRows[0] $HeadRows[1]
    $f = Get-SizedFont 'Noto Sans KR Black' $false $inkH
    $ink = [NoticeKr]::Ink($Head, $f.font)
    $wordW = $ink[2] - $ink[0]
    if ($withSign) {
        $signW = $Sign[1] - $Sign[0] + 1
        $left = [Math]::Round(639.5 - ($signW + $SignGap + $wordW) / 2.0)
        [NoticeKr]::Copy($orig, $b, $Sign[0], $HeadRows[0], $Sign[1] + 1, $HeadRows[1] + 1, $left - $Sign[0])
        [NoticeKr]::Put($b, $Head, $f.font, $color, $left + $signW + $SignGap, $cy, 0, $f.top, $f.bottom)
    } else {
        [NoticeKr]::Put($b, $Head, $f.font, $color, 639.5, $cy, 1, $f.top, $f.bottom)
    }
    "  header '{0}': {1:F0} px Hangul ink (Japanese {2} px), centre row {3}" -f $Head, $inkH, ($rows[1] - $rows[0] + 1), $cy
}

$game = Find-GameDir
$ui = Join-Path $game 'data\ui.dat'
Write-Host "ui.dat: $ui"
$outDir = Join-Path $root 'build\ui'
New-Item -ItemType Directory -Force -Path $outDir, (Join-Path $root 'build\report') | Out-Null
$jpLineInk = 32    # the Japanese body lines' ink height (31-33 px)
$bodyFont = Get-SizedFont 'Noto Sans KR Medium' $false ($jpLineInk * $BodyScale)
$results = @()

# notice.png: warning sign + red header; three left-aligned paragraphs
$png = [NoticePng]::Load((Read-Member $ui 'notice.png'))
$orig = $png.Bmp
$b = $orig.Clone([System.Drawing.Rectangle]::new(0, 0, $orig.Width, $orig.Height), $orig.PixelFormat)
Write-Host 'notice.png'
Set-Header $b $orig $Red 580 771 $true
Clear-Rows $b $orig 'notice.png body' 392 711
$cy = $FirstCentre
$n = 0
foreach ($p in $Notice) {
    if ($n -gt 0) { $cy += $ParaStep - $Pitch }
    foreach ($l in (Split-Lines $p $bodyFont.font $BodyWidth)) {
        [NoticeKr]::Put($b, $l, $bodyFont.font, $Body, $BodyLeft, $cy, 0, $bodyFont.top, $bodyFont.bottom)
        $cy += $Pitch
        $n++
    }
}
"  body: {0} lines, the last centred on row {1}" -f $n, ($cy - $Pitch)
$results += , @('notice.png', $orig, $b, $png)

# notice2.png: white header; centred subtitle and two lines
$png2 = [NoticePng]::Load((Read-Member $ui 'notice2.png'))
$orig2 = $png2.Bmp
$b2 = $orig2.Clone([System.Drawing.Rectangle]::new(0, 0, $orig2.Width, $orig2.Height), $orig2.PixelFormat)
Write-Host 'notice2.png'
Set-Header $b2 $orig2 $White 543 734 $false
Clear-Rows $b2 $orig2 'notice2.png body' 418 581
[NoticeKr]::Put($b2, $Notice2Sub, $bodyFont.font, $White, 639.5, 440, 1, $bodyFont.top, $bodyFont.bottom)
$k = 0
foreach ($l in $Notice2) {
    $ink = [NoticeKr]::Ink($l, $bodyFont.font)
    if (($ink[2] - $ink[0]) -gt 1180) { throw "notice2.png: line too wide: $l" }
    [NoticeKr]::Put($b2, $l, $bodyFont.font, $Body, 639.5, (514.5 + 43 * $k), 1, $bodyFont.top, $bodyFont.bottom)
    $k++
}
$results += , @('notice2.png', $orig2, $b2, $png2)

foreach ($r in $results) {
    $dst = Join-Path $outDir $r[0]
    [IO.File]::WriteAllBytes($dst, $r[3].Encode($r[2]))
    Write-Host "wrote $dst"
}
# preview: originals left, Korean right, half size
$sheet = New-Object System.Drawing.Bitmap 1290, 970, ([System.Drawing.Imaging.PixelFormat]::Format24bppRgb)
$g = [System.Drawing.Graphics]::FromImage($sheet)
$g.Clear([System.Drawing.Color]::FromArgb(40, 40, 48))
$g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
for ($i = 0; $i -lt $results.Count; $i++) {
    $g.DrawImage($results[$i][1], 0, $i * 490, 640, 480)
    $g.DrawImage($results[$i][2], 650, $i * 490, 640, 480)
}
$g.Dispose()
$pv = Join-Path $root 'build\report\notice_preview.png'
$sheet.Save($pv, [System.Drawing.Imaging.ImageFormat]::Png); $sheet.Dispose()
Write-Host "preview $pv"
foreach ($r in $results) { $r[1].Dispose(); $r[2].Dispose() }
