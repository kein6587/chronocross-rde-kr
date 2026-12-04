// movie_kr.cs: Korean text for the RDE movies with Japanese text burned in (a01op, b28end, final). OpenCross plays
// mods/<mod>/<name>_jp.mp4 in place of movie.dat's <name>_jp.bk2 (docs/formats/movies.md of OpenCross).
//
// The patch ships no movie: the installer compiles this file on the player's PC (.NET Framework csc.exe, x86) and runs
// its `install` command, which makes the mp4 files from the game's own movie.dat. What the package carries instead is
// <name>.layers: the Korean lines as drawn here by `build` (letter and outline coverage, 8 bits a pixel, and where they
// go), with the size and CRC-32 of the six language versions they were made for. So the player needs no fonts, and
// gets the frames `build` made: `install` checks that movie.dat holds the same six files and that it finds the
// Japanese lines where `build` found them, and stops otherwise (the movies then stay Japanese).
//
// Every language version has its own text on the picture, so there is no clean picture. As tools/movie_poem.py did
// for the opening, per stanza:
//   1. each language's text area: letter (dark) and outline (white) pixels that differ from every other language over
//      the stanza's reference frames, plus pixels that stay dark or white over its `full` frames next to its text,
//      grown by the soft edge;
//   2. under the Japanese text area each pixel takes the mean of the languages with no text there; the pixels every
//      language covers are filled by diffusion, warm-started from the previous frame;
//   3. each Japanese line's opacity per frame is measured against that background, and the Korean line
//      (text/movie_kr.tsv) is drawn at the Japanese line's place with that opacity.
// Unlike movie_poem.py: the six versions are decoded with the game's own bink2w32.dll (so this is an x86 program) and
// their colours mapped to what OpenCross shows for a Bink frame; the Japanese lines are found from the Japanese frame
// alone (black pixels with the white outline on both sides; the other languages' letters often sit on the same
// pixels, and the letters of `final` are black on a black picture); the opacity is measured on the letters where the
// picture is bright and on the outline where it is dark; the Korean lines are GDI+ glyph outlines; and the frames go
// straight to Media Foundation (H.264 + AAC with the Japanese movie's sound).
//
//   movie_kr.exe <game dir> <bk2 dir> <config.json> <movie_kr.tsv> <out dir> <report dir> <movie> timeline
//   movie_kr.exe <game dir> <bk2 dir> <config.json> <movie_kr.tsv> <out dir> <report dir> <movie> build [--no-encode]
//       -> <out dir>/<movie>_jp.mp4, <out dir>/<movie>.layers, reports. tools/movie_kr.ps1 extracts the bk2 files,
//          compiles this file and runs it.
//   movie_kr.exe install <game dir> <package dir> <out dir> <work dir> <movie> [<movie> ...]
//       -> <out dir>/<movie>_jp.mp4 from <game dir>/data/movie.dat, <package dir>/movie_kr.json and
//          <package dir>/<movie>.layers. The language versions are copied into <work dir> for the time they are needed.
//          Prints "@ <movie> <percent>" as it goes and "!! <reason>" when it stops. Exit code: 0 done, 2 movie.dat is
//          not the one the layers were made for, 3 Windows has no H.264 encoder (Media Foundation), 1 anything else.
//   --hashes <file>: a hash of every finished frame, one a line (to compare `install` with `build`).
// Everything goes to standard output (Windows PowerShell turns a native program's error stream into errors).
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading.Tasks;
using System.Web.Script.Serialization;

namespace MovieKr
{
    // ------------------------------------------------------------------------------------------------ configuration
    public class Config
    {
        public List<string> langs { get; set; }
        public List<double> colour_map { get; set; }   // 3 x 4, bink2w32 RGB -> OpenCross RGB
        public List<MovieConf> movies { get; set; }
    }

    public class MovieConf
    {
        public string name { get; set; }
        public string font { get; set; }
        public double size_target { get; set; }    // Hangul ink height / Japanese letter height
        public int right_limit { get; set; }
        public int stroke { get; set; }
        public List<double> replace { get; set; }  // Japanese line opacity at which its rebuilt picture starts / is whole
        public int bitrate { get; set; }           // mean bit rate of the unconstrained VBR
        public int quality { get; set; }           // instead: the encoder's quality mode, 1..100
        public List<StanzaConf> stanzas { get; set; }
        public List<int> preview { get; set; }
    }

    public class StanzaConf
    {
        public List<int> frames { get; set; }   // first, last frame (0-based) the Korean text may show
        public List<int> refs { get; set; }     // frames whose text makes up the text areas
        public List<int> full { get; set; }     // frames where every line shows in every language
        public List<List<int>> keep { get; set; }   // boxes x0, y0, x1, y1 where the Japanese picture stays as it is
    }

    // ------------------------------------------------------------------------------------------------ Bink 2
    static class Bink
    {
        const string D = "bink2w32.dll";
        [DllImport(D, EntryPoint = "_BinkOpen@8", CharSet = CharSet.Ansi)] public static extern IntPtr Open(string name, uint flags);
        [DllImport(D, EntryPoint = "_BinkClose@4")] public static extern void Close(IntPtr bink);
        [DllImport(D, EntryPoint = "_BinkDoFrame@4")] public static extern int DoFrame(IntPtr bink);
        [DllImport(D, EntryPoint = "_BinkNextFrame@4")] public static extern void NextFrame(IntPtr bink);
        [DllImport(D, EntryPoint = "_BinkCopyToBuffer@28")] public static extern int CopyToBuffer(IntPtr bink, IntPtr dest, int pitch, uint height, uint x, uint y, uint flags);
        [DllImport(D, EntryPoint = "_BinkGetError@0")] public static extern IntPtr GetError();
        [DllImport(D, EntryPoint = "_BinkSetSoundTrack@8")] public static extern void SetSoundTrack(uint total, uint[] tracks);
        [DllImport(D, EntryPoint = "_BinkOpenTrack@8")] public static extern IntPtr OpenTrack(IntPtr bink, uint index);
        [DllImport(D, EntryPoint = "_BinkCloseTrack@4")] public static extern void CloseTrack(IntPtr track);
        // dest must be 16-byte aligned (the samples are stored with movdqa); size = room in dest, bytes
        [DllImport(D, EntryPoint = "_BinkGetTrackData@12")] public static extern uint GetTrackData(IntPtr track, IntPtr dest, uint size);
        [DllImport("kernel32.dll", CharSet = CharSet.Unicode)] public static extern bool SetDllDirectory(string path);
        public const uint NoSoundTracks = 0x00004000;   // BINKSNDTRACK with an empty track list: no playback
        public const uint Surface32 = 3, CopyAll = 0x80000000;
        public static string LastError() { return Marshal.PtrToStringAnsi(GetError()); }
    }

    // stops the program with an exit code the installer knows (2 other movie.dat, 3 no encoder)
    sealed class StopException : Exception
    {
        public readonly int Code;
        public StopException(int code, string message) : base(message) { Code = code; }
    }

    // One movie decoded front to back into a BGRX buffer.
    sealed class BinkVideo : IDisposable
    {
        IntPtr handle;
        GCHandle pin;
        public readonly int W, H, Frames;
        public readonly byte[] Bgrx;
        public int Next;

        // frames a second, from the file's header (frame count at 8, size at 0x14, rate at 0x1C / 0x20). The movies are
        // 5000000 / 333333: the mp4 is written at the whole number
        public static int Fps(string path)
        {
            var h = new byte[0x24];
            using (var f = File.OpenRead(path)) if (f.Read(h, 0, h.Length) != h.Length) throw new Exception("not a Bink file: " + path);
            if (h[0] != 'K' || h[1] != 'B' || h[2] != '2') throw new Exception("not a Bink 2 file: " + path);
            double num = BitConverter.ToUInt32(h, 0x1C), den = BitConverter.ToUInt32(h, 0x20);
            if (den == 0) throw new Exception("no frame rate in " + path);
            int fps = (int)Math.Round(num / den);
            if (fps < 1 || Math.Abs(num / den - fps) > 0.01 * fps) throw new Exception(string.Format("frame rate {0}/{1} of {2} is not a whole number", num, den, path));
            return fps;
        }

        public BinkVideo(string path)
        {
            Bink.SetSoundTrack(0, null);
            handle = Bink.Open(path, Bink.NoSoundTracks);
            if (handle == IntPtr.Zero) throw new Exception("BinkOpen " + path + ": " + Bink.LastError());
            W = Marshal.ReadInt32(handle, 0);
            H = Marshal.ReadInt32(handle, 4);
            Frames = Marshal.ReadInt32(handle, 8);
            Bgrx = new byte[W * H * 4];
            pin = GCHandle.Alloc(Bgrx, GCHandleType.Pinned);
        }

        public void Decode()
        {
            Bink.DoFrame(handle);
            Bink.CopyToBuffer(handle, pin.AddrOfPinnedObject(), W * 4, (uint)H, 0, 0, Bink.Surface32 | Bink.CopyAll);
            Bink.NextFrame(handle);
            Next++;
        }

        public void Dispose()
        {
            if (handle != IntPtr.Zero) { Bink.Close(handle); handle = IntPtr.Zero; }
            if (pin.IsAllocated) pin.Free();
        }

        // the first sound track as 16-bit interleaved PCM (null if the movie has none); frame() after every frame
        public static byte[] Sound(string path, out int rate, out int channels, Action frame)
        {
            rate = 0; channels = 0;
            Bink.SetSoundTrack(0, null);
            IntPtr b = Bink.Open(path, Bink.NoSoundTracks);
            if (b == IntPtr.Zero) throw new Exception("BinkOpen " + path + ": " + Bink.LastError());
            try
            {
                int frames = Marshal.ReadInt32(b, 8);
                IntPtr t = Bink.OpenTrack(b, 0);
                if (t == IntPtr.Zero) return null;
                rate = Marshal.ReadInt32(t, 0);
                channels = Marshal.ReadInt32(t, 4);
                int max = Marshal.ReadInt32(t, 8);
                int room = max + 65536;
                IntPtr raw = Marshal.AllocHGlobal(room + 16);
                IntPtr buf = new IntPtr((raw.ToInt64() + 15) & ~15L);
                var tmp = new byte[room];
                var pcm = new MemoryStream();
                for (int f = 0; f < frames; f++)
                {
                    Bink.DoFrame(b);
                    uint n = Bink.GetTrackData(t, buf, (uint)room);
                    if (n > 0) { Marshal.Copy(buf, tmp, 0, (int)n); pcm.Write(tmp, 0, (int)n); }
                    Bink.NextFrame(b);
                    frame();
                }
                Bink.CloseTrack(t);
                Marshal.FreeHGlobal(raw);
                return pcm.ToArray();
            }
            finally { Bink.Close(b); }
        }
    }

    // ------------------------------------------------------------------------------------------------ Media Foundation
    [ComImport, Guid("2cd2d921-c447-44a7-a13c-4adabfc247e3"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    interface IMFAttributes
    {
        void GetItem(); void GetItemType(); void CompareItem(); void Compare(); void GetUINT32(); void GetUINT64();
        void GetDouble(); void GetGUID(); void GetStringLength(); void GetString(); void GetAllocatedString();
        void GetBlobSize(); void GetBlob(); void GetAllocatedBlob(); void GetUnknown(); void SetItem(); void DeleteItem();
        void DeleteAllItems();
        [PreserveSig] int SetUINT32([In, MarshalAs(UnmanagedType.LPStruct)] Guid key, int value);
        [PreserveSig] int SetUINT64([In, MarshalAs(UnmanagedType.LPStruct)] Guid key, long value);
        void SetDouble();
        [PreserveSig] int SetGUID([In, MarshalAs(UnmanagedType.LPStruct)] Guid key, [In, MarshalAs(UnmanagedType.LPStruct)] Guid value);
        void SetString(); void SetBlob(); void SetUnknown(); void LockStore(); void UnlockStore(); void GetCount();
        void GetItemByIndex(); void CopyAllItems();
    }

    [ComImport, Guid("44ae0fa8-ea31-4109-8d2e-4cae4997c555"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    interface IMFMediaType
    {
        void GetItem(); void GetItemType(); void CompareItem(); void Compare(); void GetUINT32(); void GetUINT64();
        void GetDouble(); void GetGUID(); void GetStringLength(); void GetString(); void GetAllocatedString();
        void GetBlobSize(); void GetBlob(); void GetAllocatedBlob(); void GetUnknown(); void SetItem(); void DeleteItem();
        void DeleteAllItems();
        [PreserveSig] int SetUINT32([In, MarshalAs(UnmanagedType.LPStruct)] Guid key, int value);
        [PreserveSig] int SetUINT64([In, MarshalAs(UnmanagedType.LPStruct)] Guid key, long value);
        void SetDouble();
        [PreserveSig] int SetGUID([In, MarshalAs(UnmanagedType.LPStruct)] Guid key, [In, MarshalAs(UnmanagedType.LPStruct)] Guid value);
        void SetString(); void SetBlob(); void SetUnknown(); void LockStore(); void UnlockStore(); void GetCount();
        void GetItemByIndex(); void CopyAllItems();
        void GetMajorType(); void IsCompressedFormat(); void IsEqual(); void GetRepresentation(); void FreeRepresentation();
    }

    [ComImport, Guid("045FA593-8799-42b8-BC8D-8968C6453507"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    interface IMFMediaBuffer
    {
        [PreserveSig] int Lock(out IntPtr buffer, out int maxLength, out int currentLength);
        [PreserveSig] int Unlock();
        void GetCurrentLength();
        [PreserveSig] int SetCurrentLength(int length);
        void GetMaxLength();
    }

    [ComImport, Guid("c40a00f2-b93a-4d80-ae8c-5a1c634f58e4"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    interface IMFSample
    {
        void GetItem(); void GetItemType(); void CompareItem(); void Compare(); void GetUINT32(); void GetUINT64();
        void GetDouble(); void GetGUID(); void GetStringLength(); void GetString(); void GetAllocatedString();
        void GetBlobSize(); void GetBlob(); void GetAllocatedBlob(); void GetUnknown(); void SetItem(); void DeleteItem();
        void DeleteAllItems(); void SetUINT32(); void SetUINT64(); void SetDouble(); void SetGUID(); void SetString();
        void SetBlob(); void SetUnknown(); void LockStore(); void UnlockStore(); void GetCount(); void GetItemByIndex();
        void CopyAllItems();
        void GetSampleFlags(); void SetSampleFlags(); void GetSampleTime();
        [PreserveSig] int SetSampleTime(long time);
        void GetSampleDuration();
        [PreserveSig] int SetSampleDuration(long duration);
        void GetBufferCount(); void GetBufferByIndex(); void ConvertToContiguousBuffer();
        [PreserveSig] int AddBuffer(IMFMediaBuffer buffer);
        void RemoveBufferByIndex(); void RemoveAllBuffers(); void GetTotalLength(); void CopyToBuffer();
    }

    [ComImport, Guid("3137f1cd-fe5e-4805-a5d8-fb477448cb3d"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    interface IMFSinkWriter
    {
        [PreserveSig] int AddStream(IMFMediaType target, out int index);
        [PreserveSig] int SetInputMediaType(int index, IMFMediaType input, IMFAttributes encodingParameters);
        [PreserveSig] int BeginWriting();
        [PreserveSig] int WriteSample(int index, IMFSample sample);
        void SendStreamTick(); void PlaceMarker(); void NotifyEndOfSegment(); void Flush();
        [PreserveSig] int DoFinalize();
        void GetServiceForStream(); void GetStatistics();
    }

    static class MF
    {
        public static readonly Guid MajorType = new Guid("48eba18e-f8c9-4687-bf11-0a74c9f96a8f");
        public static readonly Guid Subtype = new Guid("f7e34c9a-42e8-4714-b74b-cb29d72c35e5");
        public static readonly Guid AvgBitrate = new Guid("20332624-fb0d-4d9e-bd0d-cbf6786c102e");
        public static readonly Guid InterlaceMode = new Guid("e2724bb8-e676-4806-b4b2-a8d6efb44ccd");
        public static readonly Guid FrameSize = new Guid("1652c33d-d6b2-4012-b834-72030849a37d");
        public static readonly Guid FrameRate = new Guid("c459a2e8-3d2c-4e44-b132-fee5156c7bb0");
        public static readonly Guid PixelAspect = new Guid("c6376a1e-8d0a-4027-be45-6d9a0ad39bb6");
        public static readonly Guid Mpeg2Profile = new Guid("ad76a80b-2d5c-4e0b-b375-64e520137036");
        public static readonly Guid AudioChannels = new Guid("37e48bf5-645e-4c5b-89de-ada9e29b696a");
        public static readonly Guid AudioRate = new Guid("5faeeae7-0290-4c31-9e8a-c534f68d9dba");
        public static readonly Guid AudioBits = new Guid("f2deb57f-40fa-4764-aa33-ed4f2d1ff669");
        public static readonly Guid AudioBytesPerSecond = new Guid("1aab75c8-cfef-451c-ab95-ac034b8e1731");
        public static readonly Guid AudioBlockAlign = new Guid("322de230-9eeb-43bd-ab7a-ff412251541d");
        public static readonly Guid RateControlMode = new Guid("1c0608e9-370c-4710-8a58-cb6181c42423");
        public static readonly Guid MeanBitRate = new Guid("f7222374-2144-4815-b550-a37f8e12ee52");
        public static readonly Guid Quality = new Guid("fcbf57a3-7ea5-4b0c-9644-69b40c39c391");
        public static readonly Guid GopSize = new Guid("95f31b26-95a4-41aa-9303-246a7fc6eef1");
        public static readonly Guid BPictureCount = new Guid("8d390aac-dc5c-4200-b57f-814d04babab2");
        public static readonly Guid QualityVsSpeed = new Guid("98332df8-03cd-476b-89fa-3f9e442dec9f");
        public static readonly Guid Video = new Guid("73646976-0000-0010-8000-00AA00389B71");
        public static readonly Guid Audio = new Guid("73647561-0000-0010-8000-00AA00389B71");
        public static readonly Guid H264 = new Guid("34363248-0000-0010-8000-00AA00389B71");
        public static readonly Guid NV12 = new Guid("3231564E-0000-0010-8000-00AA00389B71");
        public static readonly Guid AAC = new Guid("00001610-0000-0010-8000-00AA00389B71");
        public static readonly Guid PCM = new Guid("00000001-0000-0010-8000-00AA00389B71");

        [DllImport("mfplat.dll", ExactSpelling = true)] public static extern int MFStartup(int version, int flags);
        [DllImport("mfplat.dll", ExactSpelling = true)] public static extern int MFShutdown();
        [DllImport("mfplat.dll", ExactSpelling = true)] public static extern int MFCreateMediaType(out IMFMediaType type);
        [DllImport("mfplat.dll", ExactSpelling = true)] public static extern int MFCreateAttributes(out IMFAttributes attributes, int size);
        [DllImport("mfplat.dll", ExactSpelling = true)] public static extern int MFCreateSample(out IMFSample sample);
        [DllImport("mfplat.dll", ExactSpelling = true)] public static extern int MFCreateMemoryBuffer(int maxLength, out IMFMediaBuffer buffer);
        [DllImport("mfreadwrite.dll", ExactSpelling = true, CharSet = CharSet.Unicode)]
        public static extern int MFCreateSinkWriterFromURL(string url, IntPtr byteStream, IMFAttributes attributes, out IMFSinkWriter writer);

        public static void Check(int hr, string what)
        {
            if (hr < 0) throw new Exception(string.Format("{0} failed: 0x{1:X8}", what, hr));
        }

        public static long Pack(int hi, int lo) { return ((long)hi << 32) | (uint)lo; }
    }

    // H.264 (High, no B frames) + AAC in an MP4 (moov after the samples: OpenCross reads a mod movie seekably)
    sealed class Mp4Writer
    {
        readonly IMFSinkWriter writer;
        readonly int video, audio = -1;

        // Windows without Media Foundation or its H.264 / AAC encoders (the N and KN editions without the Media Feature
        // Pack) fails here: exit code 3
        public static Mp4Writer Open(string path, int width, int height, int fps, int bitrate, int quality, int rate, int channels)
        {
            try { return new Mp4Writer(path, width, height, fps, bitrate, quality, rate, channels); }
            catch (StopException) { throw; }
            catch (Exception e) { throw new StopException(3, "Windows cannot encode H.264 + AAC here (Media Foundation): " + e.Message); }
        }

        // the encoder is there: tried before the slow work
        public static void Try(string path, int width, int height, int fps, int bitrate, int quality)
        {
            var w = Open(path, width, height, fps, bitrate, quality, 44100, 2);
            try { Marshal.ReleaseComObject(w.writer); MF.MFShutdown(); } catch { }
            try { File.Delete(path); } catch { }
        }

        Mp4Writer(string path, int width, int height, int fps, int bitrate, int quality, int rate, int channels)
        {
            MF.Check(MF.MFStartup(0x00020070, 0), "MFStartup");
            IMFAttributes wa;
            MF.Check(MF.MFCreateAttributes(out wa, 4), "MFCreateAttributes");
            // MF_SINK_WRITER_DISABLE_THROTTLING stays off: WriteSample has to wait when the frames come faster than the
            // encoder takes them. With the wait switched off they piled up in the sink writer, a frame of memory each,
            // and this 32-bit process ran out of memory part-way through the opening (`install`, where nothing else
            // slows the frames down; `build` hashes and reports on every frame and never got that far ahead).
            MF.Check(MF.MFCreateSinkWriterFromURL(path, IntPtr.Zero, wa, out writer), "MFCreateSinkWriterFromURL");

            IMFMediaType vo = NewType(MF.Video, MF.H264);
            vo.SetUINT32(MF.AvgBitrate, bitrate);
            vo.SetUINT32(MF.InterlaceMode, 2);
            vo.SetUINT64(MF.FrameSize, MF.Pack(width, height));
            vo.SetUINT64(MF.FrameRate, MF.Pack(fps, 1));
            vo.SetUINT64(MF.PixelAspect, MF.Pack(1, 1));
            vo.SetUINT32(MF.Mpeg2Profile, 100);
            MF.Check(writer.AddStream(vo, out video), "AddStream(video)");
            IMFMediaType vi = NewType(MF.Video, MF.NV12);
            vi.SetUINT32(MF.InterlaceMode, 2);
            vi.SetUINT64(MF.FrameSize, MF.Pack(width, height));
            vi.SetUINT64(MF.FrameRate, MF.Pack(fps, 1));
            vi.SetUINT64(MF.PixelAspect, MF.Pack(1, 1));
            IMFAttributes ep;
            MF.Check(MF.MFCreateAttributes(out ep, 6), "MFCreateAttributes");
            if (quality > 0) { ep.SetUINT32(MF.RateControlMode, 3); ep.SetUINT32(MF.Quality, quality); }
            else { ep.SetUINT32(MF.RateControlMode, 2); ep.SetUINT32(MF.MeanBitRate, bitrate); }   // unconstrained VBR
            ep.SetUINT32(MF.GopSize, 2 * fps);
            ep.SetUINT32(MF.BPictureCount, 0);
            ep.SetUINT32(MF.QualityVsSpeed, 100);
            int hr = writer.SetInputMediaType(video, vi, ep);
            if (hr < 0)
            {
                Console.WriteLine("encoder rejected the VBR settings (0x{0:X8}); using its defaults", hr);
                MF.Check(writer.SetInputMediaType(video, vi, null), "SetInputMediaType(video)");
            }
            if (rate > 0)
            {
                IMFMediaType ao = NewType(MF.Audio, MF.AAC);
                ao.SetUINT32(MF.AudioChannels, channels);
                ao.SetUINT32(MF.AudioRate, rate);
                ao.SetUINT32(MF.AudioBits, 16);
                ao.SetUINT32(MF.AudioBytesPerSecond, 24000);   // 192 kbit/s
                MF.Check(writer.AddStream(ao, out audio), "AddStream(audio)");
                IMFMediaType ai = NewType(MF.Audio, MF.PCM);
                ai.SetUINT32(MF.AudioChannels, channels);
                ai.SetUINT32(MF.AudioRate, rate);
                ai.SetUINT32(MF.AudioBits, 16);
                ai.SetUINT32(MF.AudioBlockAlign, channels * 2);
                ai.SetUINT32(MF.AudioBytesPerSecond, rate * channels * 2);
                MF.Check(writer.SetInputMediaType(audio, ai, null), "SetInputMediaType(audio)");
            }
            MF.Check(writer.BeginWriting(), "BeginWriting");
        }

        static IMFMediaType NewType(Guid major, Guid sub)
        {
            IMFMediaType t;
            MF.Check(MF.MFCreateMediaType(out t), "MFCreateMediaType");
            MF.Check(t.SetGUID(MF.MajorType, major), "SetGUID(major)");
            MF.Check(t.SetGUID(MF.Subtype, sub), "SetGUID(subtype)");
            return t;
        }

        void Write(int stream, byte[] data, int offset, int count, long time, long duration)
        {
            IMFMediaBuffer buf;
            MF.Check(MF.MFCreateMemoryBuffer(count, out buf), "MFCreateMemoryBuffer");
            IntPtr p; int max, cur;
            MF.Check(buf.Lock(out p, out max, out cur), "Lock");
            Marshal.Copy(data, offset, p, count);
            MF.Check(buf.Unlock(), "Unlock");
            MF.Check(buf.SetCurrentLength(count), "SetCurrentLength");
            IMFSample s;
            MF.Check(MF.MFCreateSample(out s), "MFCreateSample");
            MF.Check(s.AddBuffer(buf), "AddBuffer");
            MF.Check(s.SetSampleTime(time), "SetSampleTime");
            MF.Check(s.SetSampleDuration(duration), "SetSampleDuration");
            MF.Check(writer.WriteSample(stream, s), "WriteSample");
            Marshal.ReleaseComObject(s);
            Marshal.ReleaseComObject(buf);
        }

        public void Video(byte[] nv12, long time, long duration) { Write(video, nv12, 0, nv12.Length, time, duration); }

        public void Audio(byte[] pcm, int offset, int count, long time, long duration)
        {
            if (audio >= 0 && count > 0) Write(audio, pcm, offset, count, time, duration);
        }

        public void Finish()
        {
            MF.Check(writer.DoFinalize(), "Finalize");
            Marshal.ReleaseComObject(writer);
            MF.MFShutdown();
        }
    }

    // ------------------------------------------------------------------------------------------------ analysis
    sealed class Band { public int Top, Bottom, Left, Right; }

    // One Korean line as drawn: black letters with a white outline. Fill and Stroke are what <movie>.layers keeps
    // (GDI+ coverage of the letters, and of the letters with the outline's pen around them); the rest follows from them.
    sealed class Layer
    {
        public int X0, Y0, W, H;
        public byte[] Fill, Stroke;
        public float[] A;     // opacity per pixel
        public float[] Rgb;   // R, G, B per pixel

        public void Bake()
        {
            int n = W * H;
            var s = new float[n];
            for (int i = 0; i < n; i++) s[i] = Stroke[i] / 255f;
            A = Img.Blur(s, W, H, 0.6);
            Rgb = new float[n * 3];
            for (int i = 0; i < n; i++)
            {
                float k = Fill[i] / 255f;
                Rgb[3 * i] = (1 - k) * 255 + 12 * k;
                Rgb[3 * i + 1] = (1 - k) * 255 + 10 * k;
                Rgb[3 * i + 2] = (1 - k) * 255 + 10 * k;
            }
        }
    }

    sealed class Line
    {
        public Band Band;
        public int[] Letter;  // opacity probes: black letter pixels (seen on a bright picture)
        public int[] Rim;     //   and white outline pixels (seen on a dark picture)
        public int[] Area;    // Japanese text-area pixels owned by this line
        public float[] Probe; // room for what the probes read in one frame (Background)
        public string Text;
        public Layer Layer;
    }

    sealed class Stanza
    {
        public StanzaConf Conf;
        public int First, Last;
        public bool[] F, Known, U;
        public bool[][] Clean;          // per language (index 0 = Japanese unused)
        public int Bx0, By0, Bx1, By1;  // box of F
        public int[] UIdx;
        public List<Line> Lines = new List<Line>();
        public float[] Bg;              // R, G, B per pixel, kept between frames (warm start of the fill)
        public bool Started;
        // accumulators while analysing
        public bool[][] Acc, Dark, White;
        public bool[] JpInk;            // Japanese letter pixels over the reference frames (line boxes)
        public List<byte[][]> RefFrames = new List<byte[][]>();
    }

    static class Img
    {
        public static bool[] Dilate(bool[] m, int W, int H, int k)
        {
            int r = k / 2;
            var h = new bool[W * H];
            var o = new bool[W * H];
            var ps = new int[Math.Max(W, H) + 1];
            for (int y = 0; y < H; y++)
            {
                int b = y * W;
                for (int x = 0; x < W; x++) ps[x + 1] = ps[x] + (m[b + x] ? 1 : 0);
                for (int x = 0; x < W; x++) h[b + x] = ps[Math.Min(W, x + r + 1)] - ps[Math.Max(0, x - r)] > 0;
            }
            for (int x = 0; x < W; x++)
            {
                for (int y = 0; y < H; y++) ps[y + 1] = ps[y] + (h[y * W + x] ? 1 : 0);
                for (int y = 0; y < H; y++) o[y * W + x] = ps[Math.Min(H, y + r + 1)] - ps[Math.Max(0, y - r)] > 0;
            }
            return o;
        }

        public static bool[] Or(bool[] a, bool[] b) { var o = new bool[a.Length]; for (int i = 0; i < a.Length; i++) o[i] = a[i] | b[i]; return o; }

        // pixels with a `wall` pixel within r on both sides along their row, or on both sides along their column
        public static bool[] Enclosed(bool[] wall, int W, int H, int r)
        {
            var o = new bool[W * H];
            var ps = new int[Math.Max(W, H) + 1];
            for (int y = 0; y < H; y++)
            {
                int b = y * W;
                for (int x = 0; x < W; x++) ps[x + 1] = ps[x] + (wall[b + x] ? 1 : 0);
                for (int x = 0; x < W; x++)
                    if (ps[x] - ps[Math.Max(0, x - r)] > 0 && ps[Math.Min(W, x + r + 1)] - ps[x + 1] > 0) o[b + x] = true;
            }
            for (int x = 0; x < W; x++)
            {
                for (int y = 0; y < H; y++) ps[y + 1] = ps[y] + (wall[y * W + x] ? 1 : 0);
                for (int y = 0; y < H; y++)
                    if (ps[y] - ps[Math.Max(0, y - r)] > 0 && ps[Math.Min(H, y + r + 1)] - ps[y + 1] > 0) o[y * W + x] = true;
            }
            return o;
        }

        public static int Count(bool[] m) { int c = 0; foreach (bool v in m) if (v) c++; return c; }

        // per language in `set`: dark (max < 80) or white (min > 180) pixels that differ (max channel > 40) from every
        // other language of the set
        public static bool[][] TextPixels(byte[][] f, int[] set, int n)
        {
            var res = new bool[f.Length][];
            foreach (int l in set) res[l] = new bool[n];
            const int Parts = 64;
            Parallel.For(0, Parts, part =>
            {
                for (int i = (int)((long)n * part / Parts), end = (int)((long)n * (part + 1) / Parts); i < end; i++)
                {
                    int o = i * 4;
                    foreach (int l in set)
                    {
                        byte[] a = f[l];
                        int b0 = a[o], g0 = a[o + 1], r0 = a[o + 2];
                        int mx = Math.Max(r0, Math.Max(g0, b0)), mn = Math.Min(r0, Math.Min(g0, b0));
                        if (!(mx < 80 || mn > 180)) continue;
                        bool odd = true;
                        foreach (int k in set)
                        {
                            if (k == l) continue;
                            byte[] c = f[k];
                            int d = Math.Max(Math.Abs(b0 - c[o]), Math.Max(Math.Abs(g0 - c[o + 1]), Math.Abs(r0 - c[o + 2])));
                            if (d <= 40) { odd = false; break; }
                        }
                        res[l][i] = odd;
                    }
                }
            });
            return res;
        }

        public static Bitmap ToBitmap(byte[] bgrx, int W, int H)
        {
            var bmp = new Bitmap(W, H, PixelFormat.Format32bppRgb);
            var bd = bmp.LockBits(new Rectangle(0, 0, W, H), ImageLockMode.WriteOnly, PixelFormat.Format32bppRgb);
            for (int y = 0; y < H; y++) Marshal.Copy(bgrx, y * W * 4, bd.Scan0 + y * bd.Stride, W * 4);
            bmp.UnlockBits(bd);
            return bmp;
        }

        // 8-bit coverage of a filled (and optionally stroked) path on a w x h canvas
        public static byte[] Coverage(GraphicsPath path, int w, int h, float dx, float dy, float penWidth)
        {
            using (var bmp = new Bitmap(w, h, PixelFormat.Format32bppArgb))
            {
                using (var g = Graphics.FromImage(bmp))
                {
                    g.Clear(Color.Black);
                    g.SmoothingMode = SmoothingMode.AntiAlias;
                    g.PixelOffsetMode = PixelOffsetMode.HighQuality;
                    g.CompositingQuality = CompositingQuality.HighQuality;
                    g.TranslateTransform(dx, dy);
                    g.FillPath(Brushes.White, path);
                    if (penWidth > 0)
                        using (var pen = new Pen(Color.White, penWidth))
                        {
                            pen.LineJoin = LineJoin.Round; pen.StartCap = LineCap.Round; pen.EndCap = LineCap.Round;
                            g.DrawPath(pen, path);
                        }
                }
                var bd = bmp.LockBits(new Rectangle(0, 0, w, h), ImageLockMode.ReadOnly, PixelFormat.Format32bppArgb);
                var raw = new byte[w * h * 4];
                for (int y = 0; y < h; y++) Marshal.Copy(bd.Scan0 + y * bd.Stride, raw, y * w * 4, w * 4);
                bmp.UnlockBits(bd);
                var c = new byte[w * h];
                for (int i = 0; i < w * h; i++) c[i] = raw[i * 4 + 1];
                return c;
            }
        }

        public static float[] Blur(float[] a, int w, int h, double sigma)
        {
            int r = (int)Math.Ceiling(sigma * 3);
            var k = new float[2 * r + 1];
            float s = 0;
            for (int i = -r; i <= r; i++) { k[i + r] = (float)Math.Exp(-i * i / (2 * sigma * sigma)); s += k[i + r]; }
            for (int i = 0; i < k.Length; i++) k[i] /= s;
            var t = new float[w * h];
            var o = new float[w * h];
            for (int y = 0; y < h; y++)
                for (int x = 0; x < w; x++)
                {
                    float v = 0;
                    for (int j = -r; j <= r; j++) { int xx = Math.Min(w - 1, Math.Max(0, x + j)); v += a[y * w + xx] * k[j + r]; }
                    t[y * w + x] = v;
                }
            for (int y = 0; y < h; y++)
                for (int x = 0; x < w; x++)
                {
                    float v = 0;
                    for (int j = -r; j <= r; j++) { int yy = Math.Min(h - 1, Math.Max(0, y + j)); v += t[yy * w + x] * k[j + r]; }
                    o[y * w + x] = v;
                }
            return o;
        }

        // ink box (x0, y0, x1, y1) of a coverage map, or null when empty
        public static int[] InkBox(byte[] c, int w, int h)
        {
            int x0 = w, y0 = h, x1 = -1, y1 = -1;
            for (int y = 0; y < h; y++)
                for (int x = 0; x < w; x++)
                    if (c[y * w + x] / 255f > 0.02f) { if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
            return x1 < 0 ? null : new[] { x0, y0, x1 + 1, y1 + 1 };
        }
    }

    // ------------------------------------------------------------------------------------------------ files
    static class Crc
    {
        static readonly uint[] T = Table();

        static uint[] Table()
        {
            var t = new uint[256];
            for (uint i = 0; i < 256; i++)
            {
                uint c = i;
                for (int k = 0; k < 8; k++) c = (c & 1) != 0 ? 0xEDB88320u ^ (c >> 1) : c >> 1;
                t[i] = c;
            }
            return t;
        }

        // CRC-32 as ZIP has it; start with 0
        public static uint Add(uint crc, byte[] b, int offset, int count)
        {
            uint c = ~crc;
            for (int i = offset; i < offset + count; i++) c = T[(c ^ b[i]) & 0xFF] ^ (c >> 8);
            return ~c;
        }

        public static uint OfFile(string path)
        {
            uint c = 0;
            var buf = new byte[1 << 20];
            using (var f = File.OpenRead(path))
                for (int n; (n = f.Read(buf, 0, buf.Length)) > 0;) c = Add(c, buf, 0, n);
            return c;
        }
    }

    sealed class ZipMember { public string Name; public long Offset, Packed, Size; public uint Crc; public int Method; }

    // movie.dat is a ZIP file with its members stored
    static class Zip
    {
        static void Fill(Stream s, byte[] b, int count)
        {
            for (int at = 0; at < count;)
            {
                int n = s.Read(b, at, count - at);
                if (n <= 0) throw new Exception("unexpected end of file");
                at += n;
            }
        }

        public static List<ZipMember> Members(string path)
        {
            using (var f = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.Read))
            {
                int tail = (int)Math.Min(f.Length, 65557);
                var b = new byte[tail];
                f.Seek(-tail, SeekOrigin.End);
                Fill(f, b, tail);
                int e = tail - 22;
                while (e >= 0 && BitConverter.ToUInt32(b, e) != 0x06054B50) e--;
                if (e < 0) throw new Exception("not a ZIP file: " + path);
                long count = BitConverter.ToUInt16(b, e + 10), size = BitConverter.ToUInt32(b, e + 12), at = BitConverter.ToUInt32(b, e + 16);
                if (count == 0xFFFF || size == 0xFFFFFFFF || at == 0xFFFFFFFF)
                {
                    // ZIP64: the locator before this record points to the real one
                    if (e < 20 || BitConverter.ToUInt32(b, e - 20) != 0x07064B50) throw new Exception("ZIP64 locator missing: " + path);
                    var z = new byte[56];
                    f.Seek(BitConverter.ToInt64(b, e - 12), SeekOrigin.Begin);
                    Fill(f, z, 56);
                    if (BitConverter.ToUInt32(z, 0) != 0x06064B50) throw new Exception("ZIP64 record missing: " + path);
                    count = BitConverter.ToInt64(z, 32); size = BitConverter.ToInt64(z, 40); at = BitConverter.ToInt64(z, 48);
                }
                var cd = new byte[size];
                f.Seek(at, SeekOrigin.Begin);
                Fill(f, cd, (int)size);
                var list = new List<ZipMember>();
                int p = 0;
                for (long k = 0; k < count; k++)
                {
                    if (BitConverter.ToUInt32(cd, p) != 0x02014B50) throw new Exception("damaged ZIP directory: " + path);
                    int n = BitConverter.ToUInt16(cd, p + 28), x = BitConverter.ToUInt16(cd, p + 30), c = BitConverter.ToUInt16(cd, p + 32);
                    var m = new ZipMember
                    {
                        Name = Encoding.UTF8.GetString(cd, p + 46, n), Method = BitConverter.ToUInt16(cd, p + 10),
                        Crc = BitConverter.ToUInt32(cd, p + 16), Packed = BitConverter.ToUInt32(cd, p + 20),
                        Size = BitConverter.ToUInt32(cd, p + 24), Offset = BitConverter.ToUInt32(cd, p + 42)
                    };
                    for (int q = p + 46 + n, end = q + x; q + 4 <= end; q += 4 + BitConverter.ToUInt16(cd, q + 2))
                    {
                        if (BitConverter.ToUInt16(cd, q) != 1) continue;   // ZIP64 sizes, in this order, only those that are FFFFFFFF
                        int v = q + 4;
                        if (m.Size == 0xFFFFFFFF) { m.Size = BitConverter.ToInt64(cd, v); v += 8; }
                        if (m.Packed == 0xFFFFFFFF) { m.Packed = BitConverter.ToInt64(cd, v); v += 8; }
                        if (m.Offset == 0xFFFFFFFF) m.Offset = BitConverter.ToInt64(cd, v);
                    }
                    list.Add(m);
                    p += 46 + n + x + c;
                }
                return list;
            }
        }

        // writes a member to dest and returns the CRC-32 of what was written
        public static uint Extract(string path, ZipMember m, string dest, Action<long> written)
        {
            using (var f = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.Read))
            {
                var h = new byte[30];
                f.Seek(m.Offset, SeekOrigin.Begin);
                Fill(f, h, 30);
                if (BitConverter.ToUInt32(h, 0) != 0x04034B50) throw new Exception("damaged ZIP member: " + m.Name);
                f.Seek(BitConverter.ToUInt16(h, 26) + BitConverter.ToUInt16(h, 28), SeekOrigin.Current);
                Stream src = f;
                if (m.Method == 8) src = new DeflateStream(f, CompressionMode.Decompress, true);
                else if (m.Method != 0) throw new Exception("ZIP member in a compression this program does not read: " + m.Name);
                uint crc = 0;
                long left = m.Size;
                var buf = new byte[1 << 20];
                using (var o = File.Create(dest))
                    while (left > 0)
                    {
                        int n = src.Read(buf, 0, (int)Math.Min(buf.Length, left));
                        if (n <= 0) throw new Exception("unexpected end of " + m.Name);
                        o.Write(buf, 0, n);
                        crc = Crc.Add(crc, buf, 0, n);
                        left -= n;
                        if (written != null) written(n);
                    }
                return crc;
            }
        }
    }

    sealed class Source { public string Lang; public long Size; public uint Crc; }

    // <movie>.layers: the Korean lines of one movie as `build` drew them, and what they were drawn for
    sealed class LayerFile
    {
        const string Magic = "CCKRLAY1";
        public string Movie;
        public int W, H, Frames, Fps;
        public List<Source> Sources = new List<Source>();
        public List<List<Band>> Bands = new List<List<Band>>();      // per stanza, per line: where the Japanese line is
        public List<List<Layer>> Layers = new List<List<Layer>>();   //   and the Korean line that goes there

        static byte[] Pack(byte[] raw)
        {
            using (var ms = new MemoryStream())
            {
                using (var d = new DeflateStream(ms, CompressionLevel.Optimal, true)) d.Write(raw, 0, raw.Length);
                return ms.ToArray();
            }
        }

        static byte[] Unpack(byte[] packed, int size)
        {
            var raw = new byte[size];
            using (var d = new DeflateStream(new MemoryStream(packed), CompressionMode.Decompress))
                for (int at = 0; at < size;)
                {
                    int n = d.Read(raw, at, size - at);
                    if (n <= 0) throw new Exception("damaged layers file");
                    at += n;
                }
            return raw;
        }

        public void Save(string path)
        {
            using (var ms = new MemoryStream())
            {
                var w = new BinaryWriter(ms, Encoding.UTF8);
                w.Write(Encoding.ASCII.GetBytes(Magic));
                w.Write(Movie); w.Write(W); w.Write(H); w.Write(Frames); w.Write(Fps);
                w.Write(Sources.Count);
                foreach (var s in Sources) { w.Write(s.Lang); w.Write(s.Size); w.Write(s.Crc); }
                w.Write(Layers.Count);
                for (int si = 0; si < Layers.Count; si++)
                {
                    w.Write(Layers[si].Count);
                    for (int k = 0; k < Layers[si].Count; k++)
                    {
                        Band b = Bands[si][k]; Layer l = Layers[si][k];
                        w.Write(b.Top); w.Write(b.Bottom); w.Write(b.Left); w.Write(b.Right);
                        w.Write(l.X0); w.Write(l.Y0); w.Write(l.W); w.Write(l.H);
                        foreach (var raw in new[] { l.Fill, l.Stroke }) { var p = Pack(raw); w.Write(p.Length); w.Write(p); }
                    }
                }
                w.Flush();
                var body = ms.ToArray();
                w.Write(Crc.Add(0, body, 0, body.Length));
                w.Flush();
                File.WriteAllBytes(path, ms.ToArray());
            }
        }

        public static LayerFile Load(string path)
        {
            byte[] all = File.ReadAllBytes(path);
            if (all.Length < 16 || Encoding.ASCII.GetString(all, 0, 8) != Magic) throw new Exception("not a layers file: " + path);
            if (Crc.Add(0, all, 0, all.Length - 4) != BitConverter.ToUInt32(all, all.Length - 4)) throw new Exception("damaged layers file: " + path);
            var r = new BinaryReader(new MemoryStream(all), Encoding.UTF8);
            r.ReadBytes(8);
            var f = new LayerFile { Movie = r.ReadString(), W = r.ReadInt32(), H = r.ReadInt32(), Frames = r.ReadInt32(), Fps = r.ReadInt32() };
            for (int n = r.ReadInt32(); n > 0; n--) f.Sources.Add(new Source { Lang = r.ReadString(), Size = r.ReadInt64(), Crc = r.ReadUInt32() });
            for (int n = r.ReadInt32(); n > 0; n--)
            {
                var bands = new List<Band>(); var layers = new List<Layer>();
                for (int k = r.ReadInt32(); k > 0; k--)
                {
                    bands.Add(new Band { Top = r.ReadInt32(), Bottom = r.ReadInt32(), Left = r.ReadInt32(), Right = r.ReadInt32() });
                    var l = new Layer { X0 = r.ReadInt32(), Y0 = r.ReadInt32(), W = r.ReadInt32(), H = r.ReadInt32() };
                    if (l.W <= 0 || l.H <= 0 || l.X0 < 0 || l.Y0 < 0 || l.X0 + l.W > f.W || l.Y0 + l.H > f.H) throw new Exception("damaged layers file: " + path);
                    l.Fill = Unpack(r.ReadBytes(r.ReadInt32()), l.W * l.H);
                    l.Stroke = Unpack(r.ReadBytes(r.ReadInt32()), l.W * l.H);
                    layers.Add(l);
                }
                f.Bands.Add(bands); f.Layers.Add(layers);
            }
            return f;
        }
    }

    // ------------------------------------------------------------------------------------------------ the program
    static class Program
    {
        const int Enclose = 9;   // reach of the white outline around a letter pixel
        const int BandSlack = 3; // install: how far a line may be from where `build` found it
        static string[] Langs;
        static int W, H;
        static MovieConf Movie;
        static string Bk2Dir, ReportDir;   // no ReportDir (install): no pictures, no tables
        static float[,] Cmap = new float[3, 4];
        static StreamWriter Hashes;
        // progress of `install`: the parts of one movie's work in decoded frames (a frame to encode counts as EncodeCost)
        const double EncodeCost = 4;
        static double WorkDone, WorkAll;
        static int Percent = -1;

        [MTAThread]
        static int Main(string[] args)
        {
            try
            {
                var a = args.ToList();
                int h = a.IndexOf("--hashes");
                if (h >= 0) { Hashes = new StreamWriter(a[h + 1], false, new UTF8Encoding(false)); a.RemoveRange(h, 2); }
                try
                {
                    if (a.Count > 0 && a[0] == "install") { Install(a); return 0; }
                    string gameDir = a[0];
                    Bk2Dir = a[1];
                    var cfg = ReadConfig(a[2]);
                    string tsv = a[3], outDir = a[4];
                    ReportDir = a[5];
                    string name = a[6], cmd = a.Count > 7 ? a[7] : "build";
                    bool encode = !a.Contains("--no-encode");
                    Bink.SetDllDirectory(gameDir);
                    Movie = cfg.movies.First(m => m.name == name);
                    Directory.CreateDirectory(ReportDir);
                    if (cmd == "timeline") { Timeline(); return 0; }
                    var stanzas = Analyse();
                    LoadText(stanzas, tsv);
                    Directory.CreateDirectory(outDir);
                    SaveLayers(stanzas, Path.Combine(outDir, name + ".layers"));
                    Render(stanzas, encode ? Path.Combine(outDir, name + "_jp.mp4") : null);
                    return 0;
                }
                finally { if (Hashes != null) Hashes.Dispose(); }
            }
            catch (StopException e) { Console.WriteLine("!! " + e.Message); return e.Code; }
            catch (Exception e) { Console.WriteLine("!! " + e.Message); Console.WriteLine(e); return 1; }
        }

        static Config ReadConfig(string path)
        {
            var cfg = new JavaScriptSerializer().Deserialize<Config>(File.ReadAllText(path, Encoding.UTF8));
            Langs = cfg.langs.ToArray();
            for (int c = 0; c < 3; c++) for (int k = 0; k < 4; k++) Cmap[c, k] = (float)cfg.colour_map[c * 4 + k];
            return cfg;
        }

        static string Bk2(int lang) { return Path.Combine(Bk2Dir, Movie.name + "_" + Langs[lang] + ".bk2"); }

        // ---------------------------------------------------------------- install: the movies from the game's files
        static void Install(List<string> a)
        {
            if (a.Count < 6) throw new Exception("usage: movie_kr.exe install <game dir> <package dir> <out dir> <work dir> <movie> ...");
            string gameDir = a[1], pkg = a[2], outDir = a[3];
            Bk2Dir = a[4];
            var names = a.Skip(5).ToList();
            var cfg = ReadConfig(Path.Combine(pkg, "movie_kr.json"));
            Bink.SetDllDirectory(gameDir);
            Directory.CreateDirectory(Bk2Dir);
            Directory.CreateDirectory(outDir);
            string dat = Path.Combine(gameDir, "data", "movie.dat");
            if (!File.Exists(dat)) throw new StopException(2, "the game folder has no data\\movie.dat");
            var members = Zip.Members(dat);

            // before any slow work: every movie's six versions are the files the layers were made for, and Windows
            // can write the mp4
            var plans = new List<LayerFile>();
            var parts = new List<ZipMember[]>();
            foreach (string name in names)
            {
                if (!cfg.movies.Any(m => m.name == name)) throw new Exception("movie_kr.json has no movie " + name);
                var lf = LayerFile.Load(Path.Combine(pkg, name + ".layers"));
                if (lf.Movie != name || lf.Sources.Count != Langs.Length) throw new Exception(name + ".layers is for another movie");
                var ms = new ZipMember[Langs.Length];
                for (int l = 0; l < Langs.Length; l++)
                {
                    string file = name + "_" + Langs[l] + ".bk2";
                    ms[l] = members.FirstOrDefault(m => m.Name == file || m.Name.EndsWith("/" + file));
                    Source s = lf.Sources[l];
                    if (ms[l] == null) throw new StopException(2, "movie.dat has no " + file);
                    if (s.Lang != Langs[l] || ms[l].Size != s.Size || ms[l].Crc != s.Crc)
                        throw new StopException(2, string.Format("{0} in movie.dat is not the file this patch was made for ({1} bytes, CRC {2:X8}; expected {3} bytes, CRC {4:X8})", file, ms[l].Size, ms[l].Crc, s.Size, s.Crc));
                }
                plans.Add(lf); parts.Add(ms);
            }
            MovieConf first = cfg.movies.First(m => m.name == names[0]);
            Mp4Writer.Try(Path.Combine(Bk2Dir, "try.mp4"), plans[0].W, plans[0].H, plans[0].Fps, first.bitrate, first.quality);

            for (int i = 0; i < names.Count; i++)
            {
                Movie = cfg.movies.First(m => m.name == names[i]);
                LayerFile lf = plans[i];
                Console.WriteLine("== {0}", Movie.name);
                var clock = Stopwatch.StartNew();
                // the work ahead, for the progress lines: copying (a frame's worth for every 64 KB), two passes over the
                // stanzas' frames in six versions, the sound, and every frame encoded
                int lastRef = Movie.stanzas.Max(s => Math.Max(s.refs.Max(), s.full.Max())), lastStanza = Movie.stanzas.Max(s => s.frames[1]);
                double copy = parts[i].Sum(m => m.Size) / 65536.0 / 40;
                WorkAll = copy + (lastRef + 1) * Langs.Length + lf.Frames + (lastStanza + 1) * Langs.Length + (lf.Frames - lastStanza - 1) + lf.Frames * EncodeCost;
                WorkDone = 0; Percent = -1;
                Step(0);
                try
                {
                    for (int l = 0; l < Langs.Length; l++)
                    {
                        uint crc = Zip.Extract(dat, parts[i][l], Bk2(l), n => Step(n / 65536.0 / 40));
                        if (crc != lf.Sources[l].Crc) throw new StopException(2, parts[i][l].Name + " in movie.dat is damaged (Steam: verify the game files)");
                    }
                    var stanzas = Analyse();
                    if (W != lf.W || H != lf.H) throw new StopException(2, Movie.name + ": the movie's size is not the one this patch was made for");
                    Attach(stanzas, lf);
                    Render(stanzas, Path.Combine(outDir, Movie.name + "_jp.mp4"));
                }
                finally
                {
                    for (int l = 0; l < Langs.Length; l++) try { File.Delete(Bk2(l)); } catch { }
                }
                Console.WriteLine("@ {0} 100", Movie.name);
                Console.WriteLine("{0}: {1:F0} s", Movie.name, clock.Elapsed.TotalSeconds);
            }
        }

        // `units` more of the movie's work is done
        static void Step(double units)
        {
            if (WorkAll <= 0) return;
            WorkDone += units;
            int p = (int)Math.Min(99, Math.Floor(100 * WorkDone / WorkAll));
            if (p != Percent) { Percent = p; Console.WriteLine("@ {0} {1}", Movie.name, p); }
        }

        // the lines found on this PC are where `build` found them: then they take the lines `build` drew
        static void Attach(List<Stanza> stanzas, LayerFile lf)
        {
            if (stanzas.Count != lf.Layers.Count) throw new StopException(2, Movie.name + ".layers does not go with movie_kr.json");
            for (int si = 0; si < stanzas.Count; si++)
            {
                var lines = stanzas[si].Lines;
                if (lines.Count != lf.Layers[si].Count)
                    throw new StopException(2, string.Format("{0} stanza {1}: {2} Japanese lines found, {3} expected", Movie.name, si + 1, lines.Count, lf.Layers[si].Count));
                for (int k = 0; k < lines.Count; k++)
                {
                    Band b = lines[k].Band, e = lf.Bands[si][k];
                    if (Math.Abs(b.Top - e.Top) > BandSlack || Math.Abs(b.Bottom - e.Bottom) > BandSlack || Math.Abs(b.Left - e.Left) > BandSlack)
                        throw new StopException(2, string.Format("{0} stanza {1} line {2}: found at rows {3}-{4} from column {5}, expected rows {6}-{7} from column {8}",
                            Movie.name, si + 1, k + 1, b.Top, b.Bottom, b.Left, e.Top, e.Bottom, e.Left));
                    lf.Layers[si][k].Bake();
                    lines[k].Layer = lf.Layers[si][k];
                }
            }
        }

        static void SaveLayers(List<Stanza> stanzas, string path)
        {
            var lf = new LayerFile { Movie = Movie.name, W = W, H = H, Fps = BinkVideo.Fps(Bk2(0)) };
            using (var v = new BinkVideo(Bk2(0))) lf.Frames = v.Frames;
            for (int l = 0; l < Langs.Length; l++)
                lf.Sources.Add(new Source { Lang = Langs[l], Size = new FileInfo(Bk2(l)).Length, Crc = Crc.OfFile(Bk2(l)) });
            foreach (var s in stanzas)
            {
                lf.Bands.Add(s.Lines.Select(l => l.Band).ToList());
                lf.Layers.Add(s.Lines.Select(l => l.Layer).ToList());
            }
            lf.Save(path);
            Console.WriteLine("-> {0} ({1:F0} KB)", path, new FileInfo(path).Length / 1024.0);
        }

        static BinkVideo[] OpenAll()
        {
            var v = new BinkVideo[Langs.Length];
            for (int l = 0; l < Langs.Length; l++) v[l] = new BinkVideo(Bk2(l));
            W = v[0].W; H = v[0].H;
            for (int l = 1; l < v.Length; l++)
                if (v[l].W != W || v[l].H != H || v[l].Frames != v[0].Frames) throw new Exception("language versions differ in size or length");
            return v;
        }

        static void Timeline()
        {
            var v = OpenAll();
            int n = W * H;
            var all = Enumerable.Range(0, Langs.Length).ToArray();
            using (var w = new StreamWriter(Path.Combine(ReportDir, "kr_" + Movie.name + "_timeline.csv")))
            {
                w.WriteLine("frame," + string.Join(",", Langs.Select(l => l + "_dark," + l + "_white")));
                var fr = v.Select(x => x.Bgrx).ToArray();
                for (int f = 0; f < v[0].Frames; f++)
                {
                    foreach (var x in v) x.Decode();
                    var tp = Img.TextPixels(fr, all, n);
                    var sb = new StringBuilder().Append(f);
                    for (int l = 0; l < Langs.Length; l++)
                    {
                        int d = 0, wh = 0;
                        byte[] a = fr[l];
                        for (int i = 0; i < n; i++)
                            if (tp[l][i]) { if (a[i * 4 + 2] > 180) wh++; else d++; }
                        sb.Append(',').Append(d).Append(',').Append(wh);
                    }
                    w.WriteLine(sb);
                }
            }
            foreach (var x in v) x.Dispose();
        }

        // ---------------------------------------------------------------- text areas, line boxes
        static List<Stanza> Analyse()
        {
            var stanzas = Movie.stanzas.Select(c => new Stanza { Conf = c, First = c.frames[0], Last = c.frames[1] }).ToList();
            var v = OpenAll();
            int n = W * H, L = Langs.Length;
            var all = Enumerable.Range(0, L).ToArray();
            var west = Enumerable.Range(1, L - 1).ToArray();
            int lastNeeded = stanzas.Max(s => Math.Max(s.Conf.refs.Max(), s.Conf.full.Max()));
            var fr = v.Select(x => x.Bgrx).ToArray();
            foreach (var s in stanzas)
            {
                s.Acc = new bool[L][]; s.Dark = new bool[L][]; s.White = new bool[L][];
                for (int l = 0; l < L; l++) s.Acc[l] = new bool[n];
                s.JpInk = new bool[n];
            }
            for (int f = 0; f <= lastNeeded; f++)
            {
                foreach (var x in v) x.Decode();
                Step(L);
                foreach (var s in stanzas)
                {
                    if (s.Conf.refs.Contains(f))
                    {
                        var tp = Img.TextPixels(fr, all, n);
                        var tw = Img.TextPixels(fr, west, n);
                        for (int l = 0; l < L; l++)
                            for (int i = 0; i < n; i++)
                                s.Acc[l][i] |= tp[l][i] || (l > 0 && tw[l][i]);
                        // Japanese letters: black pixels with the white outline on both sides (the Japanese frame
                        // alone: other languages' letters often sit on the same pixels, and the letters of `final`
                        // are black on black)
                        byte[] jp = fr[0];
                        var whiteJp = new bool[n];
                        for (int i = 0; i < n; i++) { int o = i * 4; whiteJp[i] = Math.Min(jp[o], Math.Min(jp[o + 1], jp[o + 2])) > 190; }
                        var inside = Img.Enclosed(whiteJp, W, H, Enclose);
                        for (int i = 0; i < n; i++)
                        {
                            int o = i * 4;
                            if (inside[i] && Math.Max(jp[o], Math.Max(jp[o + 1], jp[o + 2])) < 70) s.JpInk[i] = true;
                        }
                        s.RefFrames.Add(fr.Select(a => (byte[])a.Clone()).ToArray());
                    }
                    if (s.Conf.full.Contains(f))
                        for (int l = 0; l < L; l++)
                        {
                            byte[] a = fr[l];
                            if (s.Dark[l] == null) { s.Dark[l] = new bool[n]; s.White[l] = new bool[n]; for (int i = 0; i < n; i++) { s.Dark[l][i] = true; s.White[l][i] = true; } }
                            for (int i = 0; i < n; i++)
                            {
                                int o = i * 4;
                                int mx = Math.Max(a[o], Math.Max(a[o + 1], a[o + 2])), mn = Math.Min(a[o], Math.Min(a[o + 1], a[o + 2]));
                                s.Dark[l][i] &= mx < 70;
                                s.White[l][i] &= mn > 190;
                            }
                        }
                    if (f == Math.Max(s.Conf.refs.Max(), s.Conf.full.Max())) Finish(s, west);
                }
            }
            foreach (var x in v) x.Dispose();
            return stanzas;
        }

        static void Finish(Stanza s, int[] west)
        {
            int n = W * H, L = Langs.Length;
            for (int l = 0; l < L; l++)
            {
                var near = Img.Dilate(s.Acc[l], W, H, 31);
                for (int i = 0; i < n; i++) s.Acc[l][i] |= (s.Dark[l][i] || s.White[l][i]) && near[i];
            }
            var areas = new bool[L][];
            for (int l = 0; l < L; l++) areas[l] = Img.Dilate(s.Acc[l], W, H, 9);
            s.Clean = new bool[L][];
            s.Known = new bool[n];
            foreach (int k in west) { s.Clean[k] = new bool[n]; for (int i = 0; i < n; i++) { s.Clean[k][i] = !areas[k][i]; s.Known[i] |= s.Clean[k][i]; } }
            var nearJp = Img.Dilate(s.Acc[0], W, H, 25);
            var extra = new bool[n];
            foreach (var fs in s.RefFrames)
            {
                byte[] jp = fs[0];
                for (int i = 0; i < n; i++)
                {
                    if (!nearJp[i] || !s.Known[i]) continue;
                    int o = i * 4; float b = 0, g = 0, r = 0; int c = 0;
                    foreach (int k in west) if (s.Clean[k][i]) { b += fs[k][o]; g += fs[k][o + 1]; r += fs[k][o + 2]; c++; }
                    b /= c; g /= c; r /= c;
                    if (Math.Max(Math.Abs(jp[o] - b), Math.Max(Math.Abs(jp[o + 1] - g), Math.Abs(jp[o + 2] - r))) > 40) extra[i] = true;
                }
            }
            var grown = Img.Dilate(Img.Or(s.Acc[0], extra), W, H, 9);
            var near15 = Img.Dilate(s.Acc[0], W, H, 15);
            s.F = new bool[n]; s.U = new bool[n];
            for (int i = 0; i < n; i++) { s.F[i] = grown[i] || (near15[i] && !s.Known[i]); s.U[i] = s.F[i] && !s.Known[i]; }
            if (s.Conf.keep != null)
                foreach (var k in s.Conf.keep)
                    for (int y = Math.Max(0, k[1]); y < Math.Min(H, k[3]); y++)
                        for (int x = Math.Max(0, k[0]); x < Math.Min(W, k[2]); x++) { int i = y * W + x; s.F[i] = false; s.U[i] = false; s.JpInk[i] = false; }
            for (int i = 0; i < n; i++) s.JpInk[i] &= s.F[i];
            // box of F, and the pixels to fill
            s.Bx0 = W; s.By0 = H; s.Bx1 = 0; s.By1 = 0;
            var u = new List<int>();
            for (int y = 0; y < H; y++)
                for (int x = 0; x < W; x++)
                {
                    int i = y * W + x;
                    if (s.F[i]) { s.Bx0 = Math.Min(s.Bx0, x); s.By0 = Math.Min(s.By0, y); s.Bx1 = Math.Max(s.Bx1, x + 1); s.By1 = Math.Max(s.By1, y + 1); }
                    if (s.U[i]) u.Add(i);
                }
            if (s.Bx1 == 0) throw new Exception("stanza at frame " + s.First + ": no Japanese text found");
            s.Bx0 = Math.Max(1, s.Bx0 - 2); s.By0 = Math.Max(1, s.By0 - 2); s.Bx1 = Math.Min(W - 1, s.Bx1 + 2); s.By1 = Math.Min(H - 1, s.By1 + 2);
            s.UIdx = u.Where(i => { int x = i % W, y = i / W; return x > 0 && y > 0 && x < W - 1 && y < H - 1; }).ToArray();
            // line boxes: row bands of the Japanese letters
            var bands = Bands(s.JpInk);
            // opacity probes: letter pixels (black over every `full` frame, inside the outline) and the outline around
            // them (white over every `full` frame), in each line's rows
            var letterAll = Img.Enclosed(s.White[0], W, H, Enclose);
            for (int i = 0; i < n; i++) letterAll[i] &= s.Dark[0][i] && s.F[i];
            var rimNear = Img.Dilate(letterAll, W, H, 2 * Enclose + 1);
            var centres = bands.Select(b => (b.Top + b.Bottom) / 2.0).ToArray();
            var owned = bands.Select(b => new List<int>()).ToList();
            var letters = bands.Select(b => new List<int>()).ToList();
            var rims = bands.Select(b => new List<int>()).ToList();
            for (int i = 0; i < n; i++)
            {
                int y = i / W;
                if (s.F[i])
                {
                    int best = 0;
                    for (int k = 1; k < centres.Length; k++) if (Math.Abs(y - centres[k]) < Math.Abs(y - centres[best])) best = k;
                    owned[best].Add(i);
                }
                bool isLetter = letterAll[i], isRim = !isLetter && s.White[0][i] && rimNear[i] && s.F[i];
                if (!isLetter && !isRim) continue;
                for (int k = 0; k < bands.Count; k++)
                    if (y >= bands[k].Top - Enclose && y < bands[k].Bottom + Enclose) { (isLetter ? letters[k] : rims[k]).Add(i); break; }
            }
            for (int k = 0; k < bands.Count; k++)
                s.Lines.Add(new Line { Band = bands[k], Area = owned[k].ToArray(), Letter = letters[k].ToArray(), Rim = rims[k].ToArray() });
            int known = 0; foreach (int i in Enumerable.Range(0, n)) if (s.F[i] && s.Known[i]) known++;
            Console.WriteLine("stanza {0}-{1}: Japanese area {2} px, from other languages {3} px, to fill {4} px; {5} lines",
                s.First, s.Last, Img.Count(s.F), known, s.UIdx.Length, bands.Count);
            foreach (var l in s.Lines)
                Console.WriteLine("   line rows {0}-{1} cols {2}-{3}, probes {4} letter + {5} outline", l.Band.Top, l.Band.Bottom, l.Band.Left, l.Band.Right, l.Letter.Length, l.Rim.Length);
            if (ReportDir != null) Report(s);
            s.RefFrames.Clear(); s.Acc = null; s.Dark = null; s.White = null;
            GC.Collect();
        }

        static List<Band> Bands(bool[] ink)
        {
            var rows = new bool[H];
            for (int y = 0; y < H; y++) { int c = 0; for (int x = 0; x < W; x++) if (ink[y * W + x]) c++; rows[y] = c > 3; }
            var bands = new List<Band>();
            int yy = 0;
            while (yy < H)
            {
                if (rows[yy])
                {
                    int y0 = yy;
                    while (yy < H && (rows[yy] || (yy + 3 < H && (rows[yy + 1] || rows[yy + 2] || rows[yy + 3])))) yy++;
                    if (yy - y0 > 12)
                    {
                        var cs = new long[W];
                        long acc = 0;
                        for (int x = 0; x < W; x++) { for (int y = y0; y < yy; y++) if (ink[y * W + x]) acc++; cs[x] = acc; }
                        int left = 0; while (left < W && cs[left] < acc * 0.002) left++;
                        int right = 0; while (right < W && cs[right] < acc * 0.998) right++;
                        bands.Add(new Band { Top = y0, Bottom = yy, Left = left, Right = right + 1 });
                    }
                }
                yy++;
            }
            return bands;
        }

        static void Report(Stanza s)
        {
            var refs = s.Conf.refs;
            int idx = Math.Max(0, s.RefFrames.Count - 3);
            byte[] f = (byte[])s.RefFrames[idx][0].Clone();
            for (int i = 0; i < W * H; i++)
            {
                if (!s.F[i]) continue;
                int o = i * 4;
                if (s.U[i]) { f[o] = 0; f[o + 1] = 0; f[o + 2] = 255; }
                else { f[o] = (byte)(f[o] * 0.4); f[o + 1] = (byte)(f[o + 1] * 0.4 + 120); f[o + 2] = (byte)(f[o + 2] * 0.4); }
            }
            using (var bmp = Img.ToBitmap(f, W, H))
            using (var g = Graphics.FromImage(bmp))
            {
                foreach (var l in s.Lines) g.DrawRectangle(new Pen(Color.Yellow, 3), l.Band.Left, l.Band.Top, l.Band.Right - l.Band.Left, l.Band.Bottom - l.Band.Top);
                g.DrawString(string.Format("{0} frames {1}-{2}, ref {3}", Movie.name, s.First, s.Last, refs[idx]), new Font("Arial", 20), Brushes.Yellow, 8, 8);
                using (var small = new Bitmap(bmp, W / 2, H / 2))
                    small.Save(Path.Combine(ReportDir, string.Format("kr_{0}_stanza{1:D4}.png", Movie.name, s.First)), ImageFormat.Png);
            }
        }

        // ---------------------------------------------------------------- Korean lines
        static void LoadText(List<Stanza> stanzas, string tsv)
        {
            var rows = File.ReadAllLines(tsv, Encoding.UTF8).Skip(1).Select(l => l.Split('\t')).Where(r => r.Length >= 5 && r[0] == Movie.name).ToList();
            var fam = new FontFamily(Movie.font);
            for (int si = 0; si < stanzas.Count; si++)
            {
                var ko = rows.Where(r => int.Parse(r[1]) == si + 1).OrderBy(r => int.Parse(r[2])).Select(r => r[4]).ToList();
                if (ko.Count != stanzas[si].Lines.Count)
                    throw new Exception(string.Format("{0} stanza {1}: {2} Japanese lines on screen, {3} Korean lines in the table", Movie.name, si + 1, stanzas[si].Lines.Count, ko.Count));
                for (int k = 0; k < ko.Count; k++) stanzas[si].Lines[k].Text = ko[k];
            }
            // one size for the movie: Hangul ink size_target x the Japanese letter height, smaller if a line would pass
            // right_limit
            var lines = stanzas.SelectMany(s => s.Lines).ToList();
            var hs = lines.Select(l => l.Band.Bottom - l.Band.Top).OrderBy(x => x).ToList();
            double jpH = hs.Count % 2 == 1 ? hs[hs.Count / 2] : (hs[hs.Count / 2 - 1] + hs[hs.Count / 2]) / 2.0;
            var m100 = Measure("한글", fam, 100);
            int size = (int)(jpH * Movie.size_target * 100 / (m100[3] - m100[1]));
            var widths = lines.Select(l => { var m = Measure(l.Text, fam, 100); return m[2] - m[0]; }).ToList();
            while (size > 30 && lines.Where((l, k) => l.Band.Left + widths[k] * size / 100.0 > Movie.right_limit).Any()) size--;
            Console.WriteLine("{0}: Japanese letter height {1}, Korean font {2} {3} px", Movie.name, jpH, Movie.font, size);
            var han = Measure("한", fam, size);
            foreach (var l in lines) l.Layer = MakeLayer(l.Text, fam, size, l.Band, han);
        }

        static GraphicsPath TextPath(string text, FontFamily fam, float size)
        {
            var p = new GraphicsPath();
            p.AddString(text, fam, (int)FontStyle.Regular, size, new PointF(0, 0), StringFormat.GenericTypographic);
            return p;
        }

        // ink box of a text drawn at (0, 0): x0, y0, x1, y1
        static float[] Measure(string text, FontFamily fam, float size)
        {
            using (var p = TextPath(text, fam, size))
            {
                var r = p.GetBounds();
                int w = (int)Math.Ceiling(r.Width) + 16, h = (int)Math.Ceiling(r.Height) + 16;
                float dx = 8 - r.X, dy = 8 - r.Y;
                var c = Img.Coverage(p, w, h, dx, dy, 0);
                var b = Img.InkBox(c, w, h);
                return new[] { b[0] - dx, b[1] - dy, b[2] - dx, b[3] - dy };
            }
        }

        // black letters with a white outline: ink left at the Japanese line's left, the Hangul ink centred on its rows
        static Layer MakeLayer(string text, FontFamily fam, float size, Band band, float[] han)
        {
            var ink = Measure(text, fam, size);
            float dx = band.Left - ink[0];
            float dy = (band.Top + band.Bottom) / 2f - (han[1] + han[3]) / 2f;
            int pad = Movie.stroke + 4;
            int x0 = Math.Max(0, (int)Math.Floor(ink[0] + dx) - pad), y0 = Math.Max(0, (int)Math.Floor(ink[1] + dy) - pad);
            int x1 = Math.Min(W, (int)Math.Ceiling(ink[2] + dx) + pad), y1 = Math.Min(H, (int)Math.Ceiling(ink[3] + dy) + pad);
            int w = x1 - x0, h = y1 - y0;
            using (var p = TextPath(text, fam, size))
            {
                var ly = new Layer { X0 = x0, Y0 = y0, W = w, H = h };
                ly.Fill = Img.Coverage(p, w, h, dx - x0, dy - y0, 0);
                ly.Stroke = Img.Coverage(p, w, h, dx - x0, dy - y0, 2 * Movie.stroke);
                ly.Bake();
                return ly;
            }
        }

        // ---------------------------------------------------------------- frames
        static void Render(List<Stanza> stanzas, string mp4)
        {
            int rate = 0, channels = 0;
            byte[] pcm = null;
            Mp4Writer writer = null;
            string tmp = null;
            var v = OpenAll();
            int n = W * H, frames = v[0].Frames;
            int fps = BinkVideo.Fps(Bk2(0));
            var clock = new Stopwatch[5];   // decode, background, colours and text, to NV12, encode
            for (int i = 0; i < clock.Length; i++) clock[i] = new Stopwatch();
            if (mp4 != null)
            {
                clock[0].Start();
                pcm = BinkVideo.Sound(Bk2(0), out rate, out channels, () => Step(1));
                clock[0].Stop();
                Console.WriteLine("sound: {0} Hz, {1} ch, {2:F3} s", rate, channels, pcm == null ? 0 : pcm.Length / (double)(rate * channels * 2));
                // what the analysis, the movie before this one and the reading of the sound left behind (over 100 MB),
                // before the decoders and the encoder take their memory: see Release
                GC.Collect();
                Directory.CreateDirectory(Path.GetDirectoryName(mp4));
                tmp = mp4 + ".tmp.mp4";
                if (File.Exists(tmp)) File.Delete(tmp);
                writer = Mp4Writer.Open(tmp, W, H, fps, Movie.bitrate, Movie.quality, pcm == null ? 0 : rate, channels);
            }
            var fr = v.Select(x => x.Bgrx).ToArray();
            int lastStanza = stanzas.Max(s => s.Last);
            var outBgrx = new byte[n * 4];
            var nv12 = new byte[n * 3 / 2];
            var preview = new HashSet<int>(ReportDir == null ? new List<int>() : Movie.preview ?? new List<int>());
            var tiles = new List<Bitmap>();
            var curves = new StringBuilder("frame,stanza," + "alphas\n");
            var words = new int[n];
            int audioPos = 0, frameBytes = channels * 2;
            for (int f = 0; f < frames; f++)
            {
                clock[0].Start();
                if (f <= lastStanza) foreach (var x in v) x.Decode();
                else v[0].Decode();
                clock[0].Stop();
                Step(f <= lastStanza ? Langs.Length : 1);
                Buffer.BlockCopy(fr[0], 0, outBgrx, 0, n * 4);
                var s = stanzas.FirstOrDefault(st => f >= st.First && f <= st.Last);
                float[] alphas = null;
                clock[1].Start();
                if (s != null) alphas = Background(s, fr, outBgrx);
                clock[1].Stop();
                clock[2].Start();
                ColourMap(outBgrx);
                if (s != null)
                {
                    for (int k = 0; k < s.Lines.Count; k++)
                    {
                        float a = Math.Min(1f, Math.Max(0f, (alphas[k] - 0.04f) / 0.92f));
                        if (a > 0) Draw(s.Lines[k].Layer, a, outBgrx);
                    }
                    curves.Append(f).Append(',').Append(stanzas.IndexOf(s) + 1).Append(',').Append(string.Join(" ", alphas.Select(a => a.ToString("F2")))).Append('\n');
                    if (f % 25 == 0) Console.WriteLine("frame {0}  alphas {1}", f, string.Join(" ", alphas.Select(a => a.ToString("F2"))));
                }
                clock[2].Stop();
                if (preview.Contains(f)) tiles.Add(Tile(fr[0], outBgrx, f));
                if (Hashes != null)
                {
                    Buffer.BlockCopy(outBgrx, 0, words, 0, n * 4);
                    ulong h = 1469598103934665603UL;
                    for (int i = 0; i < n; i++) h = (h ^ (uint)words[i]) * 1099511628211UL;
                    Hashes.WriteLine("{0},{1:X16}", f, h);
                }
                if (writer != null)
                {
                    clock[3].Start();
                    ToNv12(outBgrx, nv12);
                    clock[3].Stop();
                    clock[4].Start();
                    long t0 = (long)Math.Round(f * 1e7 / fps), t1 = (long)Math.Round((f + 1) * 1e7 / fps);
                    writer.Video(nv12, t0, t1 - t0);
                    if (pcm != null)
                    {
                        int end = f == frames - 1 ? pcm.Length / frameBytes : (int)Math.Min(pcm.Length / frameBytes, Math.Round((f + 1) * (double)rate / fps));
                        if (end > audioPos)
                        {
                            long at = (long)Math.Round(audioPos * 1e7 / rate), ae = (long)Math.Round(end * 1e7 / rate);
                            writer.Audio(pcm, audioPos * frameBytes, (end - audioPos) * frameBytes, at, ae - at);
                            audioPos = end;
                        }
                    }
                    clock[4].Stop();
                    Step(EncodeCost);
                }
                if (s != null && f == s.Last) Release(s);
            }
            foreach (var x in v) x.Dispose();
            if (ReportDir != null) File.WriteAllText(Path.Combine(ReportDir, "kr_" + Movie.name + "_alphas.csv"), curves.ToString());
            if (tiles.Count > 0) Sheet(tiles);
            if (writer != null)
            {
                clock[4].Start();
                writer.Finish();
                clock[4].Stop();
                if (File.Exists(mp4)) File.Delete(mp4);
                File.Move(tmp, mp4);
                Console.WriteLine("-> {0} ({1:F1} MB)", mp4, new FileInfo(mp4).Length / 1e6);
            }
            Console.WriteLine("time: decode {0:F0} s, background {1:F0} s, colours and text {2:F0} s, to NV12 {3:F0} s, encode {4:F0} s",
                clock[0].Elapsed.TotalSeconds, clock[1].Elapsed.TotalSeconds, clock[2].Elapsed.TotalSeconds, clock[3].Elapsed.TotalSeconds, clock[4].Elapsed.TotalSeconds);
            // (a 32-bit process: 2 GB of addresses)
            using (var me = Process.GetCurrentProcess())
                Console.WriteLine("memory: peak {0:F0} MB private, {1:F0} MB of addresses", me.PeakPagedMemorySize64 / 1048576.0, me.PeakVirtualMemorySize64 / 1048576.0);
        }

        // A stanza's last frame is done: its picture and masks go (26 MB a stanza at 1280 x 960). Collected at once,
        // because this 32-bit process shares its 2 GB of addresses with the decoders and the encoder, whose memory the
        // collector does not see: left to itself it lets what is no longer used lie until its own heap is full.
        static void Release(Stanza s)
        {
            s.Bg = null; s.F = null; s.Known = null; s.U = null; s.Clean = null; s.UIdx = null; s.JpInk = null;
            foreach (var l in s.Lines) { l.Letter = null; l.Rim = null; l.Area = null; l.Probe = null; }
            GC.Collect();
        }

        // rebuilds the picture under the Japanese lines on screen in outBgrx; returns each line's opacity
        static float[] Background(Stanza s, byte[][] fr, byte[] outBgrx)
        {
            int L = Langs.Length;
            byte[] jp = fr[0];
            if (s.Bg == null) s.Bg = new float[W * H * 3];
            float[] bg = s.Bg;
            // (rows, colour channels and lines are worked on side by side below: none of them reads what another writes)
            Parallel.For(s.By0, s.By1, y =>
            {
                for (int x = s.Bx0; x < s.Bx1; x++)
                {
                    int i = y * W + x, o = i * 4;
                    if (s.Known[i])
                    {
                        float r = 0, g = 0, b = 0; int c = 0;
                        for (int k = 1; k < L; k++) if (s.Clean[k][i]) { byte[] a = fr[k]; b += a[o]; g += a[o + 1]; r += a[o + 2]; c++; }
                        bg[3 * i] = r / c; bg[3 * i + 1] = g / c; bg[3 * i + 2] = b / c;
                    }
                    else if (!s.U[i]) { bg[3 * i] = jp[o + 2]; bg[3 * i + 1] = jp[o + 1]; bg[3 * i + 2] = jp[o]; }
                }
            });
            int iters = 40;
            if (!s.Started)
            {
                // first frame: the fill starts from the mean of the known pixels around it
                var ring = Img.Dilate(s.U, W, H, 9);
                double r = 0, g = 0, b = 0; int c = 0;
                for (int y = s.By0; y < s.By1; y++)
                    for (int x = s.Bx0; x < s.Bx1; x++) { int i = y * W + x; if (ring[i] && s.Known[i]) { r += bg[3 * i]; g += bg[3 * i + 1]; b += bg[3 * i + 2]; c++; } }
                foreach (int i in s.UIdx) { bg[3 * i] = (float)(r / Math.Max(c, 1)); bg[3 * i + 1] = (float)(g / Math.Max(c, 1)); bg[3 * i + 2] = (float)(b / Math.Max(c, 1)); }
                iters = 600;
                s.Started = true;
            }
            int[] fill = s.UIdx;
            int sweeps = iters;
            Parallel.For(0, 3, c =>
            {
                for (int it = 0; it < sweeps; it++)
                    for (int j = 0; j < fill.Length; j++)
                    {
                        int i = fill[j];
                        bg[3 * i + c] = (bg[3 * (i - 1) + c] + bg[3 * (i + 1) + c] + bg[3 * (i - W) + c] + bg[3 * (i + W) + c]) * 0.25f;
                    }
            });
            // each Japanese line's opacity: how far its letters have gone from the background towards black where the
            // background is bright, and its outline towards white where the background is dark
            var alphas = new float[s.Lines.Count];
            Parallel.For(0, s.Lines.Count, k =>
            {
                // (one buffer a line, used again in every frame: a new one each time is 100 KB, which the collector
                // leaves lying for a long while, and over a stanza that came to a few hundred MB)
                Line ln = s.Lines[k];
                if (ln.Probe == null) ln.Probe = new float[ln.Letter.Length + ln.Rim.Length];
                float[] vals = ln.Probe;
                int c = 0;
                foreach (int i in ln.Letter)
                {
                    int o = i * 4;
                    float lb = (bg[3 * i] + bg[3 * i + 1] + bg[3 * i + 2]) / 3f, lj = (jp[o] + jp[o + 1] + jp[o + 2]) / 3f;
                    if (lb > 90) vals[c++] = Math.Min(1.2f, Math.Max(0f, (lb - lj) / (lb - 18)));
                }
                foreach (int i in ln.Rim)
                {
                    int o = i * 4;
                    float lb = (bg[3 * i] + bg[3 * i + 1] + bg[3 * i + 2]) / 3f, lj = (jp[o] + jp[o + 1] + jp[o + 2]) / 3f;
                    if (lb < 170) vals[c++] = Math.Min(1.2f, Math.Max(0f, (lj - lb) / (250 - lb)));
                }
                Array.Sort(vals, 0, c);
                alphas[k] = c == 0 ? 0 : (c % 2 == 1 ? vals[c / 2] : (vals[c / 2 - 1] + vals[c / 2]) / 2);
            });
            // only the lines on screen take the rebuilt picture, blended in as the line appears
            var rep = Movie.replace ?? new List<double> { 0.02, 0.35 };   // movie_poem.py's ramp by default
            float lo = (float)rep[0], span = (float)Math.Max(1e-3, rep[1] - rep[0]);
            for (int k = 0; k < s.Lines.Count; k++)
            {
                float w = Math.Min(1f, Math.Max(0f, (alphas[k] - lo) / span));
                if (w <= 0) continue;
                foreach (int i in s.Lines[k].Area)
                {
                    int o = i * 4;
                    outBgrx[o + 2] = Clamp(bg[3 * i] * w + jp[o + 2] * (1 - w));
                    outBgrx[o + 1] = Clamp(bg[3 * i + 1] * w + jp[o + 1] * (1 - w));
                    outBgrx[o] = Clamp(bg[3 * i + 2] * w + jp[o] * (1 - w));
                }
            }
            return alphas;
        }

        static byte Clamp(float v) { return (byte)(v < 0 ? 0 : v > 255 ? 255 : (int)(v + 0.5f)); }

        // bink2w32's RGB -> OpenCross's (full-range BT.601) RGB
        static float[][] Lut;   // Cmap[c, k] * x at [c * 3 + k][x]

        static void ColourMap(byte[] bgrx)
        {
            if (Lut == null)
            {
                var lut = new float[9][];
                for (int c = 0; c < 3; c++)
                    for (int k = 0; k < 3; k++)
                    {
                        var t = new float[256];
                        for (int x = 0; x < 256; x++) t[x] = Cmap[c, k] * x;
                        lut[c * 3 + k] = t;
                    }
                Lut = lut;
            }
            float[] rr = Lut[0], rg = Lut[1], rb = Lut[2], gr = Lut[3], gg = Lut[4], gb = Lut[5], br = Lut[6], bg = Lut[7], bb = Lut[8];
            float r0 = Cmap[0, 3], g0 = Cmap[1, 3], b0 = Cmap[2, 3];
            Parallel.For(0, H, y =>
            {
                for (int o = y * W * 4, end = o + W * 4; o < end; o += 4)
                {
                    int b = bgrx[o], g = bgrx[o + 1], r = bgrx[o + 2];
                    bgrx[o + 2] = Clamp(rr[r] + rg[g] + rb[b] + r0);
                    bgrx[o + 1] = Clamp(gr[r] + gg[g] + gb[b] + g0);
                    bgrx[o] = Clamp(br[r] + bg[g] + bb[b] + b0);
                }
            });
        }

        static void Draw(Layer ly, float alpha, byte[] bgrx)
        {
            for (int y = 0; y < ly.H; y++)
                for (int x = 0; x < ly.W; x++)
                {
                    int j = y * ly.W + x;
                    float a = ly.A[j] * alpha;
                    if (a <= 0) continue;
                    int o = ((ly.Y0 + y) * W + ly.X0 + x) * 4;
                    bgrx[o + 2] = Clamp(bgrx[o + 2] * (1 - a) + ly.Rgb[3 * j] * a);
                    bgrx[o + 1] = Clamp(bgrx[o + 1] * (1 - a) + ly.Rgb[3 * j + 1] * a);
                    bgrx[o] = Clamp(bgrx[o] * (1 - a) + ly.Rgb[3 * j + 2] * a);
                }
        }

        // limited-range BT.709: what OpenCross assumes for an untagged H.264 picture of 720 lines or more
        static void ToNv12(byte[] bgrx, byte[] nv12)
        {
            int n = W * H;
            Parallel.For(0, H, row =>
            {
                for (int i = row * W, end = i + W; i < end; i++)
                {
                    int o = i * 4;
                    double y = 16 + 0.182586 * bgrx[o + 2] + 0.614231 * bgrx[o + 1] + 0.062007 * bgrx[o];
                    nv12[i] = (byte)Math.Max(0, Math.Min(255, (int)(y + 0.5)));
                }
            });
            Parallel.For(0, H / 2, half =>
            {
                int y = half * 2;
                for (int x = 0; x < W; x += 2)
                {
                    int r = 0, g = 0, b = 0;
                    for (int dy = 0; dy < 2; dy++)
                        for (int dx = 0; dx < 2; dx++) { int o = ((y + dy) * W + x + dx) * 4; b += bgrx[o]; g += bgrx[o + 1]; r += bgrx[o + 2]; }
                    double R = r / 4.0, G = g / 4.0, B = b / 4.0;
                    double cb = 128 - 0.100644 * R - 0.338572 * G + 0.439216 * B;
                    double cr = 128 + 0.439216 * R - 0.398942 * G - 0.040274 * B;
                    int p = n + half * W + x;
                    nv12[p] = (byte)Math.Max(0, Math.Min(255, (int)(cb + 0.5)));
                    nv12[p + 1] = (byte)Math.Max(0, Math.Min(255, (int)(cr + 0.5)));
                }
            });
        }

        // before / after tile (Japanese frame mapped to OpenCross colours, then the Korean frame)
        static Bitmap Tile(byte[] jp, byte[] kr, int f)
        {
            var a = (byte[])jp.Clone();
            ColourMap(a);
            var t = new Bitmap(968, 380, PixelFormat.Format24bppRgb);
            using (var g = Graphics.FromImage(t))
            using (var ba = Img.ToBitmap(a, W, H))
            using (var bb = Img.ToBitmap(kr, W, H))
            {
                g.Clear(Color.FromArgb(20, 20, 20));
                g.InterpolationMode = InterpolationMode.HighQualityBicubic;
                g.DrawImage(ba, 0, 20, 480, 360);
                g.DrawImage(bb, 488, 20, 480, 360);
                g.DrawString("frame " + f, new Font("Arial", 10), new SolidBrush(Color.FromArgb(255, 220, 120)), 4, 3);
                bb.Save(Path.Combine(ReportDir, string.Format("kr_{0}_{1:D4}.png", Movie.name, f)), ImageFormat.Png);
            }
            return t;
        }

        static void Sheet(List<Bitmap> tiles)
        {
            int rows = (tiles.Count + 1) / 2;
            using (var s = new Bitmap(968 * 2, 380 * rows, PixelFormat.Format24bppRgb))
            {
                using (var g = Graphics.FromImage(s))
                {
                    g.Clear(Color.FromArgb(20, 20, 20));
                    for (int i = 0; i < tiles.Count; i++) g.DrawImage(tiles[i], (i % 2) * 968, (i / 2) * 380);
                }
                s.Save(Path.Combine(ReportDir, "kr_" + Movie.name + "_sheet.png"), ImageFormat.Png);
            }
            foreach (var t in tiles) t.Dispose();
        }
    }
}
