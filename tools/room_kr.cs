// room_kr.cs: Korean writing in room backgrounds (RDE HD art, hd.dat map/mapbin/<room>.chip2).
//
// A room's HD background is RDE's chip2: a key table (source tile -> HD tile) and 64x64 BGR555 tiles, composed by the
// room's .bin subfile 7 (OpenCross docs/formats/room.md 1.5, 3.3). One chip2 serves every language, so writing painted
// into a background shows Japanese in all of them. For each sign in tools/room_kr.json this program composes the
// sign's tiles at 4x, finds the paper (bright pixels, holes closed), takes the ink off it by filling from the paper
// around, writes the Korean lines (vertical columns or horizontal lines) in a brush font, and puts the pixels back
// into the same HD tiles of a copy of the chip2 (only signs whose tiles are used once in the room: a shared tile would
// change elsewhere too). OpenCross reads the copy from the mod's hd.dat overlay (build/hd/map/mapbin/<room>.chip2).
// Outlines listed in a sign's `keep` (writing left untranslated, such as a signature nobody can read for sure) are left
// exactly as they are.
//
//   room_kr.exe <game dir> <room_kr.json> <hd out dir> <report dir> [render <room> <out.png> [<chip2>]]
//   (render: the whole room at 4x, from the game's chip2 or the one given, to check a result in place)
//
// Coordinates in the config are HD pixels of the room: 4 x the room's own (tile) coordinates.
using System;
using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Runtime.InteropServices;
using System.Text;
using System.Web.Script.Serialization;

namespace RoomKr
{
    public class Config { public List<Sign> signs { get; set; } }

    public class Sign
    {
        public string room { get; set; }
        public string note { get; set; }
        public int layer { get; set; }
        public List<int> box { get; set; }          // x0, y0, x1, y1: the paper and some wall around it
        public List<List<double>> paper { get; set; }   // the paper's outline (polygon); without it: bright pixels in the box
        public List<List<List<double>>> keep { get; set; }  // outlines (polygons) left exactly as they are: no ink taken off, nothing written
        public int paper_min { get; set; }          // without `paper`: paper = pixels brighter than this (luma), holes closed
        public int ink_max { get; set; }            // ink = paper pixels darker than this (luma), grown by 3 pixels
        public string font { get; set; }
        public string font_file { get; set; }       // a font file (repository path) instead of an installed font
        public string font_source { get; set; }     // where to get font_file when it is missing
        public double size { get; set; }            // em size, HD pixels
        public double weight { get; set; }          // extra stroke width (brush weight), HD pixels
        public List<int> color { get; set; }        // ink R, G, B
        public double tint { get; set; }            // > 0: ink = the paper's own colour x tint (keeps the room's light)
        public double opacity { get; set; }
        public int margin { get; set; }             // least space (HD pixels) between a column and a kept outline or another column (0 = 3)
        public List<Run> columns { get; set; }      // vertical, right to left as listed
        public List<Run> lines { get; set; }        // horizontal
    }

    public class Run
    {
        public string text { get; set; }
        public double x { get; set; }               // column: centre x; line: left x
        public double y { get; set; }               // column: top of the first syllable; line: baseline centre y
        public double pitch { get; set; }           // column: least step from one syllable's top to the next one's
        public double gap { get; set; }             // column: least space between one syllable and the next (0 = 4)
        public double bottom { get; set; }          // column: lowest y its writing may reach (the size shrinks to fit; 0 = no limit)
        public double size { get; set; }            // this run's em size (0 = the sign's)
        public double jitter { get; set; }          // hand-written wobble: up to this many degrees of turn per syllable
    }

    struct Tile { public int X, Y, U, V, Clut, Group, Flags, Z, Layer; }

    static class Room
    {
        public static byte[] Entry(ZipArchive z, string name)
        {
            var e = z.GetEntry(name);
            if (e == null) throw new Exception("missing " + name);
            using (var s = e.Open()) using (var m = new MemoryStream()) { s.CopyTo(m); return m.ToArray(); }
        }

        static byte[] Sszl(byte[] src)
        {
            int len = BitConverter.ToInt32(src, 4);
            var outp = new byte[len];
            var ring = new byte[4096];
            int rp = 1, o = 0;
            long bit = 12 * 8, end = (long)src.Length * 8;
            Func<int, int> bits = n => { int v = 0; for (int k = 0; k < n; k++) { v = (v << 1) | ((src[bit >> 3] >> (7 - (int)(bit & 7))) & 1); bit++; } return v; };
            while (o < len && bit + 9 <= end)
            {
                if (bits(1) == 1) { byte c = (byte)bits(8); outp[o++] = c; ring[rp] = c; rp = (rp + 1) & 4095; }
                else
                {
                    if (bit + 16 > end) break;
                    int pos = bits(12), cnt = bits(4) + 2;
                    for (int k = 0; k < cnt && o < len; k++) { byte c = ring[(pos + k) & 4095]; outp[o++] = c; ring[rp] = c; rp = (rp + 1) & 4095; }
                }
            }
            return outp;
        }

        public static List<Tile> Tiles(byte[] bin)
        {
            int count = BitConverter.ToInt32(bin, 0);
            int a = BitConverter.ToInt32(bin, 4 + 4 * 7), b = 7 + 1 < count ? BitConverter.ToInt32(bin, 8 + 4 * 7) : BitConverter.ToInt32(bin, 4 + 4 * count);
            var sub = new byte[b - a]; Buffer.BlockCopy(bin, a, sub, 0, b - a);
            var asm = Sszl(sub);
            int n = BitConverter.ToInt32(asm, 0);
            var start = new int[n + 1];
            for (int i = 0; i <= n; i++) start[i] = BitConverter.ToInt32(asm, 4 + 4 * i);
            int total = start[n] + 1, p0 = 4 + 4 * (n + 1), layer = 0;
            var tiles = new List<Tile>(total);
            for (int t = 0; t < total && p0 + 12 * t + 12 <= asm.Length; t++)
            {
                while (layer + 1 < n && t >= start[layer + 1]) layer++;
                int p = p0 + 12 * t;
                tiles.Add(new Tile
                {
                    X = BitConverter.ToInt16(asm, p), Y = BitConverter.ToInt16(asm, p + 2), U = BitConverter.ToUInt16(asm, p + 4),
                    V = asm[p + 6], Clut = asm[p + 7], Group = asm[p + 8], Flags = asm[p + 9], Z = BitConverter.ToUInt16(asm, p + 10), Layer = layer
                });
            }
            return tiles;
        }

        public static int Key(Tile t) { return ((t.Clut >> 3) * 16 + (t.V >> 4)) * 128 + (t.U >> 3); }

        public static int HdIndex(byte[] chip, Tile t) { return BitConverter.ToUInt16(chip, 2 * Key(t)); }

        public static int C8(int c5) { return (c5 * 255 + 15) / 31; }
        public static int C5(int c8) { return (c8 * 31 + 127) / 255; }

        // the whole room at 4x (all layers, far first; semi-transparent texels blended by their ABR), for reference
        public static Bitmap Render(List<Tile> tiles, byte[] chip, out int ox, out int oy)
        {
            ox = tiles.Min(t => t.X) * 4; oy = tiles.Min(t => t.Y) * 4;
            int w = tiles.Max(t => t.X) * 4 + 64 - ox, h = tiles.Max(t => t.Y) * 4 + 64 - oy;
            var img = new byte[w * h * 4];
            foreach (var t in tiles.Select((t, i) => new { t, i }).OrderByDescending(q => q.t.Z).ThenByDescending(q => q.t.Layer).ThenBy(q => q.i).Select(q => q.t))
            {
                int idx = HdIndex(chip, t);
                if (idx < 16 || (idx + 1) * 0x2000 > chip.Length) continue;
                bool semi = (t.Flags & 0x80) != 0; int abr = (t.Flags >> 3) & 3;
                for (int y = 0; y < 64; y++)
                    for (int x = 0; x < 64; x++)
                    {
                        int c = BitConverter.ToUInt16(chip, idx * 0x2000 + 2 * (y * 64 + x));
                        if (c == 0) continue;
                        int o = ((t.Y * 4 + y - oy) * w + t.X * 4 + x - ox) * 4;
                        int R = C8(c & 31), G = C8((c >> 5) & 31), B = C8((c >> 10) & 31);
                        if (semi && (c & 0x8000) != 0)
                        {
                            int br = img[o + 2], bg = img[o + 1], bb = img[o];
                            if (abr == 0) { R = (br + R) / 2; G = (bg + G) / 2; B = (bb + B) / 2; }
                            else if (abr == 1) { R = Math.Min(255, br + R); G = Math.Min(255, bg + G); B = Math.Min(255, bb + B); }
                            else if (abr == 2) { R = Math.Max(0, br - R); G = Math.Max(0, bg - G); B = Math.Max(0, bb - B); }
                            else { R = Math.Min(255, br + R / 4); G = Math.Min(255, bg + G / 4); B = Math.Min(255, bb + B / 4); }
                        }
                        img[o] = (byte)B; img[o + 1] = (byte)G; img[o + 2] = (byte)R; img[o + 3] = 255;
                    }
            }
            return Img.Bitmap(img, w, h);
        }
    }

    static class Img
    {
        public static Bitmap Bitmap(byte[] bgra, int w, int h)
        {
            var bmp = new Bitmap(w, h, PixelFormat.Format32bppArgb);
            var bd = bmp.LockBits(new Rectangle(0, 0, w, h), ImageLockMode.WriteOnly, PixelFormat.Format32bppArgb);
            for (int y = 0; y < h; y++) Marshal.Copy(bgra, y * w * 4, bd.Scan0 + y * bd.Stride, w * 4);
            bmp.UnlockBits(bd);
            return bmp;
        }

        public static bool[] Dilate(bool[] m, int w, int h, int r)
        {
            var t = new bool[m.Length]; var o = new bool[m.Length];
            for (int y = 0; y < h; y++)
                for (int x = 0; x < w; x++)
                {
                    bool v = false;
                    for (int k = Math.Max(0, x - r); k <= Math.Min(w - 1, x + r) && !v; k++) v = m[y * w + k];
                    t[y * w + x] = v;
                }
            for (int y = 0; y < h; y++)
                for (int x = 0; x < w; x++)
                {
                    bool v = false;
                    for (int k = Math.Max(0, y - r); k <= Math.Min(h - 1, y + r) && !v; k++) v = t[k * w + x];
                    o[y * w + x] = v;
                }
            return o;
        }

        public static bool[] Erode(bool[] m, int w, int h, int r)
        {
            var inv = m.Select(v => !v).ToArray();
            return Dilate(inv, w, h, r).Select(v => !v).ToArray();
        }

        // coverage (0..1) of text drawn with GDI+ at (dx, dy) on a w x h canvas
        public static float[] Coverage(Action<Graphics> draw, int w, int h)
        {
            using (var bmp = new Bitmap(w, h, PixelFormat.Format32bppArgb))
            {
                using (var g = Graphics.FromImage(bmp))
                {
                    g.Clear(Color.Black);
                    g.SmoothingMode = SmoothingMode.AntiAlias;
                    g.PixelOffsetMode = PixelOffsetMode.HighQuality;
                    draw(g);
                }
                var bd = bmp.LockBits(new Rectangle(0, 0, w, h), ImageLockMode.ReadOnly, PixelFormat.Format32bppArgb);
                var raw = new byte[w * h * 4];
                for (int y = 0; y < h; y++) Marshal.Copy(bd.Scan0 + y * bd.Stride, raw, y * w * 4, w * 4);
                bmp.UnlockBits(bd);
                var c = new float[w * h];
                for (int i = 0; i < w * h; i++) c[i] = raw[i * 4 + 1] / 255f;
                return c;
            }
        }

        public static float[] Blur(float[] a, int w, int h, double sigma)
        {
            int r = Math.Max(1, (int)Math.Ceiling(sigma * 3));
            var k = new float[2 * r + 1]; float s = 0;
            for (int i = -r; i <= r; i++) { k[i + r] = (float)Math.Exp(-i * i / (2 * sigma * sigma)); s += k[i + r]; }
            for (int i = 0; i < k.Length; i++) k[i] /= s;
            var t = new float[w * h]; var o = new float[w * h];
            for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) { float v = 0; for (int j = -r; j <= r; j++) v += a[y * w + Math.Min(w - 1, Math.Max(0, x + j))] * k[j + r]; t[y * w + x] = v; }
            for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) { float v = 0; for (int j = -r; j <= r; j++) v += t[Math.Min(h - 1, Math.Max(0, y + j)) * w + x] * k[j + r]; o[y * w + x] = v; }
            return o;
        }
    }

    static class Program
    {
        static string RepoRoot;
        static readonly System.Drawing.Text.PrivateFontCollection Files = new System.Drawing.Text.PrivateFontCollection();

        static FontFamily Family(Sign s)
        {
            if (string.IsNullOrEmpty(s.font_file)) return new FontFamily(s.font);
            string path = Path.Combine(RepoRoot, s.font_file);
            if (!File.Exists(path)) throw new Exception(path + " is missing" + (string.IsNullOrEmpty(s.font_source) ? "" : " (" + s.font_source + ")"));
            Files.AddFontFile(path);
            // the name is the UI language's (Korean on Korean Windows): match the English one too
            var f = Files.Families.FirstOrDefault(x => x.Name == s.font || x.GetName(0x409) == s.font);
            if (f == null) throw new Exception(s.font_file + " holds no family named " + s.font + " (it has: " + string.Join(", ", Files.Families.Select(x => x.Name)) + ")");
            return f;
        }

        [STAThread]
        static int Main(string[] args)
        {
            try
            {
                string game = args[0];
                var cfg = new JavaScriptSerializer().Deserialize<Config>(File.ReadAllText(args[1], Encoding.UTF8));
                RepoRoot = Path.GetDirectoryName(Path.GetDirectoryName(Path.GetFullPath(args[1])));
                string hdOut = args[2], report = args[3];
                using (var cd = ZipFile.OpenRead(Path.Combine(game, "data", "cdrom.dat")))
                using (var hd = ZipFile.OpenRead(Path.Combine(game, "data", "hd.dat")))
                {
                    if (args.Length > 4 && args[4] == "render")
                    {
                        int ox, oy;
                        var tiles = Room.Tiles(Room.Entry(cd, "map/mapbin/" + args[5] + ".bin"));
                        var chip2 = args.Length > 7 ? File.ReadAllBytes(args[7]) : Room.Entry(hd, "map/mapbin/" + args[5] + ".chip2");
                        using (var b = Room.Render(tiles, chip2, out ox, out oy)) b.Save(args[6], ImageFormat.Png);
                        Console.WriteLine("{0}: HD origin ({1},{2})", args[5], ox, oy);
                        return 0;
                    }
                    Directory.CreateDirectory(Path.Combine(hdOut, "map", "mapbin"));
                    Directory.CreateDirectory(report);
                    // one chip2 per room, all its signs applied
                    foreach (var room in cfg.signs.GroupBy(s => s.room))
                    {
                        var tiles = Room.Tiles(Room.Entry(cd, "map/mapbin/" + room.Key + ".bin"));
                        var chip = Room.Entry(hd, "map/mapbin/" + room.Key + ".chip2");
                        foreach (var sign in room) Apply(sign, tiles, chip, report);
                        string path = Path.Combine(hdOut, "map", "mapbin", room.Key + ".chip2");
                        File.WriteAllBytes(path, chip);
                        Console.WriteLine("-> {0} ({1:F1} MB)", path, chip.Length / 1e6);
                    }
                }
                return 0;
            }
            catch (Exception e) { Console.Error.WriteLine(e); return 1; }
        }

        static void Apply(Sign s, List<Tile> tiles, byte[] chip, string report)
        {
            // the sign's tiles: that layer's tiles meeting the box, each with an HD tile used nowhere else in the room
            var keyUse = tiles.GroupBy(Room.Key).ToDictionary(g => g.Key, g => g.Count());
            var mine = tiles.Where(t => t.Layer == s.layer && t.X * 4 < s.box[2] && t.X * 4 + 64 > s.box[0] && t.Y * 4 < s.box[3] && t.Y * 4 + 64 > s.box[1]).ToList();
            if (mine.Count == 0) throw new Exception(s.room + ": no tiles of layer " + s.layer + " in the box");
            foreach (var t in mine)
            {
                if (keyUse[Room.Key(t)] > 1) throw new Exception(string.Format("{0}: the tile at ({1},{2}) is shared; its HD tile would change elsewhere", s.room, t.X, t.Y));
                int idx = Room.HdIndex(chip, t);
                if (idx < 16) throw new Exception(string.Format("{0}: the tile at ({1},{2}) has no HD tile", s.room, t.X, t.Y));
            }
            int ox = mine.Min(t => t.X) * 4, oy = mine.Min(t => t.Y) * 4;
            int w = mine.Max(t => t.X) * 4 + 64 - ox, h = mine.Max(t => t.Y) * 4 + 64 - oy, n = w * h;
            var R = new float[n]; var G = new float[n]; var B = new float[n];
            var orig = new int[n]; var has = new bool[n];
            foreach (var t in mine)
            {
                int idx = Room.HdIndex(chip, t);
                for (int y = 0; y < 64; y++)
                    for (int x = 0; x < 64; x++)
                    {
                        int c = BitConverter.ToUInt16(chip, idx * 0x2000 + 2 * (y * 64 + x));
                        int i = (t.Y * 4 + y - oy) * w + t.X * 4 + x - ox;
                        orig[i] = c; has[i] = c != 0;
                        R[i] = Room.C8(c & 31); G[i] = Room.C8((c >> 5) & 31); B[i] = Room.C8((c >> 10) & 31);
                    }
            }
            var before = Snapshot(R, G, B, w, h);
            // the paper: bright pixels inside the box, holes (the ink) closed, edges left alone
            var inBox = new bool[n];
            for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) { int hx = ox + x, hy = oy + y; inBox[y * w + x] = hx >= s.box[0] && hx < s.box[2] && hy >= s.box[1] && hy < s.box[3]; }
            var luma = new float[n];
            for (int i = 0; i < n; i++) luma[i] = 0.299f * R[i] + 0.587f * G[i] + 0.114f * B[i];
            bool[] paper;
            if (s.paper != null)
            {
                // the outline given, kept 3 pixels in from its edge
                paper = new bool[n];
                var poly = s.paper.Select(p => new PointF((float)p[0] - ox, (float)p[1] - oy)).ToArray();
                using (var path = new GraphicsPath()) { path.AddPolygon(poly); for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) paper[y * w + x] = path.IsVisible(x + 0.5f, y + 0.5f); }
                paper = Img.Erode(paper, w, h, 3);
            }
            else
            {
                var bright = new bool[n];
                for (int i = 0; i < n; i++) bright[i] = inBox[i] && has[i] && luma[i] > s.paper_min;
                paper = Img.Erode(Img.Erode(Img.Dilate(bright, w, h, 14), w, h, 14), w, h, 3);
            }
            for (int i = 0; i < n; i++) paper[i] &= inBox[i] && has[i];
            // the parts kept as they are (writing that is not translated, such as an unread signature)
            var keep = new bool[n];
            if (s.keep != null)
                foreach (var outline in s.keep)
                    using (var path = new GraphicsPath())
                    {
                        path.AddPolygon(outline.Select(p => new PointF((float)p[0] - ox, (float)p[1] - oy)).ToArray());
                        for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) keep[y * w + x] |= path.IsVisible(x + 0.5f, y + 0.5f);
                    }
            // the ink: paper pixels darker than ink_max and well below the paper around them (0.72 x the 80th
            // percentile of the paper's luma within 24 pixels: the paper is shaded, the ink covers less than half of it),
            // grown over their soft edge; the kept ink stays, and is no source for the fill either
            var ink = new bool[n];
            int inkMax = s.ink_max > 0 ? s.ink_max : 135;
            var win = new List<float>(1024);
            for (int y = 0; y < h; y++)
                for (int x = 0; x < w; x++)
                {
                    int i = y * w + x;
                    if (!paper[i] || luma[i] >= inkMax) continue;
                    win.Clear();
                    for (int yy = Math.Max(0, y - 24); yy <= Math.Min(h - 1, y + 24); yy += 2)
                        for (int xx = Math.Max(0, x - 24); xx <= Math.Min(w - 1, x + 24); xx += 2)
                            if (paper[yy * w + xx]) win.Add(luma[yy * w + xx]);
                    win.Sort();
                    float level = win.Count > 0 ? win[(int)(win.Count * 0.8)] : 255;
                    ink[i] = luma[i] < level * 0.72f;
                }
            var anyInk = Img.Dilate(ink, w, h, 3);
            for (int i = 0; i < n; i++) { anyInk[i] &= paper[i]; ink[i] = anyInk[i] && !keep[i]; }
            // fill the ink from the paper around (harmonic fill, warm-started from the local paper colour)
            var fill = Enumerable.Range(0, n).Where(i => ink[i]).ToArray();
            foreach (int i in fill)
            {
                int x = i % w, y = i / w; double rr = 0, gg = 0, bb = 0; int c = 0;
                for (int yy = Math.Max(0, y - 12); yy <= Math.Min(h - 1, y + 12); yy++)
                    for (int xx = Math.Max(0, x - 12); xx <= Math.Min(w - 1, x + 12); xx++)
                    {
                        int j = yy * w + xx;
                        if (paper[j] && !anyInk[j]) { rr += R[j]; gg += G[j]; bb += B[j]; c++; }
                    }
                if (c > 0) { R[i] = (float)(rr / c); G[i] = (float)(gg / c); B[i] = (float)(bb / c); }
            }
            // each filled pixel averages its four neighbours, leaving out the kept ink next to it
            var near = new int[fill.Length][];
            for (int f = 0; f < fill.Length; f++)
            {
                int i = fill[f], x = i % w, y = i / w;
                if (x == 0 || y == 0 || x == w - 1 || y == h - 1) continue;
                var nb = new[] { i - 1, i + 1, i - w, i + w };
                near[f] = nb.All(j => !(keep[j] && anyInk[j])) ? nb : nb.Where(j => !(keep[j] && anyInk[j])).ToArray();
            }
            for (int it = 0; it < 400; it++)
                for (int f = 0; f < fill.Length; f++)
                {
                    int i = fill[f]; var nb = near[f];
                    if (nb == null || nb.Length == 0) continue;
                    if (nb.Length == 4)
                    {
                        R[i] = (R[nb[0]] + R[nb[1]] + R[nb[2]] + R[nb[3]]) * 0.25f;
                        G[i] = (G[nb[0]] + G[nb[1]] + G[nb[2]] + G[nb[3]]) * 0.25f;
                        B[i] = (B[nb[0]] + B[nb[1]] + B[nb[2]] + B[nb[3]]) * 0.25f;
                        continue;
                    }
                    float sr = 0, sg = 0, sb = 0;
                    foreach (int j in nb) { sr += R[j]; sg += G[j]; sb += B[j]; }
                    R[i] = sr / nb.Length; G[i] = sg / nb.Length; B[i] = sb / nb.Length;
                }
            // the Korean writing: no syllable touches another, a kept outline or the paper's edge. Down a column each
            // syllable starts below the one before (its own height, turned by its wobble, plus the gap); a column that
            // would pass its `bottom` is written smaller; a syllable that would come near a kept outline or another
            // column, or off the paper, moves sideways as little as it can (and the build fails if it cannot).
            var fam = Family(s);
            var shapes = new List<KeyValuePair<GraphicsPath, double>>();   // outline (HD pixels), brush weight
            {
                var rnd = new Random(s.room.GetHashCode() & 0x7FFFFFFF);
                int margin = s.margin > 0 ? s.margin : 3;
                // the pixels a shape inks, as written below (weight, then the blur)
                Func<GraphicsPath, double, bool[]> inked = (p, wt) =>
                    Img.Blur(Img.Coverage(g => { g.TranslateTransform(-ox, -oy); Paint(g, p, wt); }, w, h), w, h, 0.7).Select(v => v > 0.02f).ToArray();
                var others = (bool[])keep.Clone();     // what the next column keeps clear of
                if (s.columns != null)
                    foreach (var col in s.columns)
                    {
                        double em0 = col.size > 0 ? col.size : s.size, em = em0;
                        var turn = new List<double>(); var dx = new List<double>();
                        foreach (char ch in col.text)
                            if (ch != ' ') { turn.Add((rnd.NextDouble() * 2 - 1) * col.jitter); dx.Add((rnd.NextDouble() * 2 - 1) * col.jitter * 0.4); }
                        List<GraphicsPath> glyphs;
                        for (int tries = 0; ; tries++)
                        {
                            glyphs = Column(fam, col, em, em / em0, turn, dx);
                            float end = glyphs.Max(p => p.GetBounds().Bottom);
                            if (col.bottom <= 0 || end <= col.bottom) break;
                            foreach (var p in glyphs) p.Dispose();
                            if (tries == 60) throw new Exception(string.Format("{0}: \"{1}\" does not fit between y {2} and {3}", s.room, col.text, col.y, col.bottom));
                            em *= Math.Max(0.9, Math.Min(0.99, (col.bottom - col.y) / (end - col.y)));
                        }
                        double weight = s.weight * em / s.size;
                        var blocked = Img.Dilate(others, w, h, margin);
                        var colInk = new bool[n];
                        var syllables = col.text.Where(c => c != ' ').ToArray();
                        var moved = new List<string>();
                        for (int q = 0; q < glyphs.Count; q++)
                        {
                            var m = inked(glyphs[q], weight);
                            int shift = Clear(m, blocked, paper, w, h, (int)Math.Ceiling(em * 0.6));
                            if (shift == int.MinValue)
                                throw new Exception(string.Format("{0}: '{1}' of \"{2}\" finds no place clear of the kept outlines, the other columns and the paper's edge", s.room, syllables[q], col.text));
                            if (shift != 0)
                            {
                                using (var t = new Matrix()) { t.Translate(shift, 0); glyphs[q].Transform(t); }
                                moved.Add(string.Format("'{0}' {1:+0;-0} px", syllables[q], shift));
                            }
                            for (int i = 0; i < n; i++) if (m[i]) colInk[i + shift] = true;
                            shapes.Add(new KeyValuePair<GraphicsPath, double>(glyphs[q], weight));
                        }
                        for (int i = 0; i < n; i++) others[i] |= colInk[i];
                        var all = glyphs.Select(p => p.GetBounds()).ToList();
                        Console.WriteLine("  \"{0}\": size {1:F1}{2}, y {3:F0}..{4:F0}{5}", col.text, em, em < em0 ? string.Format(" (not {0:F1}: to end by y {1})", em0, col.bottom) : "",
                            all.Min(b => b.Top), all.Max(b => b.Bottom), moved.Count > 0 ? ", moved aside: " + string.Join(", ", moved) : "");
                    }
                if (s.lines != null)
                    foreach (var line in s.lines)
                    {
                        var p = new GraphicsPath();
                        p.AddString(line.text, fam, (int)FontStyle.Regular, (float)(line.size > 0 ? line.size : s.size), new PointF(0, 0), StringFormat.GenericTypographic);
                        var bnd = p.GetBounds();
                        using (var m = new Matrix()) { m.Translate((float)(line.x - bnd.X), (float)(line.y - bnd.Y - bnd.Height / 2)); p.Transform(m); }
                        var mk = inked(p, s.weight);
                        if (Clear(mk, Img.Dilate(others, w, h, margin), paper, w, h, 0) != 0)
                            throw new Exception(string.Format("{0}: the line \"{1}\" touches a kept outline, a column or the paper's edge", s.room, line.text));
                        for (int i = 0; i < n; i++) others[i] |= mk[i];
                        shapes.Add(new KeyValuePair<GraphicsPath, double>(p, s.weight));
                    }
                var cov = Img.Coverage(g =>
                {
                    g.TranslateTransform(-ox, -oy);
                    foreach (var sh in shapes) Paint(g, sh.Key, sh.Value);
                }, w, h);
                foreach (var sh in shapes) sh.Key.Dispose();
                cov = Img.Blur(cov, w, h, 0.7);
                float op = (float)(s.opacity > 0 ? s.opacity : 0.9), k = (float)s.tint;
                for (int i = 0; i < n; i++)
                {
                    float a = Math.Min(1f, cov[i] * 1.15f) * op;
                    if (a <= 0 || !paper[i] || keep[i]) continue;
                    float ir = k > 0 ? R[i] * k : s.color[0], ig = k > 0 ? G[i] * k : s.color[1], ib = k > 0 ? B[i] * k : s.color[2];
                    R[i] = R[i] * (1 - a) + ir * a; G[i] = G[i] * (1 - a) + ig * a; B[i] = B[i] * (1 - a) + ib * a;
                }
            }
            // back into the HD tiles: changed pixels only, each keeping its texel's STP bit; transparent stays transparent
            int changed = 0;
            foreach (var t in mine)
            {
                int idx = Room.HdIndex(chip, t);
                for (int y = 0; y < 64; y++)
                    for (int x = 0; x < 64; x++)
                    {
                        int i = (t.Y * 4 + y - oy) * w + t.X * 4 + x - ox;
                        int c0 = orig[i];
                        if (c0 == 0) continue;
                        int c = Room.C5(Clamp(R[i])) | (Room.C5(Clamp(G[i])) << 5) | (Room.C5(Clamp(B[i])) << 10) | (c0 & 0x8000);
                        if ((c & 0x7FFF) == 0) c |= 0x0421;   // never the transparent value
                        if (c == c0) continue;
                        chip[idx * 0x2000 + 2 * (y * 64 + x)] = (byte)c;
                        chip[idx * 0x2000 + 2 * (y * 64 + x) + 1] = (byte)(c >> 8);
                        changed++;
                    }
            }
            Console.WriteLine("{0}: {1} tiles, paper {2} px, ink taken off {3} px, kept {4} px, {5} texels changed ({6})",
                s.room, mine.Count, paper.Count(v => v), fill.Length, keep.Count(v => v), changed, s.note);
            using (var after = Snapshot(R, G, B, w, h))
            using (var sheet = new Bitmap(w * 4 + 16, h * 2, PixelFormat.Format24bppRgb))
            using (var g = Graphics.FromImage(sheet))
            {
                g.Clear(Color.FromArgb(30, 30, 30));
                g.InterpolationMode = InterpolationMode.NearestNeighbor;
                g.PixelOffsetMode = PixelOffsetMode.Half;
                g.DrawImage(before, 0, 0, w * 2, h * 2);
                g.DrawImage(after, w * 2 + 16, 0, w * 2, h * 2);
                sheet.Save(Path.Combine(report, "room_" + s.room + ".png"), ImageFormat.Png);
            }
            before.Dispose();
        }

        static int Clamp(float v) { return v < 0 ? 0 : v > 255 ? 255 : (int)(v + 0.5f); }

        // a column's syllables at em size: each turned by its wobble about its centre, centred on the column's x (plus
        // its wobble), its top at least `pitch` below the one before and its own height plus the gap below that one's top
        static List<GraphicsPath> Column(FontFamily fam, Run col, double em, double scale, List<double> turn, List<double> dx)
        {
            var glyphs = new List<GraphicsPath>();
            double top = col.y, pitch = col.pitch * scale, gap = col.gap > 0 ? col.gap : 4;
            int k = 0;
            foreach (char ch in col.text)
            {
                if (ch == ' ') { top += pitch * 0.45; continue; }
                var p = new GraphicsPath();
                p.AddString(ch.ToString(), fam, (int)FontStyle.Regular, (float)em, new PointF(0, 0), StringFormat.GenericTypographic);
                var b = p.GetBounds();
                if (b.Width <= 0 || b.Height <= 0) throw new Exception("the font has no outline for '" + ch + "'");
                using (var m = new Matrix()) { m.Rotate((float)turn[k]); m.Translate(-(b.X + b.Width / 2), -(b.Y + b.Height / 2)); p.Transform(m); }
                var r = p.GetBounds();
                using (var m = new Matrix()) { m.Translate((float)(col.x + dx[k]), (float)(top - r.Y)); p.Transform(m); }
                glyphs.Add(p);
                top += Math.Max(pitch, r.Height + gap);
                k++;
            }
            return glyphs;
        }

        // the least sideways shift (0, +1, -1, +2, ... up to `reach` pixels) that keeps every inked pixel on the paper
        // and off the blocked ones; int.MinValue when there is none
        static int Clear(bool[] inked, bool[] blocked, bool[] paper, int w, int h, int reach)
        {
            var px = new List<int>();
            for (int i = 0; i < inked.Length; i++) if (inked[i]) px.Add(i);
            for (int d = 0; d <= reach; d++)
                foreach (int s in d == 0 ? new[] { 0 } : new[] { d, -d })
                {
                    bool ok = true;
                    foreach (int i in px)
                    {
                        int x = i % w + s;
                        if (x < 0 || x >= w || !paper[i + s] || blocked[i + s]) { ok = false; break; }
                    }
                    if (ok) return s;
                }
            return int.MinValue;
        }

        // a glyph filled, and thickened like a brush stroke by `weight` pixels
        static void Paint(Graphics g, GraphicsPath p, double weight)
        {
            g.FillPath(Brushes.White, p);
            if (weight > 0)
                using (var pen = new Pen(Color.White, (float)weight) { LineJoin = LineJoin.Round, StartCap = LineCap.Round, EndCap = LineCap.Round })
                    g.DrawPath(pen, p);
        }

        static Bitmap Snapshot(float[] R, float[] G, float[] B, int w, int h)
        {
            var px = new byte[w * h * 4];
            for (int i = 0; i < w * h; i++) { px[i * 4] = (byte)Clamp(B[i]); px[i * 4 + 1] = (byte)Clamp(G[i]); px[i * 4 + 2] = (byte)Clamp(R[i]); px[i * 4 + 3] = 255; }
            return Img.Bitmap(px, w, h);
        }
    }
}
