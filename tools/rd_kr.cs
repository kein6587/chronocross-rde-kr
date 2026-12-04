// rd_kr.cs: Korean for RADICAL DREAMERS (the text adventure in the RDE, data\radicaldreamers.dat), in the Japanese slot.
//
// radicaldreamers.dat is a plain ZIP. translate.txt (UTF-16LE TSV, Address/JP/EN/FR/IT/DE/ES, CSV-style quoting) holds
// the text by ROM address; JPFONT.DAT (CFF OpenType) and ENFONT*.DAT (TrueType) are AES-128-CBC encrypted with a key
// made from a seed in RADICALDREAMERS.exe (RdCrypt).
//
// RD has two languages: the launcher's (config.ini Language, 0060EBA8 in the exe) and its front end's (0061B030), which
// the exe sets to the same number. With Japanese (5) the front end draws the ROM's own text with JPFONT and never reads
// translate.txt; with the others it draws the language's column with ENFONT*. So the Korean goes into the JP column and
// the exe is patched (tools\rd_kr.json "exe"): launcher language 5 runs the front end in its translated mode, and the
// places that pick text by language (column name, menu string slots, subtitle image) use the launcher's language. The
// Hangul is added to ENFONT*, the fonts that mode draws with.
//
// The name entry of language 5 takes Hangul by jamo composition: tools\rd_kr.json "name_entry" names the file
// tools\rd_name_kr.py makes (tools\rd_name_kr.json), whose exe edits are added to rd_kr.json's and whose characters go
// into every font. [NAME] then stays in the text, and RD puts in the name typed there.
using System;
using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.Drawing.Text;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Security.Cryptography;
using System.Text;

namespace RdKr
{
    // ------------------------------------------------------------------ ZIP (entries rewritten, the rest copied as is)
    class ZipEntry
    {
        public string Name;
        public int VersionMade, VersionNeeded, Flags, Method, Time, Date;
        public uint Crc, CompSize, Size, ExternalAttr;
        public int InternalAttr;
        public byte[] CentralExtra, LocalExtra, Comment;
        public byte[] Raw;      // the stored or deflated bytes, as in the file
    }

    static class Zip
    {
        static uint[] crcTable;

        public static uint Crc32(byte[] data)
        {
            if (crcTable == null)
            {
                crcTable = new uint[256];
                for (uint n = 0; n < 256; n++)
                {
                    uint c = n;
                    for (int k = 0; k < 8; k++) c = (c & 1) != 0 ? 0xEDB88320u ^ (c >> 1) : c >> 1;
                    crcTable[n] = c;
                }
            }
            uint crc = 0xFFFFFFFFu;
            foreach (byte b in data) crc = crcTable[(crc ^ b) & 0xFF] ^ (crc >> 8);
            return crc ^ 0xFFFFFFFFu;
        }

        public static List<ZipEntry> Read(byte[] z)
        {
            int eocd = -1;
            for (int i = z.Length - 22; i >= Math.Max(0, z.Length - 22 - 0xFFFF); i--)
                if (BitConverter.ToUInt32(z, i) == 0x06054B50) { eocd = i; break; }
            if (eocd < 0) throw new Exception("not a ZIP (no end of central directory)");
            int n = BitConverter.ToUInt16(z, eocd + 10);
            int p = (int)BitConverter.ToUInt32(z, eocd + 16);
            var list = new List<ZipEntry>();
            for (int k = 0; k < n; k++)
            {
                if (BitConverter.ToUInt32(z, p) != 0x02014B50) throw new Exception("bad central directory");
                var e = new ZipEntry();
                e.VersionMade = BitConverter.ToUInt16(z, p + 4); e.VersionNeeded = BitConverter.ToUInt16(z, p + 6);
                e.Flags = BitConverter.ToUInt16(z, p + 8); e.Method = BitConverter.ToUInt16(z, p + 10);
                e.Time = BitConverter.ToUInt16(z, p + 12); e.Date = BitConverter.ToUInt16(z, p + 14);
                e.Crc = BitConverter.ToUInt32(z, p + 16); e.CompSize = BitConverter.ToUInt32(z, p + 20); e.Size = BitConverter.ToUInt32(z, p + 24);
                int nl = BitConverter.ToUInt16(z, p + 28), xl = BitConverter.ToUInt16(z, p + 30), cl = BitConverter.ToUInt16(z, p + 32);
                e.InternalAttr = BitConverter.ToUInt16(z, p + 36); e.ExternalAttr = BitConverter.ToUInt32(z, p + 38);
                int lho = (int)BitConverter.ToUInt32(z, p + 42);
                e.Name = Encoding.ASCII.GetString(z, p + 46, nl);
                e.CentralExtra = Sub(z, p + 46 + nl, xl); e.Comment = Sub(z, p + 46 + nl + xl, cl);
                if ((e.Flags & 8) != 0) throw new Exception(e.Name + ": data descriptors are not handled");
                if (BitConverter.ToUInt32(z, lho) != 0x04034B50) throw new Exception(e.Name + ": bad local header");
                int lnl = BitConverter.ToUInt16(z, lho + 26), lxl = BitConverter.ToUInt16(z, lho + 28);
                e.LocalExtra = Sub(z, lho + 30 + lnl, lxl);
                e.Raw = Sub(z, lho + 30 + lnl + lxl, (int)e.CompSize);
                list.Add(e);
                p += 46 + nl + xl + cl;
            }
            return list;
        }

        static byte[] Sub(byte[] b, int at, int len) { var r = new byte[len]; Array.Copy(b, at, r, 0, len); return r; }

        public static byte[] Data(ZipEntry e)
        {
            byte[] d;
            if (e.Method == 0) d = e.Raw;
            else if (e.Method == 8)
            {
                using (var s = new DeflateStream(new MemoryStream(e.Raw), CompressionMode.Decompress))
                using (var m = new MemoryStream()) { s.CopyTo(m); d = m.ToArray(); }
            }
            else throw new Exception(e.Name + ": compression method " + e.Method);
            if (d.Length != e.Size || Crc32(d) != e.Crc) throw new Exception(e.Name + ": size or CRC mismatch");
            return d;
        }

        // new content for an entry, kept in the entry's own method (stored stays stored, deflated is deflated again)
        public static void Set(ZipEntry e, byte[] data)
        {
            e.Size = (uint)data.Length; e.Crc = Crc32(data);
            if (e.Method == 0) e.Raw = data;
            else
            {
                using (var m = new MemoryStream())
                {
                    using (var s = new DeflateStream(m, CompressionLevel.Optimal, true)) s.Write(data, 0, data.Length);
                    e.Raw = m.ToArray();
                }
            }
            e.CompSize = (uint)e.Raw.Length;
        }

        public static byte[] Write(List<ZipEntry> list)
        {
            using (var m = new MemoryStream())
            using (var w = new BinaryWriter(m))
            {
                var offs = new List<uint>();
                foreach (var e in list)
                {
                    offs.Add((uint)m.Position);
                    var name = Encoding.ASCII.GetBytes(e.Name);
                    w.Write(0x04034B50u); w.Write((ushort)e.VersionNeeded); w.Write((ushort)e.Flags); w.Write((ushort)e.Method);
                    w.Write((ushort)e.Time); w.Write((ushort)e.Date); w.Write(e.Crc); w.Write(e.CompSize); w.Write(e.Size);
                    w.Write((ushort)name.Length); w.Write((ushort)e.LocalExtra.Length); w.Write(name); w.Write(e.LocalExtra); w.Write(e.Raw);
                }
                long cd = m.Position;
                for (int k = 0; k < list.Count; k++)
                {
                    var e = list[k];
                    var name = Encoding.ASCII.GetBytes(e.Name);
                    w.Write(0x02014B50u); w.Write((ushort)e.VersionMade); w.Write((ushort)e.VersionNeeded); w.Write((ushort)e.Flags); w.Write((ushort)e.Method);
                    w.Write((ushort)e.Time); w.Write((ushort)e.Date); w.Write(e.Crc); w.Write(e.CompSize); w.Write(e.Size);
                    w.Write((ushort)name.Length); w.Write((ushort)e.CentralExtra.Length); w.Write((ushort)e.Comment.Length);
                    w.Write((ushort)0); w.Write((ushort)e.InternalAttr); w.Write(e.ExternalAttr); w.Write(offs[k]);
                    w.Write(name); w.Write(e.CentralExtra); w.Write(e.Comment);
                }
                long end = m.Position;
                w.Write(0x06054B50u); w.Write((ushort)0); w.Write((ushort)0); w.Write((ushort)list.Count); w.Write((ushort)list.Count);
                w.Write((uint)(end - cd)); w.Write((uint)cd); w.Write((ushort)0);
                w.Flush();
                return m.ToArray();
            }
        }
    }

    // ------------------------------------------------------------------ font container cipher
    // seed (16 bytes in RADICALDREAMERS.exe .rdata) -> eight LE u16 words folded by a running XOR -> GUID-style string
    // -> SHA-256 -> AES-128-CBC key = digest[0..16), IV = digest[16..32), PKCS#7 padding
    // (from shk-game-kr-translation/chronocross-kr tools/rdcrypt.py, MIT)
    static class RdCrypt
    {
        public static readonly byte[] Seed = { 0x48, 0xdb, 0x6d, 0x9b, 0x2d, 0x5f, 0x3b, 0x10, 0xf1, 0xe6, 0x89, 0x25, 0x0f, 0xe9, 0xb8, 0x4d };

        static string Password(byte[] seed)
        {
            var w = new int[8];
            for (int i = 0; i < 8; i++) w[i] = BitConverter.ToUInt16(seed, 2 * i);
            var a = new int[8];
            a[0] = w[0] ^ w[7];
            for (int k = 1; k < 7; k++) a[k] = a[k - 1] ^ w[k];
            a[7] = w[7] ^ a[6];
            return string.Format("{0:x4}{1:x4}-{2:x4}-{3:x4}-{4:x4}-{5:x4}{6:x4}{7:x4}", a[0], a[1], a[2], a[3], a[4], a[5], a[6], a[7]);
        }

        static byte[] Run(byte[] data, bool encrypt)
        {
            byte[] h;
            using (var sha = SHA256.Create()) h = sha.ComputeHash(Encoding.ASCII.GetBytes(Password(Seed)));
            using (var aes = Aes.Create())
            {
                aes.Key = h.Take(16).ToArray(); aes.IV = h.Skip(16).ToArray();
                aes.Mode = CipherMode.CBC; aes.Padding = PaddingMode.PKCS7;
                using (var t = encrypt ? aes.CreateEncryptor() : aes.CreateDecryptor()) return t.TransformFinalBlock(data, 0, data.Length);
            }
        }

        public static byte[] Decrypt(byte[] data) { return Run(data, false); }
        public static byte[] Encrypt(byte[] data) { return Run(data, true); }
    }

    // ------------------------------------------------------------------ translate.txt (byte-exact round trip)
    class TsvRow
    {
        public string Addr;
        public List<string> Fields = new List<string>();
        public List<bool> Quoted = new List<bool>();
        public string Term;
    }

    class TsvDoc
    {
        public string Header, Sep;
        public List<TsvRow> Rows = new List<TsvRow>();
        public static readonly string[] Cols = { "JP", "EN", "FR", "IT", "DE", "ES" };

        public static TsvDoc Parse(byte[] raw)
        {
            if (raw.Length < 2 || raw[0] != 0xFF || raw[1] != 0xFE) throw new Exception("translate.txt: no UTF-16LE BOM");
            string s = Encoding.Unicode.GetString(raw, 2, raw.Length - 2);
            var d = new TsvDoc();
            int nl = s.IndexOf("\r\n", StringComparison.Ordinal);
            d.Header = s.Substring(0, nl); d.Sep = "\r\n";
            if (d.Header != "Address\t" + string.Join("\t", Cols)) throw new Exception("translate.txt: unexpected header " + d.Header);
            int i = nl + 2, n = s.Length;
            while (i < n)
            {
                var r = new TsvRow();
                int j = s.IndexOf('\t', i);
                r.Addr = s.Substring(i, j - i);
                i = j + 1;
                while (true)
                {
                    if (i < n && s[i] == '"')
                    {
                        i++;
                        var sb = new StringBuilder();
                        while (true)
                        {
                            int k = s.IndexOf('"', i);
                            sb.Append(s, i, k - i);
                            if (k + 1 < n && s[k + 1] == '"') { sb.Append('"'); i = k + 2; continue; }
                            i = k + 1;
                            break;
                        }
                        r.Fields.Add(sb.ToString()); r.Quoted.Add(true);
                    }
                    else
                    {
                        int k = i;
                        while (k < n && s[k] != '\t' && s[k] != '\r' && s[k] != '\n') k++;
                        string f = s.Substring(i, k - i);
                        if (f.IndexOf('"') >= 0) throw new Exception(r.Addr + ": quote inside a bare field");
                        r.Fields.Add(f); r.Quoted.Add(false);
                        i = k;
                    }
                    if (i < n && s[i] == '\t') { i++; continue; }
                    break;
                }
                int t = i;
                while (i < n && (s[i] == '\r' || s[i] == '\n')) i++;
                r.Term = s.Substring(t, i - t);
                if (r.Fields.Count != Cols.Length) throw new Exception(r.Addr + ": " + r.Fields.Count + " fields");
                d.Rows.Add(r);
            }
            return d;
        }

        public byte[] Dump()
        {
            var sb = new StringBuilder();
            sb.Append(Header).Append(Sep);
            foreach (var r in Rows)
            {
                sb.Append(r.Addr);
                for (int c = 0; c < r.Fields.Count; c++)
                {
                    sb.Append('\t');
                    string f = r.Fields[c];
                    if (r.Quoted[c]) sb.Append('"').Append(f.Replace("\"", "\"\"")).Append('"');
                    else
                    {
                        if (f.IndexOfAny(new[] { '\t', '\r', '\n', '"' }) >= 0) throw new Exception(r.Addr + ": bare field needs quoting");
                        sb.Append(f);
                    }
                }
                sb.Append(r.Term);
            }
            var body = Encoding.Unicode.GetBytes(sb.ToString());
            var raw = new byte[body.Length + 2];
            raw[0] = 0xFF; raw[1] = 0xFE;
            Array.Copy(body, 0, raw, 2, body.Length);
            return raw;
        }
    }

    // ------------------------------------------------------------------ TrueType: read, add glyphs, write
    static class Be
    {
        public static int U16(byte[] b, int o) { return (b[o] << 8) | b[o + 1]; }
        public static int S16(byte[] b, int o) { return (short)((b[o] << 8) | b[o + 1]); }
        public static uint U32(byte[] b, int o) { return (uint)((b[o] << 24) | (b[o + 1] << 16) | (b[o + 2] << 8) | b[o + 3]); }
        public static void W16(byte[] b, int o, int v) { b[o] = (byte)(v >> 8); b[o + 1] = (byte)v; }
        public static void W32(byte[] b, int o, uint v) { b[o] = (byte)(v >> 24); b[o + 1] = (byte)(v >> 16); b[o + 2] = (byte)(v >> 8); b[o + 3] = (byte)v; }
        public static void Put16(Stream s, int v) { s.WriteByte((byte)(v >> 8)); s.WriteByte((byte)v); }
        public static void Put32(Stream s, uint v) { s.WriteByte((byte)(v >> 24)); s.WriteByte((byte)(v >> 16)); s.WriteByte((byte)(v >> 8)); s.WriteByte((byte)v); }
        public static byte[] Slice(byte[] b, int at, int len) { var r = new byte[len]; Array.Copy(b, at, r, 0, len); return r; }
    }

    struct Pt
    {
        public double X, Y; public bool On;
        public Pt(double x, double y, bool on) { X = x; Y = y; On = on; }
    }

    class TtFont
    {
        public Dictionary<string, byte[]> T = new Dictionary<string, byte[]>();
        public int Upm;
        public List<byte[]> Glyf = new List<byte[]>();
        public List<int> Adv = new List<int>(), Lsb = new List<int>();
        public SortedDictionary<int, int> Cmap = new SortedDictionary<int, int>();

        public static TtFont Parse(byte[] b)
        {
            var f = new TtFont();
            uint ver = Be.U32(b, 0);
            if (ver != 0x00010000 && ver != 0x74727565) throw new Exception("not a TrueType font");
            int n = Be.U16(b, 4);
            for (int i = 0; i < n; i++)
            {
                int o = 12 + 16 * i;
                f.T[Encoding.ASCII.GetString(b, o, 4)] = Be.Slice(b, (int)Be.U32(b, o + 8), (int)Be.U32(b, o + 12));
            }
            var head = f.T["head"];
            f.Upm = Be.U16(head, 18);
            bool longLoca = Be.S16(head, 50) == 1;
            int ng = Be.U16(f.T["maxp"], 4);
            var loca = f.T["loca"]; var glyf = f.T["glyf"];
            for (int g = 0; g < ng; g++)
            {
                int a = longLoca ? (int)Be.U32(loca, 4 * g) : 2 * Be.U16(loca, 2 * g);
                int z = longLoca ? (int)Be.U32(loca, 4 * g + 4) : 2 * Be.U16(loca, 2 * g + 2);
                f.Glyf.Add(Be.Slice(glyf, a, z - a));
            }
            int nhm = Be.U16(f.T["hhea"], 34);
            var hmtx = f.T["hmtx"];
            for (int g = 0; g < ng; g++)
            {
                if (g < nhm) { f.Adv.Add(Be.U16(hmtx, 4 * g)); f.Lsb.Add(Be.S16(hmtx, 4 * g + 2)); }
                else { f.Adv.Add(f.Adv[nhm - 1]); f.Lsb.Add(Be.S16(hmtx, 4 * nhm + 2 * (g - nhm))); }
            }
            // the Unicode map: a Windows Unicode format 4 (or 12) subtable
            var cm = f.T["cmap"];
            int best = -1, bestRank = 0;
            for (int i = 0; i < Be.U16(cm, 2); i++)
            {
                int pid = Be.U16(cm, 4 + 8 * i), eid = Be.U16(cm, 6 + 8 * i), off = (int)Be.U32(cm, 8 + 8 * i), fmt = Be.U16(cm, off);
                int rank = pid == 3 && eid == 10 && fmt == 12 ? 3 : pid == 3 && eid == 1 && fmt == 4 ? 2 : pid == 0 && fmt == 4 ? 1 : 0;
                if (rank > bestRank) { bestRank = rank; best = off; }
            }
            if (best < 0) throw new Exception("no Unicode cmap");
            if (Be.U16(cm, best) == 12)
            {
                int groups = (int)Be.U32(cm, best + 12);
                for (int k = 0; k < groups; k++)
                {
                    int sc = (int)Be.U32(cm, best + 16 + 12 * k), ec = (int)Be.U32(cm, best + 20 + 12 * k), sg = (int)Be.U32(cm, best + 24 + 12 * k);
                    for (int c = sc; c <= ec; c++) f.Cmap[c] = sg + c - sc;
                }
            }
            else
            {
                int segX2 = Be.U16(cm, best + 6), ends = best + 14, starts = ends + segX2 + 2, deltas = starts + segX2, ros = deltas + segX2;
                for (int s = 0; s < segX2 / 2; s++)
                {
                    int e = Be.U16(cm, ends + 2 * s), st = Be.U16(cm, starts + 2 * s), d = Be.S16(cm, deltas + 2 * s), ro = Be.U16(cm, ros + 2 * s);
                    for (int c = st; c <= e && c != 0xFFFF; c++)
                    {
                        int g = ro == 0 ? (c + d) & 0xFFFF : Be.U16(cm, ros + 2 * s + ro + 2 * (c - st));
                        if (ro != 0 && g != 0) g = (g + d) & 0xFFFF;
                        if (g != 0) f.Cmap[c] = g;
                    }
                }
            }
            return f;
        }

        static double F2Dot14(byte[] b, int o) { return Be.S16(b, o) / 16384.0; }

        // a glyph's contours, composites flattened
        public List<List<Pt>> Outline(int gid, int depth)
        {
            var res = new List<List<Pt>>();
            if (depth > 8) throw new Exception("composite glyphs nested too deep");
            var g = Glyf[gid];
            if (g.Length == 0) return res;
            int nc = Be.S16(g, 0);
            if (nc >= 0)
            {
                int p = 10;
                var ends = new int[nc];
                for (int i = 0; i < nc; i++) ends[i] = Be.U16(g, p + 2 * i);
                p += 2 * nc;
                p += 2 + Be.U16(g, p);
                int np = nc == 0 ? 0 : ends[nc - 1] + 1;
                var flags = new byte[np];
                for (int i = 0; i < np; )
                {
                    byte fl = g[p++]; flags[i++] = fl;
                    if ((fl & 8) != 0) { int r = g[p++]; while (r-- > 0) flags[i++] = fl; }
                }
                var xs = new int[np]; var ys = new int[np];
                int v = 0;
                for (int i = 0; i < np; i++)
                {
                    byte fl = flags[i];
                    if ((fl & 2) != 0) { int d = g[p++]; v += (fl & 0x10) != 0 ? d : -d; }
                    else if ((fl & 0x10) == 0) { v += Be.S16(g, p); p += 2; }
                    xs[i] = v;
                }
                v = 0;
                for (int i = 0; i < np; i++)
                {
                    byte fl = flags[i];
                    if ((fl & 4) != 0) { int d = g[p++]; v += (fl & 0x20) != 0 ? d : -d; }
                    else if ((fl & 0x20) == 0) { v += Be.S16(g, p); p += 2; }
                    ys[i] = v;
                }
                int s0 = 0;
                for (int c = 0; c < nc; c++)
                {
                    var con = new List<Pt>();
                    for (int i = s0; i <= ends[c]; i++) con.Add(new Pt(xs[i], ys[i], (flags[i] & 1) != 0));
                    res.Add(con);
                    s0 = ends[c] + 1;
                }
                return res;
            }
            int q = 10;
            while (true)
            {
                int fl = Be.U16(g, q), gi = Be.U16(g, q + 2);
                q += 4;
                double e, f;
                if ((fl & 1) != 0) { e = Be.S16(g, q); f = Be.S16(g, q + 2); q += 4; }
                else { e = (sbyte)g[q]; f = (sbyte)g[q + 1]; q += 2; }
                if ((fl & 2) == 0) throw new Exception("glyph " + gid + ": point-matched component");
                double a = 1, b = 0, c = 0, d = 1;
                if ((fl & 8) != 0) { a = d = F2Dot14(g, q); q += 2; }
                else if ((fl & 0x40) != 0) { a = F2Dot14(g, q); d = F2Dot14(g, q + 2); q += 4; }
                else if ((fl & 0x80) != 0) { a = F2Dot14(g, q); b = F2Dot14(g, q + 2); c = F2Dot14(g, q + 4); d = F2Dot14(g, q + 6); q += 8; }
                foreach (var con in Outline(gi, depth + 1))
                    res.Add(con.Select(pt => new Pt(a * pt.X + c * pt.Y + e, b * pt.X + d * pt.Y + f, pt.On)).ToList());
                if ((fl & 0x20) == 0) break;
            }
            return res;
        }

        // a simple glyph from integer contours (no instructions); bbox out
        public static byte[] Encode(List<List<int[]>> contours, out int xMin, out int yMin, out int xMax, out int yMax, out int points)
        {
            contours = contours.Where(c => c.Count > 0).ToList();
            var all = contours.SelectMany(c => c).ToList();
            points = all.Count;
            xMin = yMin = xMax = yMax = 0;
            if (all.Count == 0) return new byte[0];
            xMin = all.Min(p => p[0]); xMax = all.Max(p => p[0]); yMin = all.Min(p => p[1]); yMax = all.Max(p => p[1]);
            var flags = new List<byte>(); var xb = new List<byte>(); var yb = new List<byte>();
            int px = 0, py = 0;
            foreach (var p in all)
            {
                int dx = p[0] - px, dy = p[1] - py;
                byte fl = (byte)(p[2] != 0 ? 1 : 0);
                if (dx == 0) fl |= 0x10;
                else if (dx > -256 && dx < 256) { fl |= 0x02; if (dx > 0) fl |= 0x10; xb.Add((byte)Math.Abs(dx)); }
                else { xb.Add((byte)(dx >> 8)); xb.Add((byte)dx); }
                if (dy == 0) fl |= 0x20;
                else if (dy > -256 && dy < 256) { fl |= 0x04; if (dy > 0) fl |= 0x20; yb.Add((byte)Math.Abs(dy)); }
                else { yb.Add((byte)(dy >> 8)); yb.Add((byte)dy); }
                flags.Add(fl);
                px = p[0]; py = p[1];
            }
            using (var m = new MemoryStream())
            {
                Be.Put16(m, contours.Count); Be.Put16(m, xMin); Be.Put16(m, yMin); Be.Put16(m, xMax); Be.Put16(m, yMax);
                int end = -1;
                foreach (var c in contours) { end += c.Count; Be.Put16(m, end); }
                Be.Put16(m, 0);
                for (int i = 0; i < flags.Count; i++)
                {
                    int r = 0;
                    while (i + r + 1 < flags.Count && flags[i + r + 1] == flags[i] && r < 255) r++;
                    if (r >= 2) { m.WriteByte((byte)(flags[i] | 8)); m.WriteByte((byte)r); i += r; }
                    else m.WriteByte(flags[i]);
                }
                m.Write(xb.ToArray(), 0, xb.Count); m.Write(yb.ToArray(), 0, yb.Count);
                return m.ToArray();
            }
        }

        // cmap: one format 4 subtable for (0,3) and (3,1); the Mac (1,0) subtable kept as it was
        byte[] BuildCmap()
        {
            var segs = new List<int[]>();   // start, end, delta
            foreach (var kv in Cmap)
            {
                if (kv.Key > 0xFFFE) throw new Exception("cmap: only BMP code points are written");
                var last = segs.Count > 0 ? segs[segs.Count - 1] : null;
                if (last != null && kv.Key == last[1] + 1 && kv.Value - kv.Key == last[2]) last[1] = kv.Key;
                else segs.Add(new[] { kv.Key, kv.Key, kv.Value - kv.Key });
            }
            segs.Add(new[] { 0xFFFF, 0xFFFF, 1 });
            int sc = segs.Count, pow = 1, log = 0;
            while (pow * 2 <= sc) { pow *= 2; log++; }
            byte[] f4;
            using (var m = new MemoryStream())
            {
                Be.Put16(m, 4); Be.Put16(m, 16 + 8 * sc); Be.Put16(m, 0);
                Be.Put16(m, 2 * sc); Be.Put16(m, 2 * pow); Be.Put16(m, log); Be.Put16(m, 2 * sc - 2 * pow);
                foreach (var s in segs) Be.Put16(m, s[1]);
                Be.Put16(m, 0);
                foreach (var s in segs) Be.Put16(m, s[0]);
                foreach (var s in segs) Be.Put16(m, s[2] & 0xFFFF);
                foreach (var s in segs) Be.Put16(m, 0);
                f4 = m.ToArray();
            }
            if (f4.Length > 0xFFFF) throw new Exception("cmap format 4 subtable too large");
            byte[] mac = null;
            var cm = T["cmap"];
            for (int i = 0; i < Be.U16(cm, 2); i++)
            {
                if (Be.U16(cm, 4 + 8 * i) != 1) continue;
                int off = (int)Be.U32(cm, 8 + 8 * i), fmt = Be.U16(cm, off);
                if (fmt == 0) mac = Be.Slice(cm, off, 262);
            }
            using (var m = new MemoryStream())
            {
                int nrec = mac == null ? 2 : 3, at = 4 + 8 * nrec;
                Be.Put16(m, 0); Be.Put16(m, nrec);
                Be.Put16(m, 0); Be.Put16(m, 3); Be.Put32(m, (uint)at);
                if (mac != null) { Be.Put16(m, 1); Be.Put16(m, 0); Be.Put32(m, (uint)(at + f4.Length)); }
                Be.Put16(m, 3); Be.Put16(m, 1); Be.Put32(m, (uint)at);
                m.Write(f4, 0, f4.Length);
                if (mac != null) m.Write(mac, 0, mac.Length);
                return m.ToArray();
            }
        }

        static uint Checksum(byte[] b)
        {
            uint sum = 0;
            for (int i = 0; i < b.Length; i += 4)
            {
                uint v = 0;
                for (int k = 0; k < 4; k++) v = (v << 8) | (i + k < b.Length ? b[i + k] : 0u);
                sum += v;
            }
            return sum;
        }

        // glyf/loca (long), hmtx (a full metric per glyph), cmap, maxp/hhea/head counts, post 3.0; DSIG dropped
        public byte[] Write(int maxPoints, int maxContours)
        {
            int ng = Glyf.Count;
            using (var g = new MemoryStream())
            {
                var loca = new byte[4 * (ng + 1)];
                for (int i = 0; i < ng; i++)
                {
                    Be.W32(loca, 4 * i, (uint)g.Length);
                    g.Write(Glyf[i], 0, Glyf[i].Length);
                    while (g.Length % 4 != 0) g.WriteByte(0);
                }
                Be.W32(loca, 4 * ng, (uint)g.Length);
                T["glyf"] = g.ToArray(); T["loca"] = loca;
            }
            var hmtx = new byte[4 * ng];
            for (int i = 0; i < ng; i++) { Be.W16(hmtx, 4 * i, Adv[i]); Be.W16(hmtx, 4 * i + 2, Lsb[i]); }
            T["hmtx"] = hmtx;
            var hhea = (byte[])T["hhea"].Clone();
            Be.W16(hhea, 10, Adv.Max()); Be.W16(hhea, 34, ng);
            T["hhea"] = hhea;
            var maxp = (byte[])T["maxp"].Clone();
            Be.W16(maxp, 4, ng);
            if (Be.U32(maxp, 0) == 0x00010000)
            {
                Be.W16(maxp, 6, Math.Max(Be.U16(maxp, 6), maxPoints));
                Be.W16(maxp, 8, Math.Max(Be.U16(maxp, 8), maxContours));
            }
            T["maxp"] = maxp;
            var head = (byte[])T["head"].Clone();
            Be.W16(head, 50, 1); Be.W32(head, 8, 0);
            T["head"] = head;
            var post = Be.Slice(T["post"], 0, 32);
            Be.W32(post, 0, 0x00030000);
            for (int i = 16; i < 32; i++) post[i] = 0;
            T["post"] = post;
            T["cmap"] = BuildCmap();
            T.Remove("DSIG");
            var tags = T.Keys.OrderBy(k => k, StringComparer.Ordinal).ToList();
            int nt = tags.Count, pow = 1, log = 0;
            while (pow * 2 <= nt) { pow *= 2; log++; }
            using (var m = new MemoryStream())
            {
                Be.Put32(m, 0x00010000); Be.Put16(m, nt); Be.Put16(m, 16 * pow); Be.Put16(m, log); Be.Put16(m, 16 * nt - 16 * pow);
                int at = 12 + 16 * nt;
                int headAt = 0;
                foreach (var t in tags)
                {
                    m.Write(Encoding.ASCII.GetBytes(t), 0, 4);
                    Be.Put32(m, Checksum(T[t])); Be.Put32(m, (uint)at); Be.Put32(m, (uint)T[t].Length);
                    if (t == "head") headAt = at;
                    at += (T[t].Length + 3) & ~3;
                }
                foreach (var t in tags)
                {
                    m.Write(T[t], 0, T[t].Length);
                    while (m.Length % 4 != 0) m.WriteByte(0);
                }
                var font = m.ToArray();
                Be.W32(font, headAt + 8, unchecked(0xB1B0AFBAu - Checksum(font)));
                return font;
            }
        }
    }

    // ------------------------------------------------------------------ the subtitle image under the title logo (nusumenai_<lang>.png)
    static class Title
    {
        // bounding box of the pixels brighter than the threshold (the writing on the black image)
        static Rectangle Ink(Bitmap b, int threshold)
        {
            int x0 = b.Width, y0 = b.Height, x1 = -1, y1 = -1;
            var d = b.LockBits(new Rectangle(0, 0, b.Width, b.Height), ImageLockMode.ReadOnly, PixelFormat.Format32bppArgb);
            var px = new byte[d.Stride * b.Height];
            System.Runtime.InteropServices.Marshal.Copy(d.Scan0, px, 0, px.Length);
            b.UnlockBits(d);
            for (int y = 0; y < b.Height; y++)
                for (int x = 0; x < b.Width; x++)
                {
                    int o = y * d.Stride + 4 * x;
                    if ((px[o] + px[o + 1] + px[o + 2]) / 3 > threshold) { x0 = Math.Min(x0, x); x1 = Math.Max(x1, x); y0 = Math.Min(y0, y); y1 = Math.Max(y1, y); }
                }
            if (x1 < 0) throw new Exception("no writing in the reference image");
            return new Rectangle(x0, y0, x1 - x0 + 1, y1 - y0 + 1);
        }

        // the reference's writing in column runs (gaps of 12+ dark columns): dash, words..., dash
        static List<int[]> Runs(Bitmap b, Rectangle ink, int threshold)
        {
            var used = new bool[b.Width];
            for (int x = ink.Left; x < ink.Right; x++)
                for (int y = ink.Top; y < ink.Bottom; y++) { var c = b.GetPixel(x, y); if ((c.R + c.G + c.B) / 3 > threshold) { used[x] = true; break; } }
            var runs = new List<int[]>();
            for (int x = 0; x < b.Width; x++)
            {
                if (!used[x]) continue;
                if (runs.Count > 0 && x - runs[runs.Count - 1][1] <= 12) runs[runs.Count - 1][1] = x;
                else runs.Add(new[] { x, x });
            }
            return runs;
        }

        // the Korean words in the reference's size and place, between the reference's own dashes (its first and last
        // column runs) at the reference's distance from the words
        public static byte[] Render(TitleImage t, byte[] likePng, byte[] origPng, string fontFile, string reportPath)
        {
            if (!File.Exists(fontFile)) throw new Exception("missing " + fontFile);
            using (var like = new Bitmap(new MemoryStream(likePng)))
            using (var orig = new Bitmap(new MemoryStream(origPng)))
            using (var pfc = new PrivateFontCollection())
            using (var path = new GraphicsPath())
            {
                var ink = Ink(like, 60);
                var runs = Runs(like, ink, 60);
                if (runs.Count < 3) throw new Exception("the reference image has no dash - words - dash");
                int[] left = runs[0], right = runs[runs.Count - 1];
                int words0 = runs[1][0], words1 = runs[runs.Count - 2][1];
                int gapL = words0 - left[1], gapR = right[0] - words1;
                // the words' own ink height in the reference (the dashes sit inside it)
                var wordsInk = Ink(like.Clone(new Rectangle(words0, 0, words1 - words0 + 1, like.Height), like.PixelFormat), 60);
                pfc.AddFontFile(fontFile);
                path.AddString(t.text, pfc.Families[0], (int)FontStyle.Regular, 100f, new PointF(0, 0), StringFormat.GenericTypographic);
                var b = path.GetBounds();
                float k = (float)(wordsInk.Height * (t.height == 0 ? 1 : t.height) / b.Height);
                float wordsW = b.Width * k, total = (left[1] - left[0] + 1) + gapL + wordsW + gapR + (right[1] - right[0] + 1);
                float x0 = (orig.Width - total) / 2f;
                float wx = x0 + (left[1] - left[0] + 1) + gapL;
                using (var m = new Matrix())
                {
                    m.Translate(wx, wordsInk.Y + wordsInk.Height / 2f);
                    m.Scale(k, k);
                    m.Translate(-b.X, -(b.Y + b.Height / 2f));
                    path.Transform(m);
                }
                if (x0 < 8) throw new Exception("the subtitle does not fit the image");
                var col = t.color != null && t.color.Count == 3 ? Color.FromArgb(t.color[0], t.color[1], t.color[2]) : Color.FromArgb(223, 223, 231);
                using (var bmp = new Bitmap(orig.Width, orig.Height, PixelFormat.Format32bppArgb))
                {
                    using (var g = Graphics.FromImage(bmp))
                    using (var br = new SolidBrush(col))
                    {
                        g.Clear(Color.Black);
                        g.SmoothingMode = SmoothingMode.AntiAlias; g.PixelOffsetMode = PixelOffsetMode.HighQuality;
                        g.FillPath(br, path);
                        int lx = (int)Math.Round(x0), rx = (int)Math.Round(wx + wordsW + gapR);
                        g.DrawImage(like, new Rectangle(lx, 0, left[1] - left[0] + 1, like.Height), new Rectangle(left[0], 0, left[1] - left[0] + 1, like.Height), GraphicsUnit.Pixel);
                        g.DrawImage(like, new Rectangle(rx, 0, right[1] - right[0] + 1, like.Height), new Rectangle(right[0], 0, right[1] - right[0] + 1, like.Height), GraphicsUnit.Pixel);
                    }
                    // before / after: the English and Japanese images, then the Korean one
                    Directory.CreateDirectory(Path.GetDirectoryName(reportPath));
                    using (var rep = new Bitmap(orig.Width, orig.Height * 3 + 8, PixelFormat.Format32bppArgb))
                    {
                        using (var g = Graphics.FromImage(rep))
                        {
                            g.Clear(Color.FromArgb(60, 60, 60));
                            g.DrawImage(orig, 0, 0, orig.Width, orig.Height);
                            g.DrawImage(like, 0, orig.Height + 4, orig.Width, orig.Height);
                            g.DrawImage(bmp, 0, 2 * orig.Height + 8, orig.Width, orig.Height);
                        }
                        rep.Save(reportPath, ImageFormat.Png);
                    }
                    using (var o = new MemoryStream()) { bmp.Save(o, ImageFormat.Png); return o.ToArray(); }
                }
            }
        }
    }

    // ------------------------------------------------------------------ tools\rd_kr.json, text\rd\rd_*.json
    public class RdConfig
    {
        public string dat_sha256 { get; set; }
        public string exe_sha256 { get; set; }
        public string hero { get; set; }              // what [NAME] becomes; none = [NAME] stays, and RD puts in the name typed on its name entry
        public string name_entry { get; set; }        // tools\rd_name_kr.json (tools\rd_name_kr.py): the Hangul name entry's exe edits and characters
        public string sheets { get; set; }
        public string fixes { get; set; }             // our own corrections on top of the sheets (the sheets stay as they came)
        public string column { get; set; }            // the translate.txt column that gets the Korean
        public List<string> legacy_config_keys { get; set; }   // config.ini keys earlier versions of the patch wrote; the installer removes them
        public Dictionary<string, FontProfile> fonts { get; set; }
        public CentreSpec centre { get; set; }
        public TitleImage title { get; set; }
        public List<ExeEdit> exe { get; set; }
    }

    public class NameEntry
    {
        public string name_chars { get; set; }        // the characters the name entry can make (every font gets them)
        public List<ExeEdit> exe { get; set; }        // added after rd_kr.json's (same rules: original bytes checked, no overlap)
    }

    public class CentreSpec
    {
        public string font { get; set; }              // the font the rows are drawn with
        public List<string> rows { get; set; }        // addresses
    }

    public class FixRow
    {
        public string addr { get; set; }
        public string from { get; set; }              // a piece of the sheet's Korean, found exactly once...
        public string to { get; set; }                // ...and what it becomes
        public string why { get; set; }
    }

    public class FontProfile
    {
        public string donor { get; set; }             // TrueType font the Hangul comes from (repository path)
        public double scale { get; set; }             // on top of the unitsPerEm ratio
        public double dx { get; set; }                // em
        public double dy { get; set; }                // em
        public double advance { get; set; }           // donor advance x this
        public double italic_deg { get; set; }        // shear (the italic font)
    }

    public class TitleImage
    {
        public string entry { get; set; }             // the image that is replaced (the one RD shows for the Korean slot)
        public string canvas { get; set; }            // the image whose pixel size the new one has (what the translated mode lays out); none = entry
        public string like { get; set; }              // the image whose writing size and place the Korean follows
        public string text { get; set; }
        public string font_file { get; set; }
        public double height { get; set; }            // Korean ink height / the reference's ink height
        public List<int> color { get; set; }
    }

    public class ExeEdit
    {
        public string at { get; set; }               // file offset (hex)
        public string ascii { get; set; }             // the original string (ASCII)...
        public string utf16 { get; set; }             // ...or (UTF-16LE)...
        public string hex { get; set; }               // ...or the original bytes (code): "to" is then the new bytes, same length
        public string to { get; set; }
        public int slot { get; set; }                 // bytes the string may fill (its fixed-size slot); 0 = the original's length
        public string note { get; set; }
    }

    public class SheetRow
    {
        public int i { get; set; }
        public string addr { get; set; }
        public string jh { get; set; }                // SHA-1 (12 hex) of the original JP / EN field: the sheets hold no game text
        public string eh { get; set; }
        public string ko { get; set; }
        public string status { get; set; }
        public string note { get; set; }
    }

    static class Program
    {
        static string Hex(byte[] b) { return BitConverter.ToString(b).Replace("-", ""); }
        static string Sha256(byte[] b) { using (var s = SHA256.Create()) return Hex(s.ComputeHash(b)); }
        static string TextHash(string s) { using (var h = SHA1.Create()) return Hex(h.ComputeHash(Encoding.UTF8.GetBytes(s))).ToLowerInvariant().Substring(0, 12); }
        static int Count(string s, string what) { int n = 0, i = 0; while ((i = s.IndexOf(what, i, StringComparison.Ordinal)) >= 0) { n++; i += what.Length; } return n; }

        static byte[] FromHex(string s)
        {
            if (s == null || s.Length % 2 != 0) throw new Exception("not hex: " + s);
            var b = new byte[s.Length / 2];
            for (int i = 0; i < b.Length; i++) b[i] = Convert.ToByte(s.Substring(2 * i, 2), 16);
            return b;
        }

        // a string's advance in font units ({ } switch to the italic font and are not drawn)
        static double Width(TtFont f, string s, List<string> errors)
        {
            double w = 0;
            foreach (char c in s)
            {
                if (c == '{' || c == '}') continue;
                int g;
                if (!f.Cmap.TryGetValue(c, out g)) { errors.Add(string.Format("width: U+{0:X4} is not in the font", (int)c)); continue; }
                w += f.Adv[g];
            }
            return w;
        }

        static int Main(string[] args)
        {
            try
            {
                if (args.Length >= 3 && args[0] == "unpack") return Unpack(args[1], args[2]);
                if (args.Length >= 5 && args[0] == "coltest") return ColTest(args[1], args[2], args[3], args[4]);
                if (args.Length >= 6 && args[0] == "build") return Build(args[1], args[2], args[3], args[4], args[5]);
                Console.Error.WriteLine("usage: rd_kr build <repo> <original radicaldreamers.dat> <original RADICALDREAMERS.exe> <out dir> <report dir>\n" +
                                        "       rd_kr unpack <radicaldreamers.dat> <dir> | coltest <dat> <JP|EN|..> <edits.tsv> <out.dat>");
                return 2;
            }
            catch (Exception e) { Console.Error.WriteLine(e); return 1; }
        }

        // ---------------------------------------------------------------- build
        static int Build(string repo, string datPath, string exePath, string outDir, string report)
        {
            var cfg = new System.Web.Script.Serialization.JavaScriptSerializer().Deserialize<RdConfig>(File.ReadAllText(Path.Combine(repo, "tools", "rd_kr.json"), Encoding.UTF8));
            var raw = File.ReadAllBytes(datPath);
            if (Sha256(raw) != cfg.dat_sha256) throw new Exception(datPath + " is not the original radicaldreamers.dat this build knows (SHA-256 " + Sha256(raw) + ")");
            var list = Zip.Read(raw);
            var tt = list.First(e => e.Name == "translate.txt");
            var ttRaw = Zip.Data(tt);
            var doc = TsvDoc.Parse(ttRaw);
            if (!doc.Dump().SequenceEqual(ttRaw)) throw new Exception("translate.txt does not round-trip");

            // the Korean of every row (sheets checked against the game text by their hashes)
            var ser = new System.Web.Script.Serialization.JavaScriptSerializer { MaxJsonLength = int.MaxValue };
            var sheets = new Dictionary<string, SheetRow>();
            foreach (var f in Directory.GetFiles(Path.Combine(repo, cfg.sheets), "rd_*.json").OrderBy(x => x, StringComparer.Ordinal))
                foreach (var r in ser.Deserialize<List<SheetRow>>(File.ReadAllText(f, Encoding.UTF8))) sheets[r.addr] = r;
            var errors = new List<string>();
            // our corrections on top of the sheets: one piece of a row's Korean replaced by another
            var fixes = new Dictionary<string, List<FixRow>>();
            if (!string.IsNullOrEmpty(cfg.fixes) && File.Exists(Path.Combine(repo, cfg.fixes)))
                foreach (var f in ser.Deserialize<List<FixRow>>(File.ReadAllText(Path.Combine(repo, cfg.fixes), Encoding.UTF8)))
                {
                    List<FixRow> l;
                    if (!fixes.TryGetValue(f.addr ?? "", out l)) fixes[f.addr ?? ""] = l = new List<FixRow>();
                    l.Add(f);
                }
            foreach (var a in fixes.Keys) if (!doc.Rows.Any(r => r.Addr == a)) errors.Add(a + ": a fix for an address translate.txt does not have");
            int nfix = 0;
            var ko = new Dictionary<int, string>();
            var blank = new List<int>();
            for (int i = 0; i < doc.Rows.Count; i++)
            {
                var row = doc.Rows[i];
                string jp = row.Fields[0], en = row.Fields[1];
                SheetRow s;
                if (!sheets.TryGetValue(row.Addr, out s) || s.i != i || s.jh != TextHash(jp) || s.eh != TextHash(en)) { errors.Add(row.Addr + ": no sheet row, or it does not match translate.txt"); continue; }
                string k = s.ko ?? "";
                List<FixRow> fl;
                if (fixes.TryGetValue(row.Addr, out fl))
                    foreach (var f in fl)
                    {
                        if (string.IsNullOrEmpty(f.from) || f.to == null || Count(k, f.from) != 1) { errors.Add(row.Addr + ": the fix's \"from\" is not in the sheet's Korean exactly once"); continue; }
                        k = k.Replace(f.from, f.to); nfix++;
                    }
                if (k.Length == 0 && en.Trim().Length == 0) { blank.Add(i); continue; }
                if (k.Length == 0) { errors.Add(row.Addr + ": not translated"); continue; }
                int nk = Count(k, "[NAME]");
                if (nk != Count(en, "[NAME]") && nk != Count(jp, "[NAME]")) errors.Add(row.Addr + ": [NAME] count");
                if (Count(k, "{") != Count(k, "}")) errors.Add(row.Addr + ": unbalanced { }");
                if (en.EndsWith("\n") != k.EndsWith("\n")) errors.Add(row.Addr + ": the trailing newline differs from EN");
                ko[i] = string.IsNullOrEmpty(cfg.hero) ? k : k.Replace("[NAME]", cfg.hero);
            }

            // the Hangul name entry: its exe edits after rd_kr.json's, its characters in every font
            string nameChars = "";
            if (!string.IsNullOrEmpty(cfg.name_entry))
            {
                var ne = ser.Deserialize<NameEntry>(File.ReadAllText(Path.Combine(repo, cfg.name_entry), Encoding.UTF8));
                if (ne.exe == null || ne.exe.Count == 0 || string.IsNullOrEmpty(ne.name_chars)) throw new Exception(cfg.name_entry + ": no exe edits or no name_chars");
                cfg.exe.AddRange(ne.exe);
                nameChars = ne.name_chars;
                Console.WriteLine("{0}: {1} exe edits, {2} characters for every font", cfg.name_entry, ne.exe.Count, nameChars.Length);
            }

            // the exe strings
            var exeRaw = File.ReadAllBytes(exePath);
            if (Sha256(exeRaw) != cfg.exe_sha256) throw new Exception(exePath + " is not the original RADICALDREAMERS.exe this build knows (SHA-256 " + Sha256(exeRaw) + ")");
            var exeOut = (byte[])exeRaw.Clone();
            var edits = new List<object>();
            var touched = new HashSet<int>();
            foreach (var e in cfg.exe)
            {
                int at = Convert.ToInt32(e.at, 16);
                if (e.hex != null)
                {
                    // code: the original bytes must be there, and the new ones take exactly their place
                    byte[] code = FromHex(e.hex), neo = FromHex(e.to);
                    if (code.Length != neo.Length) throw new Exception(e.at + ": a byte edit keeps its length");
                    for (int j = 0; j < code.Length; j++)
                    {
                        if (exeRaw[at + j] != code[j]) throw new Exception(e.at + ": the exe does not hold " + e.hex + " there");
                        if (!touched.Add(at + j)) throw new Exception(e.at + ": overlaps another edit");
                    }
                    Array.Copy(neo, 0, exeOut, at, neo.Length);
                    edits.Add(new object[] { e.at, Hex(code), Hex(neo) });
                    continue;
                }
                bool ascii = e.ascii != null;
                var enc = ascii ? Encoding.ASCII : Encoding.Unicode;
                int nul = ascii ? 1 : 2;
                var old = enc.GetBytes(ascii ? e.ascii : e.utf16).Concat(new byte[nul]).ToArray();
                var neu = enc.GetBytes(e.to);
                if (ascii && neu.Length != old.Length - nul) throw new Exception(e.at + ": an ASCII string keeps its length");
                int room = Math.Max(old.Length, e.slot);
                if (neu.Length + nul > room) throw new Exception(e.at + ": \"" + e.to + "\" does not fit (" + room + " bytes with its NUL)");
                // the original string, then (when the new one is longer) the slot's zero padding it takes over
                var was = new byte[Math.Max(old.Length, neu.Length + nul)];
                Array.Copy(old, was, old.Length);
                for (int j = 0; j < was.Length; j++) if (exeRaw[at + j] != was[j]) throw new Exception(e.at + ": the exe does not hold \"" + (e.ascii ?? e.utf16) + "\" (and padding) there");
                old = was;
                var put = new byte[old.Length];
                Array.Copy(neu, put, neu.Length);
                for (int j = 0; j < put.Length; j++) if (!touched.Add(at + j)) throw new Exception(e.at + ": overlaps another edit");
                Array.Copy(put, 0, exeOut, at, put.Length);
                edits.Add(new object[] { e.at, Hex(old), Hex(put) });
            }

            // the characters every font must draw: the text, the exe strings and what the name entry can make
            var chars = new SortedSet<int>();
            foreach (var t in ko.Values.Concat(cfg.exe.Where(e => e.utf16 != null).Select(e => e.to)).Concat(new[] { cfg.hero ?? "", nameChars }))
                foreach (char c in t) if (c >= 0x20) chars.Add(c);
            Directory.CreateDirectory(Path.Combine(outDir, "fonts"));
            var donors = new Dictionary<string, TtFont>();
            var cmaps = new Dictionary<string, HashSet<int>>();
            var built = new Dictionary<string, TtFont>();
            foreach (var kv in cfg.fonts)
            {
                var entry = list.First(e => e.Name == kv.Key + ".DAT");
                var font = TtFont.Parse(RdCrypt.Decrypt(Zip.Data(entry)));
                TtFont donor;
                if (!donors.TryGetValue(kv.Value.donor, out donor))
                {
                    string dp = Path.Combine(repo, kv.Value.donor);
                    if (!File.Exists(dp)) throw new Exception("missing donor font " + dp);
                    donors[kv.Value.donor] = donor = TtFont.Parse(File.ReadAllBytes(dp));
                }
                var p = kv.Value;
                double s = (double)font.Upm / donor.Upm * (p.scale == 0 ? 1 : p.scale), sh = Math.Tan(p.italic_deg * Math.PI / 180);
                double dx = p.dx * font.Upm, dy = p.dy * font.Upm, adv = p.advance == 0 ? 1 : p.advance;
                int before = font.Glyf.Count, maxPts = 0, maxCont = 0;
                foreach (int cp in chars)
                {
                    int dg;
                    if (font.Cmap.ContainsKey(cp) || !donor.Cmap.TryGetValue(cp, out dg)) continue;
                    var ints = donor.Outline(dg, 0).Select(con => con.Select(pt => new[] {
                        (int)Math.Round(s * pt.X + sh * s * pt.Y + dx), (int)Math.Round(s * pt.Y + dy), pt.On ? 1 : 0 }).ToList()).ToList();
                    int x0, y0, x1, y1, np;
                    font.Glyf.Add(TtFont.Encode(ints, out x0, out y0, out x1, out y1, out np));
                    font.Adv.Add((int)Math.Round(donor.Adv[dg] * s * adv)); font.Lsb.Add(x0);
                    font.Cmap[cp] = font.Glyf.Count - 1;
                    maxPts = Math.Max(maxPts, np); maxCont = Math.Max(maxCont, ints.Count);
                }
                var ttf = font.Write(maxPts, maxCont);
                File.WriteAllBytes(Path.Combine(outDir, "fonts", kv.Key + ".ttf"), ttf);
                var encd = RdCrypt.Encrypt(ttf);
                if (!RdCrypt.Decrypt(encd).SequenceEqual(ttf)) throw new Exception(kv.Key + ": encryption round trip");
                var check = TtFont.Parse(ttf);
                built[kv.Key] = check;
                cmaps[kv.Key] = new HashSet<int>(check.Cmap.Keys);
                Zip.Set(entry, encd);
                Console.WriteLine("{0}: +{1} glyphs ({2} in all), {3:F1} KB", kv.Key, font.Glyf.Count - before, font.Glyf.Count, ttf.Length / 1024.0);
            }

            // every character of a row must be in the fonts, unless the English row has it too (the game draws it itself)
            foreach (var kv in ko)
            {
                string en = doc.Rows[kv.Key].Fields[1];
                foreach (char c in kv.Value.Distinct())
                    if (c >= 0x20 && en.IndexOf(c) < 0 && cmaps.Values.Any(m => !m.Contains(c)))
                        errors.Add(string.Format("{0}: U+{1:X4} {2} is in no font", doc.Rows[kv.Key].Addr, (int)c, c));
            }
            // lines centred with leading blanks (the first screen): the Korean line's middle goes where the English
            // line's middle is, by the advances of the font as built (the sheet's blanks were counted for another font)
            if (cfg.centre != null && cfg.centre.rows != null)
            {
                TtFont cf;
                if (!built.TryGetValue(cfg.centre.font ?? "", out cf)) throw new Exception("centre: no font " + cfg.centre.font);
                double sp = Width(cf, " ", errors);
                foreach (var addr in cfg.centre.rows)
                {
                    int i = doc.Rows.FindIndex(r => r.Addr == addr);
                    if (i < 0 || !ko.ContainsKey(i)) { errors.Add(addr + ": centre: not a translated row"); continue; }
                    var enL = doc.Rows[i].Fields[1].Split('\n'); var koL = ko[i].Split('\n');
                    if (enL.Length != koL.Length) { errors.Add(addr + ": centre: the Korean has " + koL.Length + " lines, the English " + enL.Length); continue; }
                    for (int l = 0; l < enL.Length; l++)
                    {
                        string et = enL[l].Trim(' '), kt = koL[l].Trim(' ');
                        int el = enL[l].Length - enL[l].TrimStart(' ').Length, kl = koL[l].Length - koL[l].TrimStart(' ').Length;
                        if (et.Length == 0 || kt.Length == 0 || el == 0) continue;
                        double mid = el * sp + Width(cf, et, errors) / 2, kw = Width(cf, kt, errors);
                        int n = Math.Max(0, (int)Math.Round((mid - kw / 2) / sp));
                        Console.WriteLine("  centre {0} line {1}: {2} -> {3} blanks before \"{4}\" (middle {5:F2} em, English {6:F2} em; was {7:F2} em)",
                            addr, l + 1, kl, n, kt, (n * sp + kw / 2) / cf.Upm, mid / cf.Upm, (kl * sp + kw / 2) / cf.Upm);
                        koL[l] = new string(' ', n) + koL[l].TrimStart(' ');
                    }
                    ko[i] = string.Join("\n", koL);
                }
            }

            if (errors.Count > 0)
            {
                foreach (var e in errors.Take(60)) Console.Error.WriteLine("  " + e);
                throw new Exception(errors.Count + " problems");
            }
            int col = Array.IndexOf(TsvDoc.Cols, cfg.column ?? "JP");
            if (col < 0) throw new Exception("column: " + cfg.column + " is not a column of translate.txt");
            foreach (var kv in ko) { var row = doc.Rows[kv.Key]; row.Fields[col] = kv.Value; row.Quoted[col] = true; }
            // rows with nothing to translate: the column shows what the English one shows (the translated mode would
            // otherwise draw the Japanese field with fonts that have no kana)
            if (col != 1) foreach (int i in blank) { var row = doc.Rows[i]; row.Fields[col] = row.Fields[1]; row.Quoted[col] = row.Quoted[1]; }
            var newTt = doc.Dump();
            Zip.Set(tt, newTt);
            Console.WriteLine("translate.txt: {0} column = Korean in {1} rows ({2} rows with no text, {3} fixes from {4})", TsvDoc.Cols[col], ko.Count, blank.Count, nfix, cfg.fixes ?? "-");

            // the subtitle under the title logo
            if (cfg.title != null)
            {
                var img = list.First(e => e.Name == cfg.title.entry);
                var canvas = Zip.Data(list.First(e => e.Name == (cfg.title.canvas ?? cfg.title.entry)));
                var png = Title.Render(cfg.title, Zip.Data(list.First(e => e.Name == cfg.title.like)), canvas, Path.Combine(repo, cfg.title.font_file), Path.Combine(report, "rd_title.png"));
                Zip.Set(img, png);
                Console.WriteLine("{0}: \"{1}\" ({2} bytes, SHA-256 {3})", cfg.title.entry, cfg.title.text, png.Length, Sha256(png));
            }

            Directory.CreateDirectory(outDir);
            var dat = Zip.Write(list);
            var back = Zip.Read(dat);
            if (!TsvDoc.Parse(Zip.Data(back.First(e => e.Name == "translate.txt"))).Dump().SequenceEqual(newTt)) throw new Exception("the written radicaldreamers.dat does not read back");
            foreach (var e in back) Zip.Data(e);
            File.WriteAllBytes(Path.Combine(outDir, "radicaldreamers.dat"), dat);
            File.WriteAllBytes(Path.Combine(outDir, "RADICALDREAMERS.exe"), exeOut);
            var spec = new Dictionary<string, object> {
                { "exe", "RADICALDREAMERS.exe" }, { "original_sha256", Sha256(exeRaw) }, { "patched_sha256", Sha256(exeOut) },
                { "legacy_config_keys", cfg.legacy_config_keys ?? new List<string>() }, { "edits", edits } };
            File.WriteAllText(Path.Combine(outDir, "rd_exe_patch.json"), new System.Web.Script.Serialization.JavaScriptSerializer().Serialize(spec), new UTF8Encoding(false));
            Console.WriteLine("-> {0} ({1:F1} MB, SHA-256 {2})", Path.Combine(outDir, "radicaldreamers.dat"), dat.Length / 1e6, Sha256(dat));
            Console.WriteLine("-> {0} ({1} edits, SHA-256 {2})", Path.Combine(outDir, "rd_exe_patch.json"), edits.Count, Sha256(exeOut));
            return 0;
        }

        // every entry, the fonts decrypted (.otf / .ttf next to the .DAT), and a round-trip check of translate.txt
        static int Unpack(string dat, string dir)
        {
            var raw = File.ReadAllBytes(dat);
            Console.WriteLine("{0}: {1} bytes, SHA-256 {2}", dat, raw.Length, Sha256(raw));
            var list = Zip.Read(raw);
            if (!Zip.Write(list).SequenceEqual(raw)) Console.WriteLine("  note: the ZIP does not rebuild byte for byte");
            Directory.CreateDirectory(dir);
            foreach (var e in list)
            {
                var d = Zip.Data(e);
                File.WriteAllBytes(Path.Combine(dir, e.Name), d);
                if (e.Name.EndsWith("FONT.DAT") || e.Name.StartsWith("ENFONT"))
                {
                    var p = RdCrypt.Decrypt(d);
                    File.WriteAllBytes(Path.Combine(dir, Path.GetFileNameWithoutExtension(e.Name) + (p[0] == 'O' ? ".otf" : ".ttf")), p);
                }
                if (e.Name == "translate.txt")
                {
                    var doc = TsvDoc.Parse(d);
                    Console.WriteLine("  translate.txt: {0} rows, round trip {1}", doc.Rows.Count, doc.Dump().SequenceEqual(d) ? "exact" : "DIFFERS");
                }
            }
            return 0;
        }

        // experiment: one column's fields replaced from a UTF-8 file of "addr<TAB>text" lines (\n = newline)
        static int ColTest(string dat, string col, string edits, string outDat)
        {
            int ci = Array.IndexOf(TsvDoc.Cols, col);
            var list = Zip.Read(File.ReadAllBytes(dat));
            var e = list.First(x => x.Name == "translate.txt");
            var doc = TsvDoc.Parse(Zip.Data(e));
            var byAddr = doc.Rows.ToDictionary(r => r.Addr);
            int n = 0;
            foreach (var line in File.ReadAllLines(edits, Encoding.UTF8))
            {
                if (line.Length == 0 || line[0] == '#') continue;
                var c = line.Split(new[] { '\t' }, 2);
                var r = byAddr[c[0]];
                r.Fields[ci] = c[1].Replace("\\n", "\n"); r.Quoted[ci] = true; n++;
            }
            Zip.Set(e, doc.Dump());
            File.WriteAllBytes(outDat, Zip.Write(list));
            Console.WriteLine("{0} {1} fields replaced -> {2}", n, col, outDat);
            return 0;
        }
    }
}
