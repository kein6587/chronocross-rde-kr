// font_jamo.cs: the characters of OpenCross's jamo name entry (tools\oc_name_kr.py), added to the Japanese spritefonts of
// a font.dat that already has the Hangul syllables (tools\cc_font.py).
//
//   font_jamo.exe <font.dat> <out font.dat> <characters.txt> [<preview.png>]     adds what each font lacks
//   font_jamo.exe <font.dat> - <characters.txt> <preview.png>                    only the preview
//
// Added to large/small _font_kb, _kt, _ik: the 51 compatibility jamo U+3131..3163 (a letter alone), the 27 finals
// U+11A8..11C2 (a final's cell on the name entry), drawn as the font draws them in a syllable, at the bottom: the
// strokes of '으' + final under its ㅡ; and the other characters of <characters.txt> (build\opencross\oc_name_chars.txt:
// the special characters; the game's _ik, a menu font, lacks 64 of them).
//
// Layers (B4G4R4A4, as cc_font.py): R = body, G = body + outline, B = A = G and G shifted right-down (shadow). Size and
// place come from the font's own '한': the new font's '한' lands on it, body on body, the same outline and shadow.
//   large fonts  Noto Sans KR (SIL OFL 1.1; installed on this PC), the weight whose ㅣ stroke is closest to the font's
//   small fonts  Neo둥근모 (SIL OFL 1.1, fonts\neodgm): its 16 px pixels, as many texture pixels each as '한' gives; a
//                character it lacks is Noto Sans KR's, turned into such pixels
//
// .NET Framework 4.5 or later, C# 5 (csc.exe); no download, no other tool.
using System;
using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.Drawing.Text;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading.Tasks;

namespace FontJamo
{
    static class Zip
    {
        public class Member { public string Name; public byte[] Raw; public uint Crc; public long Size; public int Method; public byte[] Data; }

        public static List<Member> Read(string path)
        {
            var b = File.ReadAllBytes(path);
            int e = b.Length - 22;
            while (e >= 0 && BitConverter.ToUInt32(b, e) != 0x06054B50) e--;
            if (e < 0) throw new Exception("not a ZIP archive: " + path);
            int n = BitConverter.ToUInt16(b, e + 10), p = (int)BitConverter.ToUInt32(b, e + 16);
            var o = new List<Member>();
            for (int i = 0; i < n; i++)
            {
                int method = BitConverter.ToUInt16(b, p + 10), nl = BitConverter.ToUInt16(b, p + 28);
                int xl = BitConverter.ToUInt16(b, p + 30), cl = BitConverter.ToUInt16(b, p + 32);
                int csize = (int)BitConverter.ToUInt32(b, p + 20), at = (int)BitConverter.ToUInt32(b, p + 42);
                var m = new Member { Name = Encoding.UTF8.GetString(b, p + 46, nl), Crc = BitConverter.ToUInt32(b, p + 16), Size = BitConverter.ToUInt32(b, p + 24), Method = method };
                int d = at + 30 + BitConverter.ToUInt16(b, at + 26) + BitConverter.ToUInt16(b, at + 28);
                m.Raw = new byte[csize];
                Buffer.BlockCopy(b, d, m.Raw, 0, csize);
                o.Add(m);
                p += 46 + nl + xl + cl;
            }
            return o;
        }

        public static byte[] Unpack(Member m)
        {
            if (m.Method == 0) return m.Raw;
            var o = new byte[m.Size];
            using (var ds = new DeflateStream(new MemoryStream(m.Raw), CompressionMode.Decompress))
            {
                int at = 0, r;
                while (at < o.Length && (r = ds.Read(o, at, o.Length - at)) > 0) at += r;
                if (at != o.Length) throw new Exception(m.Name + ": short data");
            }
            return o;
        }

        static readonly uint[] table = Enumerable.Range(0, 256).Select(i => { uint c = (uint)i; for (int k = 0; k < 8; k++) c = (c & 1) != 0 ? 0xEDB88320u ^ (c >> 1) : c >> 1; return c; }).ToArray();
        public static uint CrcOf(byte[] d) { uint c = ~0u; foreach (var x in d) c = table[(c ^ x) & 0xFF] ^ (c >> 8); return ~c; }

        public static Member Pack(string name, byte[] data)
        {
            var ms = new MemoryStream();
            using (var ds = new DeflateStream(ms, CompressionLevel.Optimal, true)) ds.Write(data, 0, data.Length);
            return new Member { Name = name, Raw = ms.ToArray(), Crc = CrcOf(data), Size = data.Length, Method = 8 };
        }

        public static void Write(string path, List<Member> ms)
        {
            using (var f = new BinaryWriter(File.Create(path)))
            {
                var at = new List<uint>();
                foreach (var m in ms)
                {
                    at.Add((uint)f.BaseStream.Position);
                    var n = Encoding.UTF8.GetBytes(m.Name);
                    f.Write(0x04034B50u); f.Write((ushort)20); f.Write((ushort)0); f.Write((ushort)m.Method); f.Write(0x00210000u);
                    f.Write(m.Crc); f.Write((uint)m.Raw.Length); f.Write((uint)m.Size); f.Write((ushort)n.Length); f.Write((ushort)0);
                    f.Write(n); f.Write(m.Raw);
                }
                uint dir = (uint)f.BaseStream.Position;
                for (int i = 0; i < ms.Count; i++)
                {
                    var m = ms[i]; var n = Encoding.UTF8.GetBytes(m.Name);
                    f.Write(0x02014B50u); f.Write((ushort)20); f.Write((ushort)20); f.Write((ushort)0); f.Write((ushort)m.Method); f.Write(0x00210000u);
                    f.Write(m.Crc); f.Write((uint)m.Raw.Length); f.Write((uint)m.Size); f.Write((ushort)n.Length); f.Write((ushort)0); f.Write((ushort)0);
                    f.Write((ushort)0); f.Write((ushort)0); f.Write(0u); f.Write(at[i]); f.Write(n);
                }
                uint size = (uint)f.BaseStream.Position - dir;
                f.Write(0x06054B50u); f.Write((ushort)0); f.Write((ushort)0); f.Write((ushort)ms.Count); f.Write((ushort)ms.Count); f.Write(size); f.Write(dir); f.Write((ushort)0);
            }
        }
    }

    // DXTKfont: glyph table (code, box, x/y offset, advance), line spacing, default, texture
    class Sprite
    {
        public class Glyph { public int Code, L, T, R, B; public float X, Y, Adv; }
        public List<Glyph> Glyphs = new List<Glyph>();
        public Dictionary<int, Glyph> By = new Dictionary<int, Glyph>();
        public float Line; public uint Default; public int W, H;
        public byte[] Src; public int Px;

        public Sprite(byte[] b)
        {
            if (Encoding.ASCII.GetString(b, 0, 8) != "DXTKfont") throw new Exception("not a DXTKfont");
            int n = BitConverter.ToInt32(b, 8), p = 12;
            for (int i = 0; i < n; i++, p += 32)
            {
                var g = new Glyph { Code = BitConverter.ToInt32(b, p), L = BitConverter.ToInt32(b, p + 4), T = BitConverter.ToInt32(b, p + 8), R = BitConverter.ToInt32(b, p + 12), B = BitConverter.ToInt32(b, p + 16),
                                    X = BitConverter.ToSingle(b, p + 20), Y = BitConverter.ToSingle(b, p + 24), Adv = BitConverter.ToSingle(b, p + 28) };
                Glyphs.Add(g); By[g.Code] = g;
            }
            Line = BitConverter.ToSingle(b, p); Default = BitConverter.ToUInt32(b, p + 4);
            W = BitConverter.ToInt32(b, p + 8); H = BitConverter.ToInt32(b, p + 12);
            if (BitConverter.ToInt32(b, p + 16) != 115 || BitConverter.ToInt32(b, p + 20) != W * 2 || BitConverter.ToInt32(b, p + 24) != H) throw new Exception("not a B4G4R4A4 atlas");
            Src = b; Px = p + 28;
        }

        // layers of one glyph, 0..1: [A, R, G, B][y, x]
        public float[][,] Layers(Glyph g)
        {
            int w = g.R - g.L, h = g.B - g.T;
            var o = Enumerable.Range(0, 4).Select(_ => new float[h, w]).ToArray();
            for (int y = 0; y < h; y++)
                for (int x = 0; x < w; x++)
                {
                    int v = BitConverter.ToUInt16(Src, Px + 2 * ((g.T + y) * W + g.L + x));
                    for (int k = 0; k < 4; k++) o[k][y, x] = (v >> (12 - 4 * k) & 15) / 15f;
                }
            return o;
        }

        // the font with new tiles in rows under the atlas
        public byte[] With(List<Tile> tiles)
        {
            var place = new List<Point>();
            int x = 1, y = H + 1, row = 0;
            foreach (var t in tiles)
            {
                if (x + t.W + 1 > W) { x = 1; y += row + 2; row = 0; }
                place.Add(new Point(x, y));
                x += t.W + 2; row = Math.Max(row, t.H);
            }
            int h2 = tiles.Count > 0 ? y + row + 1 : H;
            if (h2 > 16384) throw new Exception("atlas too tall: " + h2);
            var all = Glyphs.ToList();
            for (int i = 0; i < tiles.Count; i++)
            {
                var t = tiles[i];
                all.Add(new Glyph { Code = t.Code, L = place[i].X, T = place[i].Y, R = place[i].X + t.W, B = place[i].Y + t.H, X = t.X, Y = t.Y, Adv = t.Adv });
            }
            all.Sort((a, b) => a.Code.CompareTo(b.Code));
            var o = new byte[12 + 32 * all.Count + 28 + 2L * W * h2];
            Encoding.ASCII.GetBytes("DXTKfont").CopyTo(o, 0);
            BitConverter.GetBytes(all.Count).CopyTo(o, 8);
            int p = 12;
            foreach (var g in all)
            {
                int k = 0;
                foreach (var v in new[] { g.Code, g.L, g.T, g.R, g.B }) BitConverter.GetBytes(v).CopyTo(o, p + 4 * k++);
                foreach (var v in new[] { g.X, g.Y, g.Adv }) BitConverter.GetBytes(v).CopyTo(o, p + 4 * k++);
                p += 32;
            }
            BitConverter.GetBytes(Line).CopyTo(o, p); BitConverter.GetBytes(Default).CopyTo(o, p + 4);
            foreach (var v in new[] { W, h2, 115, W * 2, h2 }.Select((v, i) => new { v, i })) BitConverter.GetBytes(v.v).CopyTo(o, p + 8 + 4 * v.i);
            p += 28;
            Buffer.BlockCopy(Src, Px, o, p, 2 * W * H);
            for (int i = 0; i < tiles.Count; i++)
                for (int yy = 0; yy < tiles[i].H; yy++)
                    Buffer.BlockCopy(tiles[i].Data, 2 * yy * tiles[i].W, o, p + 2 * ((place[i].Y + yy) * W + place[i].X), 2 * tiles[i].W);
            return o;
        }
    }

    // a rendered glyph: B4G4R4A4 texels, pen offsets, advance
    class Tile { public int Code, W, H; public byte[] Data; public float X, Y, Adv; public float[,] A, R, G; }

    // body box, outline and shadow widths, full advance: from the font's own '한' and U+3000 (cc_font.measure)
    class Style
    {
        public RectangleF Body; public int Outline, Shadow; public float Advance, Stem;

        static int[] Box(float[,] m)
        {
            int h = m.GetLength(0), w = m.GetLength(1), l = w, t = h, r = -1, b = -1;
            for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) if (m[y, x] >= 0.5f) { l = Math.Min(l, x); r = Math.Max(r, x); t = Math.Min(t, y); b = Math.Max(b, y); }
            return new[] { l, t, r + 1, b + 1 };
        }

        public Style(Sprite s)
        {
            var g = s.By[0xD55C];                                            // 한
            var ly = s.Layers(g);
            int[] rb = Box(ly[1]), gb = Box(ly[2]), bb = Box(ly[3]);
            Outline = (int)Math.Round(((rb[0] - gb[0]) + (rb[1] - gb[1]) + (gb[2] - rb[2]) + (gb[3] - rb[3])) / 4.0);
            Shadow = (int)Math.Round(((bb[2] - gb[2]) + (bb[3] - gb[3])) / 2.0);
            Body = RectangleF.FromLTRB(g.X + rb[0], g.Y + rb[1], g.X + rb[2], g.Y + rb[3]);
            Advance = g.X + (g.R - g.L) + g.Adv;                             // the cell every syllable advances
            // the ㅣ stroke of 이: the widest run of body in its middle rows
            var i = s.Layers(s.By[0xC774])[1];
            int h = i.GetLength(0), w = i.GetLength(1);
            var runs = new List<int>();
            for (int y = h * 4 / 10; y < h * 6 / 10; y++)
            {
                int best = 0, run = 0;
                for (int x = w / 2; x < w; x++) { run = i[y, x] >= 0.5f ? run + 1 : 0; best = Math.Max(best, run); }
                runs.Add(best);
            }
            runs.Sort();
            Stem = runs[runs.Count / 2];
        }
    }

    static class Draw
    {
        const int SS = 4;                                                    // supersampling

        // a string's outline at an em size, its layout origin at (0, 0)
        public static GraphicsPath Path(FontFamily f, FontStyle st, float em, string s)
        {
            var p = new GraphicsPath(FillMode.Winding);
            using (var fmt = (StringFormat)StringFormat.GenericTypographic.Clone())
                p.AddString(s, f, (int)st, em, new PointF(0, 0), fmt);
            return p;
        }

        // the strokes of a syllable below its ㅡ
        public static GraphicsPath Below(GraphicsPath p)
        {
            var subs = new List<GraphicsPath>();
            using (var it = new GraphicsPathIterator(p))
                for (int i = 0; i < it.SubpathCount; i++) { var s = new GraphicsPath(p.FillMode); bool closed; it.NextSubpath(s, out closed); subs.Add(s); }
            var all = p.GetBounds();
            // ㅡ: the widest figure that is flat (its height under a fifth of the syllable's)
            var eu = subs.Where(s => s.GetBounds().Height < all.Height * 0.25f).OrderByDescending(s => s.GetBounds().Width).First().GetBounds();
            var o = new GraphicsPath(p.FillMode);
            foreach (var s in subs) if (s.GetBounds().Top > eu.Top + eu.Height * 0.5f) o.AddPath(s, false);
            if (o.PointCount == 0) throw new Exception("no final under ㅡ");
            return o;
        }

        // coverage of a filled path (and of its outline of width `stroke` on each side), pen space from (-pad, -pad)
        public static float[,] Fill(GraphicsPath path, float stroke, int w, int h, float ox, float oy)
        {
            var o = new float[h, w];
            using (var bmp = new Bitmap(w * SS, h * SS, PixelFormat.Format32bppRgb))
            {
                using (var g = Graphics.FromImage(bmp))
                {
                    g.Clear(Color.Black);
                    g.SmoothingMode = SmoothingMode.AntiAlias; g.PixelOffsetMode = PixelOffsetMode.Half;
                    g.ScaleTransform(SS, SS); g.TranslateTransform(ox, oy);
                    g.FillPath(Brushes.White, path);
                    if (stroke > 0) using (var pen = new Pen(Color.White, stroke * 2) { LineJoin = LineJoin.Round }) g.DrawPath(pen, path);
                }
                var d = bmp.LockBits(new Rectangle(0, 0, bmp.Width, bmp.Height), ImageLockMode.ReadOnly, PixelFormat.Format32bppRgb);
                var row = new byte[d.Stride];
                for (int y = 0; y < h * SS; y++)
                {
                    Marshal.Copy(IntPtr.Add(d.Scan0, y * d.Stride), row, 0, d.Stride);
                    for (int x = 0; x < w * SS; x++) o[y / SS, x / SS] += row[4 * x] / 255f;
                }
                bmp.UnlockBits(d);
            }
            for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) o[y, x] /= SS * SS;
            return o;
        }

        public static float[,] Max(float[,] a, float[,] b)
        {
            int h = a.GetLength(0), w = a.GetLength(1); var o = new float[h, w];
            for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) o[y, x] = Math.Max(a[y, x], b[y, x]);
            return o;
        }

        public static float[,] Shift(float[,] a, int s)
        {
            int h = a.GetLength(0), w = a.GetLength(1); var o = new float[h, w];
            for (int y = s; y < h; y++) for (int x = s; x < w; x++) o[y, x] = a[y - s, x - s];
            return o;
        }

        public static Tile Make(int code, float[,] r, float[,] g, int shadow, float ox, float oy, float advance)
        {
            var b = Max(g, Shift(g, shadow));
            int h = r.GetLength(0), w = r.GetLength(1), l = w, t = h, rr = -1, bb = -1;
            for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) if (b[y, x] > 1f / 30) { l = Math.Min(l, x); rr = Math.Max(rr, x); t = Math.Min(t, y); bb = Math.Max(bb, y); }
            l = Math.Max(0, l - 1); t = Math.Max(0, t - 1); rr = Math.Min(w - 1, rr + 1); bb = Math.Min(h - 1, bb + 1);
            var tl = new Tile { Code = code, W = rr - l + 1, H = bb - t + 1, X = l - ox, Y = t - oy };
            tl.Adv = advance - tl.X - tl.W;
            tl.Data = new byte[2 * tl.W * tl.H];
            tl.A = new float[tl.H, tl.W]; tl.R = new float[tl.H, tl.W]; tl.G = new float[tl.H, tl.W];
            Func<float, int> q = v => Math.Max(0, Math.Min(15, (int)Math.Round(v * 15)));
            for (int y = 0; y < tl.H; y++)
                for (int x = 0; x < tl.W; x++)
                {
                    float vb = b[t + y, l + x], vr = r[t + y, l + x], vg = g[t + y, l + x];
                    int v = q(vb) << 12 | q(vr) << 8 | q(vg) << 4 | q(vb);
                    tl.Data[2 * (y * tl.W + x)] = (byte)v; tl.Data[2 * (y * tl.W + x) + 1] = (byte)(v >> 8);
                    tl.A[y, x] = vb; tl.R[y, x] = vr; tl.G[y, x] = vg;
                }
            return tl;
        }
    }

    static class Program
    {
        static int[] Extra = new int[0];                                      // <characters.txt>, without the letters
        static IEnumerable<int> Codes() { return Enumerable.Range(0x3131, 51).Concat(Enumerable.Range(0x11A8, 27)).Concat(Extra); }

        static bool IsFinal(int code) { return code >= 0x11A8 && code <= 0x11C2; }

        // the text of a code in the drawing font, and whether only its final's strokes are drawn
        static string TextOf(int code, out bool final)
        {
            final = IsFinal(code);
            return final ? ((char)(0xC73C + code - 0x11A7)).ToString() : ((char)code).ToString();   // 으 + the final
        }

        static List<Tile> Large(Sprite s, Style st, FontFamily fam, FontStyle fs, float em, float dx, float dy)
        {
            int pad = 40, w = (int)st.Body.Right + 2 * pad + 40, h = (int)st.Body.Bottom + 2 * pad + 60;
            var o = new List<Tile>();
            foreach (int code in Codes())
            {
                if (s.By.ContainsKey(code)) continue;
                bool final; var text = TextOf(code, out final);
                using (var full = Draw.Path(fam, fs, em, text))
                using (var p = final ? Draw.Below(full) : (GraphicsPath)full.Clone())
                {
                    using (var m = new Matrix(1, 0, 0, 1, dx, dy)) p.Transform(m);
                    var r = Draw.Fill(p, 0, w, h, pad, pad);
                    var g = Draw.Max(r, Draw.Fill(p, st.Outline, w, h, pad, pad));
                    o.Add(Draw.Make(code, r, g, st.Shadow, pad, pad, st.Advance));
                }
            }
            return o;
        }

        // the font at its 16 px design size: pixel (x, y) is ink when its centre is inside the outline
        static bool[,] Pixels(FontFamily f, string text, bool final)
        {
            var o = new bool[40, 40];
            using (var full = Draw.Path(f, FontStyle.Regular, 16, text))
            using (var p = final ? Draw.Below(full) : (GraphicsPath)full.Clone())
                for (int y = 0; y < 40; y++) for (int x = 0; x < 40; x++) o[y, x] = p.IsVisible(x - 11.5f, y - 11.5f);
            return o;
        }

        static int[] PixBox(bool[,] p)
        {
            int l = 40, t = 40, r = -1, b = -1;
            for (int y = 0; y < 40; y++) for (int x = 0; x < 40; x++) if (p[y, x]) { l = Math.Min(l, x); r = Math.Max(r, x); t = Math.Min(t, y); b = Math.Max(b, y); }
            return new[] { l, t, r + 1, b + 1 };
        }

        // a character the pixel font lacks: the outline font at the size and place of the pixel font's '한', a pixel is ink
        // when enough of it is covered (a third: Noto's outlines are thinner than a pixel at this size)
        static bool[,] PixelsOf(FontFamily outline, int[] han, string text)
        {
            float em = EmFor(outline, FontStyle.Regular, han[3] - han[1]);
            RectangleF b; using (var h = Draw.Path(outline, FontStyle.Regular, em, "한")) b = h.GetBounds();
            var o = new bool[40, 40];
            using (var p = Draw.Path(outline, FontStyle.Regular, em, text))
            {
                var c = Draw.Fill(p, 0, 40, 40, (han[0] + han[2]) / 2f - (b.Left + b.Width / 2), (han[1] + han[3]) / 2f - (b.Top + b.Height / 2));
                for (int y = 0; y < 40; y++) for (int x = 0; x < 40; x++) o[y, x] = c[y, x] >= 0.3f;
            }
            return o;
        }

        static List<Tile> Small(Sprite s, Style st, FontFamily fam, ICollection<int> has, FontFamily outline)
        {
            var han = PixBox(Pixels(fam, "한", false));
            float k = st.Body.Height / (han[3] - han[1]);
            float ox = st.Body.Left + st.Body.Width / 2 - (han[0] + han[2]) / 2f * k, oy = st.Body.Top + st.Body.Height / 2 - (han[1] + han[3]) / 2f * k;
            int pad = 60, sh = Math.Max(1, (int)Math.Round(k)), w = (int)(40 * k) + 2 * pad, h = w;
            var o = new List<Tile>();
            foreach (int code in Codes())
            {
                if (s.By.ContainsKey(code)) continue;
                bool final; var text = TextOf(code, out final);
                var px = final || has.Contains(code) ? Pixels(fam, text, final) : PixelsOf(outline, han, text);
                var r = new float[h, w]; var g = new float[h, w];
                for (int y = 0; y < h; y++)
                    for (int x = 0; x < w; x++)
                    {
                        int sx = (int)Math.Floor((x - pad) / k), sy = (int)Math.Floor((y - pad) / k);
                        bool ink = sx >= 0 && sy >= 0 && sx < 40 && sy < 40 && px[sy, sx], near = false;
                        for (int j = -1; j <= 1 && !near; j++) for (int i = -1; i <= 1; i++) { int a = sx + i, b = sy + j; if (a >= 0 && b >= 0 && a < 40 && b < 40 && px[b, a]) near = true; }
                        r[y, x] = ink ? 1 : 0; g[y, x] = near ? 1 : 0;
                    }
                o.Add(Draw.Make(code, r, g, sh, pad - (float)Math.Round(ox), pad - (float)Math.Round(oy), st.Advance));
            }
            return o;
        }

        static float StemOf(FontFamily f, FontStyle fs, float em)
        {
            using (var p = Draw.Path(f, fs, em, "이"))
            {
                var b = p.GetBounds();
                var m = Draw.Fill(p, 0, (int)b.Right + 20, (int)b.Bottom + 20, 0, 0);
                var runs = new List<int>();
                for (int y = (int)(b.Top + b.Height * 0.4f); y < b.Top + b.Height * 0.6f; y++)
                {
                    int best = 0, run = 0;
                    for (int x = (int)(b.Left + b.Width / 2); x < m.GetLength(1); x++) { run = m[y, x] >= 0.5f ? run + 1 : 0; best = Math.Max(best, run); }
                    runs.Add(best);
                }
                runs.Sort();
                return runs[runs.Count / 2];
            }
        }

        static float EmFor(FontFamily f, FontStyle fs, float height)
        {
            float lo = 4, hi = 300;
            for (int i = 0; i < 30; i++)
            {
                float mid = (lo + hi) / 2;
                using (var p = Draw.Path(f, fs, mid, "한")) if (p.GetBounds().Height < height) lo = mid; else hi = mid;
            }
            return (lo + hi) / 2;
        }

        [STAThread]
        static int Main(string[] a)
        {
            Console.OutputEncoding = new UTF8Encoding(false);
            try { return Run(a); }
            catch (Exception e) { for (; e != null; e = e.InnerException) Console.WriteLine("!! {0}: {1}\n{2}", e.GetType().Name, e.Message, e.StackTrace); return 1; }
        }

        static int Run(string[] a)
        {
            if (a.Length < 3) { Console.WriteLine("font_jamo.exe <font.dat> <out font.dat | -> <characters.txt> [<preview.png>]"); return 2; }
            Extra = File.ReadAllText(a[2], Encoding.UTF8).Select(c => (int)c).Where(c => c > 0x20 && c != 0xFEFF && !(c >= 0x3131 && c <= 0x3163) && !(c >= 0x11A8 && c <= 0x11C2) && !(c >= 0xAC00 && c <= 0xD7A3)).Distinct().ToArray();
            var root = System.IO.Path.GetDirectoryName(System.IO.Path.GetDirectoryName(System.IO.Path.GetDirectoryName(System.Reflection.Assembly.GetExecutingAssembly().Location)));
            var priv = new PrivateFontCollection();
            priv.AddFontFile(System.IO.Path.Combine(root, "fonts", "neodgm", "neodgm.ttf"));
            var neo = priv.Families[0];
            // the characters of each drawing font (GDI+ would silently take a missing one from another font)
            Func<string, ICollection<int>> cmap = f => new HashSet<int>(new System.Windows.Media.GlyphTypeface(new Uri(f)).CharacterToGlyphMap.Keys);
            var neoHas = cmap(System.IO.Path.Combine(root, "fonts", "neodgm", "neodgm.ttf"));
            var notoFile = System.IO.Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Fonts), "NotoSansKR-VF.ttf");
            if (File.Exists(notoFile)) { var lack = Extra.Except(cmap(notoFile)).ToArray(); if (lack.Length > 0) throw new Exception("Noto Sans KR lacks " + string.Join(" ", lack.Select(c => c.ToString("X4")))); }
            var noto = new[] { Tuple.Create("Noto Sans KR Medium", FontStyle.Regular), Tuple.Create("Noto Sans KR", FontStyle.Bold), Tuple.Create("Noto Sans KR Black", FontStyle.Regular) };
            var members = Zip.Read(a[0]);
            var names = members.Where(m => System.Text.RegularExpressions.Regex.IsMatch(m.Name, "^(large|small)_font_(kb|kt|ik)_70\\.spritefont$")).Select(m => m.Name).ToList();
            var made = new Dictionary<string, Tuple<Sprite, List<Tile>, string>>();
            // GDI+ objects one thread at a time per font family; the packing below runs in parallel
            foreach (var n in names)
            {
                var s = new Sprite(Zip.Unpack(members.First(m => m.Name == n)));
                var st = new Style(s);
                string how; List<Tile> tiles;
                if (n.StartsWith("large"))
                {
                    Tuple<string, FontStyle> best = null; float bestD = 1e9f, em = 0; string stems = "";
                    foreach (var c in noto)
                        using (var f = new FontFamily(c.Item1))
                        {
                            float e = EmFor(f, c.Item2, st.Body.Height), d = StemOf(f, c.Item2, e);
                            stems += string.Format(" {0}{1}={2}", c.Item1.Replace("Noto Sans KR", "").Trim(), c.Item2 == FontStyle.Bold ? "Bold" : "", d);
                            if (Math.Abs(d - st.Stem) < bestD) { bestD = Math.Abs(d - st.Stem); best = c; em = e; }
                        }
                    using (var f = new FontFamily(best.Item1))
                    {
                        RectangleF b; using (var p = Draw.Path(f, best.Item2, em, "한")) b = p.GetBounds();
                        float dx = st.Body.Left + st.Body.Width / 2 - (b.Left + b.Width / 2), dy = st.Body.Top + st.Body.Height / 2 - (b.Top + b.Height / 2);
                        tiles = Large(s, st, f, best.Item2, em, dx, dy);
                    }
                    how = string.Format("{0} {1} em {2:0.0} (stroke {3}, candidates{4})", best.Item1, best.Item2, em, st.Stem, stems);
                }
                else
                {
                    using (var f = new FontFamily("Noto Sans KR Medium")) tiles = Small(s, st, neo, neoHas, f);
                    how = string.Format("Neo둥근모, {0} from Noto Sans KR Medium", tiles.Count(t => !IsFinal(t.Code) && !neoHas.Contains(t.Code)));
                }
                Console.WriteLine("{0,-28} +{1} characters, outline {2}, shadow {3}, advance {4:0.0} | {5}", n, tiles.Count, st.Outline, st.Shadow, st.Advance, how);
                made[n] = Tuple.Create(s, tiles, how);
            }
            if (a.Length > 3) Preview(a[3], made, names);
            if (a[1] == "-") return 0;
            var packed = new Zip.Member[members.Count];
            // three at a time: a large atlas is 250 MB unpacked
            Parallel.For(0, members.Count, new ParallelOptions { MaxDegreeOfParallelism = 3 }, i =>
            {
                Tuple<Sprite, List<Tile>, string> f;
                packed[i] = made.TryGetValue(members[i].Name, out f) ? Zip.Pack(members[i].Name, f.Item1.With(f.Item2)) : members[i];
            });
            Zip.Write(a[1], packed.ToList());
            Console.WriteLine("-> {0} ({1} bytes)", a[1], new FileInfo(a[1]).Length);
            return 0;
        }

        // the jamo page and a name in each font, as the screen shows them (white body, dark outline, black shadow)
        static void Preview(string path, Dictionary<string, Tuple<Sprite, List<Tile>, string>> made, List<string> names)
        {
            string[] rows = { "ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅ", "ㅆㅇㅈㅉㅊㅋㅌㅍㅎ", "ㅏㅐㅑㅒㅓㅔㅕㅖㅗㅘ", "ㅙㅚㅛㅜㅝㅟㅠㅡㅢㅣ",
                              string.Concat(Enumerable.Range(0x11A8, 10).Select(c => (char)c)), string.Concat(Enumerable.Range(0x11B2, 10).Select(c => (char)c)),
                              string.Concat(Enumerable.Range(0x11BC, 7).Select(c => (char)c)), "세르주가각닭" };
            rows = rows.Concat(Enumerable.Range(0, (Extra.Length + 9) / 10).Select(r => string.Concat(Extra.Skip(10 * r).Take(10).Select(c => (char)c)))).ToArray();
            int cw = 110, ch = 118, pw = cw * 10 + 20, ph = ch * rows.Length + 20;
            using (var bmp = new Bitmap(pw * 3, ph * 2, PixelFormat.Format32bppRgb))
            using (var g = Graphics.FromImage(bmp))
            {
                g.Clear(Color.FromArgb(96, 66, 40));
                for (int k = 0; k < names.Count; k++)
                {
                    var s = made[names[k]].Item1; var tiles = made[names[k]].Item2.ToDictionary(t => t.Code);
                    int ox = k % 3 * pw + 10, oy = k / 3 * ph + 10;
                    for (int r = 0; r < rows.Length; r++)
                        for (int c = 0; c < rows[r].Length; c++)
                        {
                            float[,] A, R, G; float x, y; Tile t;
                            if (tiles.TryGetValue(rows[r][c], out t)) { A = t.A; R = t.R; G = t.G; x = t.X; y = t.Y; }
                            else { Sprite.Glyph gl; if (!s.By.TryGetValue(rows[r][c], out gl)) continue; var l = s.Layers(gl); A = l[0]; R = l[1]; G = l[2]; x = gl.X; y = gl.Y; }
                            for (int yy = 0; yy < A.GetLength(0); yy++)
                                for (int xx = 0; xx < A.GetLength(1); xx++)
                                {
                                    float al = A[yy, xx]; if (al <= 0) continue;
                                    int px = ox + c * cw + (int)x + xx, py = oy + r * ch + (int)y + yy - (names[k].Contains("ik") ? 0 : 15);
                                    if (px < 0 || py < 0 || px >= bmp.Width || py >= bmp.Height) continue;
                                    float v = R[yy, xx] * 235 + Math.Max(0, G[yy, xx] - R[yy, xx]) * 20;
                                    var o = bmp.GetPixel(px, py);
                                    bmp.SetPixel(px, py, Color.FromArgb((int)(o.R * (1 - al) + v * al), (int)(o.G * (1 - al) + v * al), (int)(o.B * (1 - al) + v * al)));
                                }
                        }
                    g.DrawString(names[k], SystemFonts.DefaultFont, Brushes.White, ox, oy + ph - 30);
                }
                using (var half = new Bitmap(bmp, bmp.Width / 2, bmp.Height / 2)) half.Save(path, ImageFormat.Png);
            }
        }
    }
}
