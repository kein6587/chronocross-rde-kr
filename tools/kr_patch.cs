// kr_patch.cs: the patch's changes to the game's archives, made on the player's PC from the player's own files.
//
// What the patch changes are members of ZIP archives the game already has: data\lang.dat (text), data\font.dat (fonts),
// data\radicaldreamers.dat (RADICAL DREAMERS) and, for OpenCross, a small hd.dat of images from the game's data\hd.dat.
// The package carries none of these files. For each member it changes it carries a delta against the player's own
// member: runs to copy from it, and the bytes that are new (the Korean text, the Hangul glyphs and their metrics, the
// Korean pixels). Both ends are checked: the original member by size, CRC-32 and SHA-256 before anything is made, the
// made member by SHA-256.
//
// A member is compared decoded: a PNG image as its unfiltered scanlines (written back with the new image's own header,
// chunks and row filters, so that only its deflate stream can differ from the build's), RADICAL DREAMERS' fonts
// (*FONT*.DAT) decrypted (RdCrypt), anything else as it is.
//
//   kr_patch.exe make <patch> <name> replace|only <original archive> <new archive>
//       replace  the output is the original with each member that differs in <new archive> replaced (<new archive> has
//                the original's members in the original's order); the other members are copied from the player's
//                archive as they are
//       only     the output holds the members of <new archive> alone, each made from the original's member of its name
//   kr_patch.exe apply <patch> <original archive> <out archive>
//       exit 0 made, 2 the original is not the one the patch was made for, 1 any other error.
//       A line "@ <done> <total> <member>" after each member it makes (the installer's progress bar).
//   kr_patch.exe compare <archive> <archive>
//       the same members in the same order with the same content (PNG images: the same pixels, header and chunks)
//
// .NET Framework 4.5 or later, C# 5 (csc.exe): the installer compiles this file on the player's PC.
using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;
using System.Web.Script.Serialization;

namespace KrPatch
{
    // the player's file is not the original the patch was made for (exit 2)
    class Mismatch : Exception { public Mismatch(string m) : base(m) { } }

    static class Util
    {
        static readonly uint[] crcTable = CrcTable();

        static uint[] CrcTable()
        {
            var t = new uint[256];
            for (uint n = 0; n < 256; n++)
            {
                uint c = n;
                for (int k = 0; k < 8; k++) c = (c & 1) != 0 ? 0xEDB88320u ^ (c >> 1) : c >> 1;
                t[n] = c;
            }
            return t;
        }

        public static uint CrcUpdate(uint c, byte[] d, int at, int n)
        {
            for (int i = at, end = at + n; i < end; i++) c = crcTable[(c ^ d[i]) & 0xFF] ^ (c >> 8);
            return c;
        }

        public static uint Crc(byte[] d) { return CrcUpdate(0xFFFFFFFFu, d, 0, d.Length) ^ 0xFFFFFFFFu; }

        public static string Sha(byte[] d)
        {
            using (var s = new SHA256CryptoServiceProvider()) return Hex(s.ComputeHash(d));
        }

        public static string Hex(byte[] b)
        {
            var sb = new StringBuilder(b.Length * 2);
            foreach (var x in b) sb.Append(x.ToString("X2"));
            return sb.ToString();
        }

        public static byte[] Unhex(string h)
        {
            var b = new byte[h.Length / 2];
            for (int i = 0; i < b.Length; i++) b[i] = Convert.ToByte(h.Substring(2 * i, 2), 16);
            return b;
        }

        public static byte[] Inflate(byte[] src, int at, int len, long size)
        {
            if (size < 0 || size > int.MaxValue) throw new Exception("a member of " + size + " bytes is too large");
            var d = new byte[size];
            using (var s = new DeflateStream(new MemoryStream(src, at, len), CompressionMode.Decompress))
            {
                int got = 0;
                while (got < d.Length)
                {
                    int n = s.Read(d, got, d.Length - got);
                    if (n <= 0) break;
                    got += n;
                }
                if (got != d.Length) throw new Mismatch("deflate data ends early");
            }
            return d;
        }

        public static byte[] Deflate(byte[] d)
        {
            using (var m = new MemoryStream())
            {
                using (var s = new DeflateStream(m, CompressionLevel.Optimal, true)) s.Write(d, 0, d.Length);
                return m.ToArray();
            }
        }

        public static bool Same(byte[] a, byte[] b)
        {
            if (a.Length != b.Length) return false;
            for (int i = 0; i < a.Length; i++) if (a[i] != b[i]) return false;
            return true;
        }

        public static long L(object o) { return Convert.ToInt64(o); }
    }

    // ------------------------------------------------------------------ ZIP: read members on demand, write a new archive
    class Entry
    {
        public string Name;
        public byte[] NameBytes, CentralExtra = new byte[0], LocalExtra = new byte[0], Comment = new byte[0];
        public int VersionMade = 20, VersionNeeded = 20, Flags, Method, Time, Date, InternalAttr;
        public uint Crc, CompSize, Size, ExternalAttr, LocalOffset;
        public long DataOffset = -1;
        public Entry Copy() { return (Entry)MemberwiseClone(); }
    }

    class ZipIn : IDisposable
    {
        public readonly string FilePath;
        public readonly List<Entry> Entries = new List<Entry>();
        readonly FileStream fs;

        public ZipIn(string path)
        {
            FilePath = path;
            fs = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.Read, 1 << 16);
            long len = fs.Length;
            int tail = (int)Math.Min(len, 22 + 0xFFFF);
            var t = ReadAt(len - tail, tail);
            int eocd = -1;
            for (int i = tail - 22; i >= 0; i--) if (BitConverter.ToUInt32(t, i) == 0x06054B50) { eocd = i; break; }
            if (eocd < 0) throw new Mismatch(path + ": not a ZIP archive");
            int n = BitConverter.ToUInt16(t, eocd + 10);
            uint cdSize = BitConverter.ToUInt32(t, eocd + 12), cdOff = BitConverter.ToUInt32(t, eocd + 16);
            if (n == 0xFFFF || cdSize == 0xFFFFFFFF || cdOff == 0xFFFFFFFF) throw new Exception(path + ": ZIP64 archives are not handled");
            if ((long)cdOff + cdSize > len) throw new Mismatch(path + ": bad end of central directory");
            var cd = ReadAt(cdOff, (int)cdSize);
            int p = 0;
            for (int k = 0; k < n; k++)
            {
                if (p + 46 > cd.Length || BitConverter.ToUInt32(cd, p) != 0x02014B50) throw new Mismatch(path + ": bad central directory");
                var e = new Entry();
                e.VersionMade = BitConverter.ToUInt16(cd, p + 4); e.VersionNeeded = BitConverter.ToUInt16(cd, p + 6);
                e.Flags = BitConverter.ToUInt16(cd, p + 8); e.Method = BitConverter.ToUInt16(cd, p + 10);
                e.Time = BitConverter.ToUInt16(cd, p + 12); e.Date = BitConverter.ToUInt16(cd, p + 14);
                e.Crc = BitConverter.ToUInt32(cd, p + 16); e.CompSize = BitConverter.ToUInt32(cd, p + 20); e.Size = BitConverter.ToUInt32(cd, p + 24);
                int nl = BitConverter.ToUInt16(cd, p + 28), xl = BitConverter.ToUInt16(cd, p + 30), cl = BitConverter.ToUInt16(cd, p + 32);
                e.InternalAttr = BitConverter.ToUInt16(cd, p + 36); e.ExternalAttr = BitConverter.ToUInt32(cd, p + 38);
                e.LocalOffset = BitConverter.ToUInt32(cd, p + 42);
                if (p + 46 + nl + xl + cl > cd.Length) throw new Mismatch(path + ": bad central directory");
                e.NameBytes = Sub(cd, p + 46, nl);
                e.Name = ((e.Flags & 0x800) != 0 ? Encoding.UTF8 : Encoding.GetEncoding(437)).GetString(e.NameBytes);
                e.CentralExtra = Sub(cd, p + 46 + nl, xl); e.Comment = Sub(cd, p + 46 + nl + xl, cl);
                if (e.CompSize == 0xFFFFFFFF || e.Size == 0xFFFFFFFF || e.LocalOffset == 0xFFFFFFFF) throw new Exception(path + ": ZIP64 archives are not handled");
                Entries.Add(e);
                p += 46 + nl + xl + cl;
            }
        }

        static byte[] Sub(byte[] b, int at, int n) { var r = new byte[n]; Array.Copy(b, at, r, 0, n); return r; }

        byte[] ReadAt(long at, int n)
        {
            var b = new byte[n];
            fs.Position = at;
            int got = 0;
            while (got < n)
            {
                int r = fs.Read(b, got, n - got);
                if (r <= 0) throw new Mismatch(FilePath + ": the file ends early");
                got += r;
            }
            return b;
        }

        // the local header: where the data starts, and its extra field (kept when the member is written again)
        public void Locate(Entry e)
        {
            if (e.DataOffset >= 0) return;
            var h = ReadAt(e.LocalOffset, 30);
            if (BitConverter.ToUInt32(h, 0) != 0x04034B50) throw new Mismatch(FilePath + ": " + e.Name + ": bad local header");
            int nl = BitConverter.ToUInt16(h, 26), xl = BitConverter.ToUInt16(h, 28);
            e.LocalExtra = ReadAt(e.LocalOffset + 30 + nl, xl);
            e.DataOffset = e.LocalOffset + 30 + nl + xl;
        }

        public void CopyRaw(Entry e, Stream o)
        {
            Locate(e);
            fs.Position = e.DataOffset;
            var buf = new byte[1 << 20];
            long left = e.CompSize;
            while (left > 0)
            {
                int r = fs.Read(buf, 0, (int)Math.Min(buf.Length, left));
                if (r <= 0) throw new Mismatch(FilePath + ": the file ends early");
                o.Write(buf, 0, r);
                left -= r;
            }
        }

        // the member's content, its size and CRC-32 checked against the central directory
        public byte[] Data(Entry e)
        {
            Locate(e);
            var raw = ReadAt(e.DataOffset, (int)e.CompSize);
            byte[] d;
            if (e.Method == 0) d = raw;
            else if (e.Method == 8) d = Util.Inflate(raw, 0, raw.Length, e.Size);
            else throw new Exception(FilePath + ": " + e.Name + ": compression method " + e.Method);
            if (d.Length != e.Size || Util.Crc(d) != e.Crc) throw new Mismatch(FilePath + ": " + e.Name + ": its size or CRC-32 does not match its header");
            return d;
        }

        public Dictionary<string, Entry> ByName()
        {
            var d = new Dictionary<string, Entry>(StringComparer.Ordinal);
            foreach (var e in Entries)
            {
                if (d.ContainsKey(e.Name)) throw new Exception(FilePath + ": two members named " + e.Name);
                d[e.Name] = e;
            }
            return d;
        }

        public void Dispose() { fs.Dispose(); }
    }

    class ZipOut : IDisposable
    {
        readonly FileStream fs;
        readonly List<Entry> list = new List<Entry>();

        public ZipOut(string path) { fs = new FileStream(path, FileMode.Create, FileAccess.Write, FileShare.None, 1 << 16); }

        void Local(Entry e)
        {
            if (fs.Position > uint.MaxValue) throw new Exception("the archive would need ZIP64");
            e.LocalOffset = (uint)fs.Position;
            var m = new MemoryStream();
            var w = new BinaryWriter(m);
            w.Write(0x04034B50u); w.Write((ushort)e.VersionNeeded); w.Write((ushort)e.Flags); w.Write((ushort)e.Method);
            w.Write((ushort)e.Time); w.Write((ushort)e.Date); w.Write(e.Crc); w.Write(e.CompSize); w.Write(e.Size);
            w.Write((ushort)e.NameBytes.Length); w.Write((ushort)e.LocalExtra.Length); w.Write(e.NameBytes); w.Write(e.LocalExtra);
            w.Flush();
            m.WriteTo(fs);
            list.Add(e);
        }

        // a member of the player's archive as it is (sizes and CRC-32 in the local header, no data descriptor)
        public void AddRaw(ZipIn src, Entry e)
        {
            src.Locate(e);
            var c = e.Copy();
            c.Flags &= ~8;
            Local(c);
            src.CopyRaw(e, fs);
        }

        public void AddData(Entry template, byte[] data, int method)
        {
            var c = template.Copy();
            c.Flags &= ~8;
            c.Method = method;
            c.Size = (uint)data.Length;
            c.Crc = Util.Crc(data);
            byte[] raw;
            if (method == 8) raw = Util.Deflate(data);
            else if (method == 0) raw = data;
            else throw new Exception(c.Name + ": compression method " + method);
            c.CompSize = (uint)raw.Length;
            if (method == 8 && c.VersionNeeded < 20) c.VersionNeeded = 20;
            Local(c);
            fs.Write(raw, 0, raw.Length);
        }

        public void Finish()
        {
            if (list.Count >= 0xFFFF) throw new Exception("the archive would need ZIP64");
            long cd = fs.Position;
            var m = new MemoryStream();
            var w = new BinaryWriter(m);
            foreach (var e in list)
            {
                w.Write(0x02014B50u); w.Write((ushort)e.VersionMade); w.Write((ushort)e.VersionNeeded); w.Write((ushort)e.Flags); w.Write((ushort)e.Method);
                w.Write((ushort)e.Time); w.Write((ushort)e.Date); w.Write(e.Crc); w.Write(e.CompSize); w.Write(e.Size);
                w.Write((ushort)e.NameBytes.Length); w.Write((ushort)e.CentralExtra.Length); w.Write((ushort)e.Comment.Length);
                w.Write((ushort)0); w.Write((ushort)e.InternalAttr); w.Write(e.ExternalAttr); w.Write(e.LocalOffset);
                w.Write(e.NameBytes); w.Write(e.CentralExtra); w.Write(e.Comment);
            }
            w.Flush();
            long size = m.Length;
            if (cd + size > uint.MaxValue) throw new Exception("the archive would need ZIP64");
            w.Write(0x06054B50u); w.Write((ushort)0); w.Write((ushort)0); w.Write((ushort)list.Count); w.Write((ushort)list.Count);
            w.Write((uint)size); w.Write((uint)cd); w.Write((ushort)0);
            w.Flush();
            m.WriteTo(fs);
            fs.Flush();
        }

        public void Dispose() { fs.Dispose(); }
    }

    // ------------------------------------------------------------------ delta: copy runs of the original + new bytes
    // ops: 1 <varint offset> <varint length> = copy from the original; 2 <varint length> <bytes> = new bytes.
    // Members up to 32 MB (text, images, RADICAL DREAMERS' fonts): every 8-byte string of the original is indexed, and at
    // each byte of the new data the candidates nearest to where the last copy points are tried, the longest kept (a run
    // of at least MinCopy bytes), so that what the original has is copied rather than carried. Larger ones (the
    // spritefonts' textures): the original is indexed by blocks of k bytes at multiples of k, and the run that continues
    // the last copy is tried first. k is 16 bytes or more, by the size of the original alone: a 32-byte record (a glyph's
    // entry in a spritefont's table) holds a whole block of 16 wherever it starts, and so is copied, not carried.
    class DeltaStats
    {
        public long Copied, Added;
        public int Copies, Adds;
        public List<long[]> AddRanges = new List<long[]>();
    }

    static class Delta
    {
        const ulong P = 1099511628211UL;
        const int FineLimit = 32 << 20, FineK = 8, MinCopy = 8, MaxCands = 64, Nice = 4096;

        // the block size for an original of n bytes: 16, up to 64 for the big fonts' textures (an index of a few million
        // blocks)
        static int Block(long n)
        {
            int k = 16;
            while (k < 64 && n / k > (4L << 20)) k *= 2;
            return k;
        }

        public static byte[] Make(byte[] a, byte[] b, DeltaStats st)
        {
            if (a.Length <= FineLimit && b.Length <= FineLimit) return MakeFine(a, b, st);
            return MakeBlocks(a, b, st);
        }

        static int LowerBound(int[] pos, int lo, int hi, long x)
        {
            while (lo < hi)
            {
                int mid = (lo + hi) >> 1;
                if (pos[mid] < x) lo = mid + 1; else hi = mid;
            }
            return lo;
        }

        static int Forward(byte[] a, int ai, byte[] b, int bi, int cap)
        {
            int n = Math.Min(cap, Math.Min(a.Length - ai, b.Length - bi)), x = 0;
            while (x < n && a[ai + x] == b[bi + x]) x++;
            return x;
        }

        static byte[] MakeFine(byte[] a, byte[] b, DeltaStats st)
        {
            const int k = FineK;
            var o = new MemoryStream();
            int n = a.Length - k + 1;
            if (n <= 0 || b.Length < k)
            {
                if (b.Length > 0) Add(o, b, 0, b.Length, st);
                return o.ToArray();
            }
            // every position of the original, grouped by hash slot, each group in ascending order
            int bits = 4;
            while ((1L << bits) < n && bits < 26) bits++;
            int slots = 1 << bits;
            var start = new int[slots + 1];
            var slotOf = new int[n];
            ulong top = 1;
            for (int i = 1; i < k; i++) top *= P;
            ulong h = HashAt(a, 0, k);
            for (int i = 0; i < n; i++)
            {
                int s = Slot(h, bits);
                slotOf[i] = s;
                start[s]++;
                if (i + k < a.Length) h = (h - a[i] * top) * P + a[i + k];
            }
            for (int s = 1; s < slots; s++) start[s] += start[s - 1];
            start[slots] = n;
            var pos = new int[n];
            for (int i = n - 1; i >= 0; i--) pos[--start[slotOf[i]]] = i;
            slotOf = null;

            int j = 0, lit = 0;
            long diag = 0;          // where the last copy points: the new data at j against the original at j + diag
            ulong hj = 0;
            bool have = false;
            while (j + k <= b.Length)
            {
                if (!have) { hj = HashAt(b, j, k); have = true; }
                int s = Slot(hj, bits), g0 = start[s], g1 = start[s + 1];
                int best = -1, bestLen = 0;
                if (g0 < g1)
                {
                    long exp = j + diag;
                    int hi = LowerBound(pos, g0, g1, exp), lo = hi - 1;
                    for (int tried = 0; tried < MaxCands && (lo >= g0 || hi < g1); tried++)
                    {
                        int c;
                        if (hi >= g1) c = pos[lo--];
                        else if (lo < g0) c = pos[hi++];
                        else if (exp - pos[lo] <= pos[hi] - exp) c = pos[lo--];
                        else c = pos[hi++];
                        if (bestLen > 0 && (c + bestLen >= a.Length || j + bestLen >= b.Length || a[c + bestLen] != b[j + bestLen])) continue;
                        int len = Forward(a, c, b, j, Nice);
                        if (len > bestLen) { best = c; bestLen = len; if (len >= Nice) break; }
                    }
                }
                if (bestLen >= k)
                {
                    int ai = best, bi = j;
                    while (bi > lit && ai > 0 && a[ai - 1] == b[bi - 1]) { ai--; bi--; }
                    int ae = best + bestLen, be = j + bestLen;
                    while (be < b.Length && ae < a.Length && a[ae] == b[be]) { ae++; be++; }
                    if (be - bi >= MinCopy)
                    {
                        if (bi > lit) Add(o, b, lit, bi - lit, st);
                        o.WriteByte(1); Var(o, ai); Var(o, be - bi);
                        st.Copies++; st.Copied += be - bi;
                        diag = (long)ai - bi;
                        j = be; lit = be; have = false;
                        continue;
                    }
                }
                if (have && j + k < b.Length) hj = (hj - b[j] * top) * P + b[j + k];
                else have = false;
                j++;
            }
            if (lit < b.Length) Add(o, b, lit, b.Length - lit, st);
            return o.ToArray();
        }

        // bytes of the new data, outside the copies, that lie in a run of `w` or more bytes also found in the original
        public static long Leftover(byte[] a, byte[] b, DeltaStats st, int w)
        {
            int n = a.Length - w + 1;
            if (n <= 0) return 0;
            var hs = new ulong[n];
            ulong top = 1;
            for (int i = 1; i < w; i++) top *= P;
            ulong h = HashAt(a, 0, w);
            for (int i = 0; i < n; i++)
            {
                hs[i] = h;
                if (i + w < a.Length) h = (h - a[i] * top) * P + a[i + w];
            }
            Array.Sort(hs);
            long found = 0;
            foreach (var r in st.AddRanges)
            {
                int at = (int)r[0], end = (int)(r[0] + r[1]);
                if (end - at < w) continue;
                int covered = at;
                h = HashAt(b, at, w);
                for (int p = at; p + w <= end; p++)
                {
                    if (Array.BinarySearch(hs, h) >= 0)
                    {
                        int from = Math.Max(p, covered);
                        found += p + w - from;
                        covered = p + w;
                    }
                    if (p + w < end) h = (h - b[p] * top) * P + b[p + w];
                }
            }
            return found;
        }

        static ulong HashAt(byte[] d, int at, int k)
        {
            ulong h = 0;
            for (int i = 0; i < k; i++) h = h * P + d[at + i];
            return h;
        }

        static int Slot(ulong h, int bits) { return (int)((h * 0x9E3779B97F4A7C15UL) >> (64 - bits)); }

        static bool Eq(byte[] a, int i, byte[] b, int j, int k)
        {
            for (int x = 0; x < k; x++) if (a[i + x] != b[j + x]) return false;
            return true;
        }

        static void Var(Stream o, long v)
        {
            while (v >= 0x80) { o.WriteByte((byte)(v | 0x80)); v >>= 7; }
            o.WriteByte((byte)v);
        }

        static long ReadVar(byte[] d, ref int p)
        {
            long v = 0;
            int s = 0;
            while (true)
            {
                if (p >= d.Length) throw new Exception("bad delta (varint)");
                byte x = d[p++];
                v |= (long)(x & 0x7F) << s;
                if (x < 0x80) return v;
                s += 7;
                if (s > 56) throw new Exception("bad delta (varint)");
            }
        }

        static void Add(Stream o, byte[] b, int at, int n, DeltaStats st)
        {
            o.WriteByte(2); Var(o, n); o.Write(b, at, n);
            st.Adds++; st.Added += n; st.AddRanges.Add(new long[] { at, n });
        }

        static byte[] MakeBlocks(byte[] a, byte[] b, DeltaStats st)
        {
            int k = Block(a.Length);
            int blocks = a.Length / k;
            int bits = 4;
            while ((1L << bits) < 2L * blocks + 1) bits++;
            int mask = (1 << bits) - 1;
            var keys = new ulong[1 << bits];
            var vals = new int[1 << bits];      // offset + 1, 0 = empty
            for (int blk = 0; blk < blocks; blk++)
            {
                int pos = blk * k;
                ulong h = HashAt(a, pos, k);
                int s = Slot(h, bits);
                while (vals[s] != 0 && keys[s] != h) s = (s + 1) & mask;
                if (vals[s] == 0) { keys[s] = h; vals[s] = pos + 1; }
            }
            ulong top = 1;
            for (int i = 1; i < k; i++) top *= P;
            var o = new MemoryStream();
            int j = 0, lit = 0;
            long diag = long.MinValue;
            ulong hj = 0;
            bool have = false;
            while (j + k <= b.Length)
            {
                int cand = -1;
                if (diag != long.MinValue)
                {
                    long c = j + diag;
                    if (c >= 0 && c + k <= a.Length && Eq(a, (int)c, b, j, k)) cand = (int)c;
                }
                if (cand < 0 && blocks > 0)
                {
                    if (!have) { hj = HashAt(b, j, k); have = true; }
                    int s = Slot(hj, bits);
                    while (vals[s] != 0)
                    {
                        if (keys[s] == hj)
                        {
                            int pos = vals[s] - 1;
                            if (Eq(a, pos, b, j, k)) cand = pos;
                            break;
                        }
                        s = (s + 1) & mask;
                    }
                }
                if (cand >= 0)
                {
                    int ai = cand, bi = j;
                    while (bi > lit && ai > 0 && a[ai - 1] == b[bi - 1]) { ai--; bi--; }
                    int ae = cand + k, be = j + k;
                    while (be < b.Length && ae < a.Length && a[ae] == b[be]) { ae++; be++; }
                    if (bi > lit) Add(o, b, lit, bi - lit, st);
                    o.WriteByte(1); Var(o, ai); Var(o, be - bi);
                    st.Copies++; st.Copied += be - bi;
                    diag = (long)ai - bi;
                    j = be; lit = be; have = false;
                    continue;
                }
                if (have && j + k < b.Length) hj = (hj - b[j] * top) * P + b[j + k];
                else have = false;
                j++;
            }
            if (lit < b.Length) Add(o, b, lit, b.Length - lit, st);
            return o.ToArray();
        }

        public static byte[] Apply(byte[] a, byte[] ops, long size)
        {
            if (size < 0 || size > int.MaxValue) throw new Exception("a member of " + size + " bytes is too large");
            var b = new byte[size];
            int p = 0;
            long o = 0;
            while (p < ops.Length)
            {
                byte t = ops[p++];
                if (t == 1)
                {
                    long at = ReadVar(ops, ref p), n = ReadVar(ops, ref p);
                    if (at + n > a.Length || o + n > b.Length) throw new Exception("bad delta (copy)");
                    Buffer.BlockCopy(a, (int)at, b, (int)o, (int)n);
                    o += n;
                }
                else if (t == 2)
                {
                    long n = ReadVar(ops, ref p);
                    if (p + n > ops.Length || o + n > b.Length) throw new Exception("bad delta (new bytes)");
                    Buffer.BlockCopy(ops, p, b, (int)o, (int)n);
                    p += (int)n;
                    o += n;
                }
                else throw new Exception("bad delta (op " + t + ")");
            }
            if (o != b.Length) throw new Exception("bad delta (length)");
            return b;
        }
    }

    // ------------------------------------------------------------------ PNG: unfiltered scanlines and back (non-interlaced)
    class PngImage
    {
        public byte[] Ihdr, Filters, Pixels;
        public int W, H, Depth, Color, Bpp, RowBytes;
        public List<KeyValuePair<string, byte[]>> Before = new List<KeyValuePair<string, byte[]>>();   // chunks before IDAT
        public List<KeyValuePair<string, byte[]>> After = new List<KeyValuePair<string, byte[]>>();    // after it
    }

    static class Png
    {
        static readonly byte[] Sig = { 137, 80, 78, 71, 13, 10, 26, 10 };

        public static bool Is(byte[] f)
        {
            if (f.Length < 8) return false;
            for (int i = 0; i < 8; i++) if (f[i] != Sig[i]) return false;
            return true;
        }

        static int BE(byte[] b, int p) { return (b[p] << 24) | (b[p + 1] << 16) | (b[p + 2] << 8) | b[p + 3]; }

        static void PutBE(Stream o, uint v) { o.WriteByte((byte)(v >> 24)); o.WriteByte((byte)(v >> 16)); o.WriteByte((byte)(v >> 8)); o.WriteByte((byte)v); }

        // W, H and the row layout from IHDR
        public static void Layout(PngImage img)
        {
            var h = img.Ihdr;
            if (h == null || h.Length != 13) throw new Exception("PNG: bad IHDR");
            img.W = BE(h, 0); img.H = BE(h, 4); img.Depth = h[8]; img.Color = h[9];
            if (img.W <= 0 || img.H <= 0) throw new Exception("PNG: bad size");
            if (h[10] != 0 || h[11] != 0) throw new Exception("PNG: unknown compression or filter method");
            if (h[12] != 0) throw new Exception("PNG: interlaced images are not handled");
            int ch;
            switch (img.Color)
            {
                case 0: ch = 1; break;
                case 2: ch = 3; break;
                case 3: ch = 1; break;
                case 4: ch = 2; break;
                case 6: ch = 4; break;
                default: throw new Exception("PNG: color type " + img.Color);
            }
            long bits = (long)ch * img.Depth;
            img.Bpp = (int)Math.Max(1, bits / 8);
            long row = ((long)img.W * bits + 7) / 8;
            if ((row + 1) * img.H > int.MaxValue) throw new Exception("PNG: too large");
            img.RowBytes = (int)row;
        }

        static int Paeth(int a, int b, int c)
        {
            int p = a + b - c, pa = Math.Abs(p - a), pb = Math.Abs(p - b), pc = Math.Abs(p - c);
            return pa <= pb && pa <= pc ? a : pb <= pc ? b : c;
        }

        static int Predict(int ft, byte[] px, int o, int prev, int x, int bpp)
        {
            int left = x >= bpp ? px[o + x - bpp] : 0;
            int up = prev >= 0 ? px[prev + x] : 0;
            switch (ft)
            {
                case 0: return 0;
                case 1: return left;
                case 2: return up;
                case 3: return (left + up) >> 1;
                case 4: return Paeth(left, up, prev >= 0 && x >= bpp ? px[prev + x - bpp] : 0);
                default: throw new Exception("PNG: filter type " + ft);
            }
        }

        public static PngImage Decode(byte[] f)
        {
            if (!Is(f)) throw new Exception("not a PNG");
            var img = new PngImage();
            var idat = new MemoryStream();
            bool seen = false, end = false;
            int p = 8;
            while (!end)
            {
                if (p + 12 > f.Length) throw new Exception("PNG: no IEND");
                int len = BE(f, p);
                if (len < 0 || p + 12L + len > f.Length) throw new Exception("PNG: bad chunk length");
                string type = Encoding.ASCII.GetString(f, p + 4, 4);
                uint crc = Util.CrcUpdate(0xFFFFFFFFu, f, p + 4, 4 + len) ^ 0xFFFFFFFFu;
                if (crc != (uint)BE(f, p + 8 + len)) throw new Exception("PNG: bad CRC in " + type);
                var data = new byte[len];
                Array.Copy(f, p + 8, data, 0, len);
                p += 12 + len;
                if (type == "IHDR") img.Ihdr = data;
                else if (type == "IDAT") { if (end) throw new Exception("PNG: IDAT after IEND"); idat.Write(data, 0, len); seen = true; }
                else if (type == "IEND") end = true;
                else (seen ? img.After : img.Before).Add(new KeyValuePair<string, byte[]>(type, data));
            }
            if (!seen) throw new Exception("PNG: no IDAT");
            Layout(img);
            var z = idat.ToArray();
            if (z.Length < 2 || (z[0] & 15) != 8 || ((z[0] << 8) | z[1]) % 31 != 0 || (z[1] & 0x20) != 0) throw new Exception("PNG: bad zlib header");
            int stride = img.RowBytes + 1;
            var raw = Util.Inflate(z, 2, z.Length - 2, (long)stride * img.H);
            img.Filters = new byte[img.H];
            img.Pixels = new byte[img.RowBytes * img.H];
            for (int y = 0; y < img.H; y++)
            {
                int ft = raw[y * stride];
                img.Filters[y] = (byte)ft;
                int o = y * img.RowBytes, s = y * stride + 1, prev = y > 0 ? o - img.RowBytes : -1;
                for (int x = 0; x < img.RowBytes; x++) img.Pixels[o + x] = (byte)(raw[s + x] + Predict(ft, img.Pixels, o, prev, x, img.Bpp));
            }
            return img;
        }

        static uint Adler32(byte[] d)
        {
            uint a = 1, b = 0;
            int i = 0;
            while (i < d.Length)
            {
                int n = Math.Min(5552, d.Length - i);
                for (int k = 0; k < n; k++) { a += d[i++]; b += a; }
                a %= 65521; b %= 65521;
            }
            return (b << 16) | a;
        }

        static void Chunk(Stream o, string type, byte[] data)
        {
            var t = Encoding.ASCII.GetBytes(type);
            PutBE(o, (uint)data.Length);
            o.Write(t, 0, 4);
            o.Write(data, 0, data.Length);
            PutBE(o, Util.CrcUpdate(Util.CrcUpdate(0xFFFFFFFFu, t, 0, 4), data, 0, data.Length) ^ 0xFFFFFFFFu);
        }

        // pixels -> PNG with the header, chunks and row filters of `meta`
        public static byte[] Encode(PngImage meta, byte[] px)
        {
            if (px.Length != meta.RowBytes * meta.H || meta.Filters.Length != meta.H) throw new Exception("PNG: pixels do not fit the header");
            int stride = meta.RowBytes + 1;
            var f = new byte[stride * meta.H];
            for (int y = 0; y < meta.H; y++)
            {
                int ft = meta.Filters[y], o = y * meta.RowBytes, prev = y > 0 ? o - meta.RowBytes : -1;
                f[y * stride] = (byte)ft;
                for (int x = 0; x < meta.RowBytes; x++) f[y * stride + 1 + x] = (byte)(px[o + x] - Predict(ft, px, o, prev, x, meta.Bpp));
            }
            byte[] z;
            using (var m = new MemoryStream())
            {
                m.WriteByte(0x78); m.WriteByte(0x9C);
                using (var d = new DeflateStream(m, CompressionLevel.Optimal, true)) d.Write(f, 0, f.Length);
                PutBE(m, Adler32(f));
                z = m.ToArray();
            }
            using (var o = new MemoryStream())
            {
                o.Write(Sig, 0, 8);
                Chunk(o, "IHDR", meta.Ihdr);
                foreach (var c in meta.Before) Chunk(o, c.Key, c.Value);
                Chunk(o, "IDAT", z);
                foreach (var c in meta.After) Chunk(o, c.Key, c.Value);
                Chunk(o, "IEND", new byte[0]);
                return o.ToArray();
            }
        }

        public static bool SameChunks(List<KeyValuePair<string, byte[]>> a, List<KeyValuePair<string, byte[]>> b)
        {
            if (a.Count != b.Count) return false;
            for (int i = 0; i < a.Count; i++) if (a[i].Key != b[i].Key || !Util.Same(a[i].Value, b[i].Value)) return false;
            return true;
        }
    }

    // ------------------------------------------------------------------ RADICAL DREAMERS' font container cipher
    // seed (16 bytes in RADICALDREAMERS.exe .rdata) -> eight LE u16 words folded by a running XOR -> GUID-style string
    // -> SHA-256 -> AES-128-CBC key = digest[0..16), IV = digest[16..32), PKCS#7 padding
    // (from shk-game-kr-translation/chronocross-kr tools/rdcrypt.py, MIT; the same as tools\rd_kr.cs)
    static class RdCrypt
    {
        static readonly byte[] Seed = { 0x48, 0xdb, 0x6d, 0x9b, 0x2d, 0x5f, 0x3b, 0x10, 0xf1, 0xe6, 0x89, 0x25, 0x0f, 0xe9, 0xb8, 0x4d };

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

    // ------------------------------------------------------------------ make / apply / compare
    static class Program
    {
        const string Magic = "KRPATCH1";

        static JavaScriptSerializer Json() { var j = new JavaScriptSerializer(); j.MaxJsonLength = int.MaxValue; return j; }

        static string CodecOf(string archive, string member, byte[] od, byte[] nd)
        {
            if (member.EndsWith(".png", StringComparison.OrdinalIgnoreCase) && Png.Is(od) && Png.Is(nd)) return "png";
            if (string.Equals(archive, "radicaldreamers.dat", StringComparison.OrdinalIgnoreCase) &&
                Regex.IsMatch(Path.GetFileName(member), @"^\w*FONT\w*\.DAT$", RegexOptions.IgnoreCase)) return "rdcrypt";
            return "raw";
        }

        static Dictionary<string, object> PngMeta(PngImage i)
        {
            var d = new Dictionary<string, object>();
            d["ihdr"] = Util.Hex(i.Ihdr);
            d["filters"] = Convert.ToBase64String(i.Filters);
            d["before"] = i.Before.Select(c => (object)new object[] { c.Key, Convert.ToBase64String(c.Value) }).ToList();
            d["after"] = i.After.Select(c => (object)new object[] { c.Key, Convert.ToBase64String(c.Value) }).ToList();
            return d;
        }

        static PngImage PngFrom(Dictionary<string, object> d)
        {
            var i = new PngImage();
            i.Ihdr = Util.Unhex((string)d["ihdr"]);
            i.Filters = Convert.FromBase64String((string)d["filters"]);
            foreach (object[] c in (object[])d["before"]) i.Before.Add(new KeyValuePair<string, byte[]>((string)c[0], Convert.FromBase64String((string)c[1])));
            foreach (object[] c in (object[])d["after"]) i.After.Add(new KeyValuePair<string, byte[]>((string)c[0], Convert.FromBase64String((string)c[1])));
            Png.Layout(i);
            if (i.Filters.Length != i.H) throw new Exception("PNG: one filter per row expected");
            return i;
        }

        // What a text member's new bytes (UTF-8, or UTF-16LE with a BOM) still have of the original: Japanese letters
        // (kana other than the dot U+30FB and the bar U+30FC, which the Korean text uses too; kanji) and runs of 16 bytes
        // or more also found in the original member
        static string Audit(string member, byte[] a, byte[] b, DeltaStats st)
        {
            string ext = Path.GetExtension(member).ToLowerInvariant();
            if (ext != ".csv" && ext != ".txt") return "";
            bool utf16 = b.Length >= 2 && b[0] == 0xFF && b[1] == 0xFE;
            long kana = 0, kanji = 0;
            foreach (var r in st.AddRanges)
            {
                long at = r[0], end = r[0] + r[1];
                if (utf16)
                {
                    for (long i = at + (at & 1); i + 1 < end; i += 2)
                    {
                        int c = b[i] | (b[i + 1] << 8);
                        if (c >= 0x3040 && c <= 0x30FF && c != 0x30FB && c != 0x30FC) kana++;
                        else if (c >= 0x4E00 && c <= 0x9FFF) kanji++;
                    }
                }
                else
                {
                    for (long i = at; i + 2 < end; i++)
                    {
                        if (b[i] == 0xE3 && b[i + 1] >= 0x81 && b[i + 1] <= 0x83 && !(b[i + 1] == 0x83 && (b[i + 2] == 0xBB || b[i + 2] == 0xBC))) kana++;
                        else if (b[i] >= 0xE4 && b[i] <= 0xE9 && (b[i + 1] & 0xC0) == 0x80 && (b[i + 2] & 0xC0) == 0x80) kanji++;
                    }
                }
            }
            return string.Format("; in the new bytes: {0} kana, {1} kanji, {2:N0} bytes in 16-byte runs of the original",
                kana, kanji, Delta.Leftover(a, b, st, 16));
        }

        static int Make(string patchPath, string name, string mode, string origPath, string newPath)
        {
            if (mode != "replace" && mode != "only") throw new Exception("mode: replace or only");
            var members = new List<object>();
            var blobs = new MemoryStream();
            long copied = 0, added = 0, before = 0;
            using (var orig = new ZipIn(origPath))
            using (var neu = new ZipIn(newPath))
            {
                var byName = orig.ByName();
                neu.ByName();
                if (mode == "replace" && !orig.Entries.Select(e => e.Name).SequenceEqual(neu.Entries.Select(e => e.Name)))
                    throw new Exception("replace: " + newPath + " must have the members of " + origPath + " in the same order");
                foreach (var ne in neu.Entries)
                {
                    Entry oe;
                    if (!byName.TryGetValue(ne.Name, out oe)) throw new Exception(ne.Name + ": no member of that name in " + origPath);
                    if (mode == "replace" && oe.Crc == ne.Crc && oe.Size == ne.Size) continue;
                    var od = orig.Data(oe);
                    var nd = neu.Data(ne);
                    string codec = CodecOf(name, ne.Name, od, nd);
                    PngImage ni = null;
                    byte[] a, b;
                    if (codec == "png") { a = Png.Decode(od).Pixels; ni = Png.Decode(nd); b = ni.Pixels; }
                    else if (codec == "rdcrypt")
                    {
                        a = RdCrypt.Decrypt(od); b = RdCrypt.Decrypt(nd);
                        if (!Util.Same(RdCrypt.Encrypt(b), nd)) throw new Exception(ne.Name + ": encrypting it again does not give the same bytes");
                    }
                    else { a = od; b = nd; }
                    var st = new DeltaStats();
                    var ops = Delta.Make(a, b, st);
                    if (!Util.Same(Delta.Apply(a, ops, b.Length), b)) throw new Exception(ne.Name + ": the delta does not give the member back");
                    var m = new Dictionary<string, object>();
                    m["name"] = ne.Name; m["from"] = oe.Name; m["codec"] = codec;
                    m["method"] = ne.Method; m["time"] = ne.Time; m["date"] = ne.Date;
                    m["src_size"] = (long)od.Length; m["src_crc"] = oe.Crc.ToString("X8"); m["src_sha256"] = Util.Sha(od);
                    m["size"] = (long)b.Length; m["sha256"] = Util.Sha(b);
                    if (codec == "png")
                    {
                        var back = Png.Decode(Png.Encode(ni, b));
                        if (!Util.Same(back.Pixels, b) || !Util.Same(back.Ihdr, ni.Ihdr) || !Png.SameChunks(back.Before, ni.Before) ||
                            !Png.SameChunks(back.After, ni.After) || !Util.Same(back.Filters, ni.Filters))
                            throw new Exception(ne.Name + ": the PNG written again does not read back the same");
                        m["png"] = PngMeta(ni);
                    }
                    else m["out_sha256"] = Util.Sha(nd);
                    var blob = Util.Deflate(ops);
                    m["blob"] = blobs.Length; m["blob_len"] = (long)blob.Length; m["ops_len"] = (long)ops.Length;
                    m["copied"] = st.Copied; m["added"] = st.Added;
                    blobs.Write(blob, 0, blob.Length);
                    members.Add(m);
                    copied += st.Copied; added += st.Added; before += b.Length;
                    Console.WriteLine("  {0,-36} {1,-7} {2,11:N0} -> {3,11:N0}: copied {4,11:N0} ({5} runs), new {6,10:N0} -> {7,10:N0} in the patch{8}",
                        ne.Name, codec, a.Length, b.Length, st.Copied, st.Copies, st.Added, blob.Length, Audit(ne.Name, a, b, st));
                }
            }
            if (members.Count == 0) throw new Exception("nothing differs: no patch to make");
            var header = new Dictionary<string, object>();
            header["format"] = 1; header["name"] = name; header["mode"] = mode; header["members"] = members;
            var json = Encoding.UTF8.GetBytes(Json().Serialize(header));
            using (var f = new FileStream(patchPath, FileMode.Create, FileAccess.Write))
            {
                f.Write(Encoding.ASCII.GetBytes(Magic), 0, 8);
                f.Write(BitConverter.GetBytes(json.Length), 0, 4);
                f.Write(json, 0, json.Length);
                blobs.WriteTo(f);
            }
            Console.WriteLine("{0}: {1} members ({2}), {3:N0} bytes made of {4:N0} copied and {5:N0} new; patch {6:N0} bytes",
                name, members.Count, mode, before, copied, added, new FileInfo(patchPath).Length);
            return 0;
        }

        // the member the patch describes, made from the player's member e
        static byte[] Build(Dictionary<string, object> m, ZipIn orig, Entry e, byte[] f, int blobBase)
        {
            string name = (string)m["name"], codec = (string)m["codec"];
            var src = orig.Data(e);
            if (Util.Sha(src) != (string)m["src_sha256"]) throw new Mismatch(orig.FilePath + ": " + e.Name + " is not the original the patch was made for");
            byte[] a;
            PngImage meta = null;
            if (codec == "png") { a = Png.Decode(src).Pixels; meta = PngFrom((Dictionary<string, object>)m["png"]); }
            else if (codec == "rdcrypt") a = RdCrypt.Decrypt(src);
            else if (codec == "raw") a = src;
            else throw new Exception(name + ": unknown codec " + codec);
            var ops = Util.Inflate(f, blobBase + (int)Util.L(m["blob"]), (int)Util.L(m["blob_len"]), Util.L(m["ops_len"]));
            var b = Delta.Apply(a, ops, Util.L(m["size"]));
            if (Util.Sha(b) != (string)m["sha256"]) throw new Exception(name + ": what was made does not match the patch");
            if (codec == "raw") return b;
            if (codec == "rdcrypt")
            {
                var enc = RdCrypt.Encrypt(b);
                if (Util.Sha(enc) != (string)m["out_sha256"]) throw new Exception(name + ": the encrypted font does not match the patch");
                return enc;
            }
            var png = Png.Encode(meta, b);
            if (!Util.Same(Png.Decode(png).Pixels, b)) throw new Exception(name + ": the PNG written does not read back");
            return png;
        }

        static int Apply(string patchPath, string origPath, string outPath)
        {
            var f = File.ReadAllBytes(patchPath);
            if (f.Length < 12 || Encoding.ASCII.GetString(f, 0, 8) != Magic) throw new Exception(patchPath + ": not a patch file");
            int jl = BitConverter.ToInt32(f, 8);
            var header = (Dictionary<string, object>)Json().DeserializeObject(Encoding.UTF8.GetString(f, 12, jl));
            if (Util.L(header["format"]) != 1) throw new Exception(patchPath + ": patch format " + header["format"]);
            int blobBase = 12 + jl;
            string mode = (string)header["mode"];
            var members = ((object[])header["members"]).Cast<Dictionary<string, object>>().ToList();
            bool ok = false;
            try
            {
                using (var orig = new ZipIn(origPath))
                {
                    var byName = orig.ByName();
                    // every original member first, by its header: a wrong original stops before anything is made
                    foreach (var m in members)
                    {
                        Entry e;
                        if (!byName.TryGetValue((string)m["from"], out e)) throw new Mismatch(origPath + ": no member " + m["from"]);
                        if (e.Size != Util.L(m["src_size"]) || e.Crc.ToString("X8") != (string)m["src_crc"])
                            throw new Mismatch(origPath + ": " + e.Name + " is not the original the patch was made for");
                    }
                    int done = 0, total = members.Count;
                    using (var z = new ZipOut(outPath))
                    {
                        if (mode == "replace")
                        {
                            var byFrom = new Dictionary<string, Dictionary<string, object>>(StringComparer.Ordinal);
                            foreach (var m in members) byFrom.Add((string)m["from"], m);
                            foreach (var e in orig.Entries)
                            {
                                Dictionary<string, object> m;
                                if (!byFrom.TryGetValue(e.Name, out m)) { z.AddRaw(orig, e); continue; }
                                orig.Locate(e);
                                var data = Build(m, orig, e, f, blobBase);
                                var t = e.Copy();
                                t.Time = (int)Util.L(m["time"]); t.Date = (int)Util.L(m["date"]);
                                z.AddData(t, data, (int)Util.L(m["method"]));
                                Console.WriteLine("@ {0} {1} {2}", ++done, total, e.Name);
                            }
                        }
                        else if (mode == "only")
                        {
                            foreach (var m in members)
                            {
                                var e = byName[(string)m["from"]];
                                var data = Build(m, orig, e, f, blobBase);
                                var t = new Entry();
                                t.Name = (string)m["name"];
                                bool ascii = t.Name.All(c => c < 0x80);
                                t.NameBytes = (ascii ? Encoding.ASCII : Encoding.UTF8).GetBytes(t.Name);
                                if (!ascii) t.Flags |= 0x800;
                                t.Time = (int)Util.L(m["time"]); t.Date = (int)Util.L(m["date"]);
                                z.AddData(t, data, (int)Util.L(m["method"]));
                                Console.WriteLine("@ {0} {1} {2}", ++done, total, t.Name);
                            }
                        }
                        else throw new Exception(patchPath + ": mode " + mode);
                        z.Finish();
                    }
                }
                ok = true;
            }
            finally { if (!ok && File.Exists(outPath)) File.Delete(outPath); }
            return 0;
        }

        static int Compare(string aPath, string bPath)
        {
            int bad = 0;
            using (var a = new ZipIn(aPath))
            using (var b = new ZipIn(bPath))
            {
                if (!a.Entries.Select(e => e.Name).SequenceEqual(b.Entries.Select(e => e.Name)))
                {
                    Console.WriteLine("!! the members or their order differ");
                    return 1;
                }
                int images = 0;
                for (int i = 0; i < a.Entries.Count; i++)
                {
                    Entry ea = a.Entries[i], eb = b.Entries[i];
                    if (ea.Crc == eb.Crc && ea.Size == eb.Size) continue;
                    var da = a.Data(ea);
                    var db = b.Data(eb);
                    if (Png.Is(da) && Png.Is(db))
                    {
                        PngImage ia = Png.Decode(da), ib = Png.Decode(db);
                        if (Util.Same(ia.Ihdr, ib.Ihdr) && Util.Same(ia.Pixels, ib.Pixels) && Util.Same(ia.Filters, ib.Filters) &&
                            Png.SameChunks(ia.Before, ib.Before) && Png.SameChunks(ia.After, ib.After)) { images++; continue; }
                    }
                    Console.WriteLine("!! {0} differs", ea.Name);
                    bad++;
                }
                Console.WriteLine("{0} members: {1} differ{2}", a.Entries.Count, bad,
                    images > 0 ? string.Format("; {0} PNG images differ in their deflate stream only (the same header, chunks, filters and pixels)", images) : "");
            }
            return bad == 0 ? 0 : 1;
        }

        static int Main(string[] args)
        {
            try
            {
                if (args.Length == 6 && args[0] == "make") return Make(args[1], args[2], args[3], args[4], args[5]);
                if (args.Length == 4 && args[0] == "apply") return Apply(args[1], args[2], args[3]);
                if (args.Length == 3 && args[0] == "compare") return Compare(args[1], args[2]);
                Console.WriteLine("usage: kr_patch make <patch> <name> replace|only <original archive> <new archive>");
                Console.WriteLine("       kr_patch apply <patch> <original archive> <out archive>");
                Console.WriteLine("       kr_patch compare <archive> <archive>");
                return 1;
            }
            catch (Mismatch e) { Console.WriteLine("!! " + e.Message); return 2; }
            catch (Exception e) { Console.WriteLine("!! " + e); return 1; }
        }
    }
}
