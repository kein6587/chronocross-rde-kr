# -*- coding: utf-8 -*-
"""Put the video track of one MP4 and the audio track of another into a new MP4 (no re-encoding).

The RAD converter writes MP4 (H.264 + AAC through Media Foundation) but cannot add a separate sound file, so the Korean
opening is encoded video-only from its frames and gets the original sound from a straight conversion of the shipped
movie (same length).

  python -I tools/mp4mux.py <video.mp4> <audio-source.mp4> <out.mp4>

Layout written: ftyp, moov (mvhd + video trak + audio trak), mdat (video samples, then audio samples). The traks are
copied as they are, except chunk offsets (stco/co64), track ids and the audio durations given in movie time units.
"""
import struct, sys

CONTAINERS = {b'moov', b'trak', b'mdia', b'minf', b'stbl', b'edts', b'dinf'}


class Box:
    def __init__(self, typ, data=b'', children=None):
        self.typ, self.data, self.children = typ, data, children

    def find(self, typ):
        for c in self.children or []:
            if c.typ == typ:
                return c
        return None

    def path(self, *types):
        b = self
        for t in types:
            b = b.find(t)
            if b is None:
                return None
        return b

    def bytes(self):
        payload = b''.join(c.bytes() for c in self.children) if self.children is not None else self.data
        return struct.pack('>I4s', 8 + len(payload), self.typ) + payload


def parse(buf, start, end):
    out = []
    pos = start
    while pos + 8 <= end:
        size, typ = struct.unpack('>I4s', buf[pos:pos + 8])
        hdr = 8
        if size == 1:
            size = struct.unpack('>Q', buf[pos + 8:pos + 16])[0]
            hdr = 16
        elif size == 0:
            size = end - pos
        if typ in CONTAINERS:
            out.append(Box(typ, children=parse(buf, pos + hdr, pos + size)))
        else:
            out.append(Box(typ, data=buf[pos + hdr:pos + size]))
        out[-1].pos, out[-1].hdr, out[-1].size = pos, hdr, size
        pos += size
    return out


def handler(trak):
    return trak.path(b'mdia', b'hdlr').data[8:12]


def full(data):
    return data[0], data[4:]


def table_stco(stbl):
    b = stbl.find(b'stco')
    if b is not None:
        n = struct.unpack('>I', b.data[4:8])[0]
        return b, list(struct.unpack('>%dI' % n, b.data[8:8 + 4 * n]))
    b = stbl.find(b'co64')
    n = struct.unpack('>I', b.data[4:8])[0]
    return b, list(struct.unpack('>%dQ' % n, b.data[8:8 + 8 * n]))


def set_offsets(stbl, offs):
    """write chunk offsets back (as stco when they fit in 32 bits)"""
    old = stbl.find(b'stco') or stbl.find(b'co64')
    if max(offs) < 2 ** 32:
        new = Box(b'stco', data=b'\0\0\0\0' + struct.pack('>I', len(offs)) + struct.pack('>%dI' % len(offs), *offs))
    else:
        new = Box(b'co64', data=b'\0\0\0\0' + struct.pack('>I', len(offs)) + struct.pack('>%dQ' % len(offs), *offs))
    stbl.children[stbl.children.index(old)] = new


def chunk_sizes(stbl):
    """bytes per chunk from stsc + stsz"""
    _, offs = table_stco(stbl)
    d = stbl.find(b'stsc').data
    n = struct.unpack('>I', d[4:8])[0]
    stsc = [struct.unpack('>III', d[8 + 12 * i:20 + 12 * i]) for i in range(n)]
    d = stbl.find(b'stsz').data
    ssize, count = struct.unpack('>II', d[4:12])
    sizes = [ssize] * count if ssize else list(struct.unpack('>%dI' % count, d[12:12 + 4 * count]))
    per = []
    for i in range(len(offs)):
        c = i + 1
        spc = [e[1] for e in stsc if e[0] <= c][-1]
        per.append(spc)
    out, k = [], 0
    for spc in per:
        out.append(sum(sizes[k:k + spc]))
        k += spc
    assert k == len(sizes), (k, len(sizes))
    return out


def tkhd_set(tkhd, track_id=None, duration=None):
    v = tkhd.data[0]
    d = bytearray(tkhd.data)
    if v == 0:
        if track_id is not None:
            d[12:16] = struct.pack('>I', track_id)
        if duration is not None:
            d[20:24] = struct.pack('>I', duration)
    else:
        if track_id is not None:
            d[20:24] = struct.pack('>I', track_id)
        if duration is not None:
            d[28:36] = struct.pack('>Q', duration)
    tkhd.data = bytes(d)


def tkhd_duration(tkhd):
    return struct.unpack('>I', tkhd.data[20:24])[0] if tkhd.data[0] == 0 else struct.unpack('>Q', tkhd.data[28:36])[0]


def mvhd_info(mvhd):
    if mvhd.data[0] == 0:
        return struct.unpack('>II', mvhd.data[12:20])
    return struct.unpack('>IQ', mvhd.data[20:32])


def mvhd_set(mvhd, duration, next_id):
    d = bytearray(mvhd.data)
    if d[0] == 0:
        d[16:20] = struct.pack('>I', duration)
    else:
        d[24:32] = struct.pack('>Q', duration)
    d[-4:] = struct.pack('>I', next_id)
    mvhd.data = bytes(d)


def main(vpath, apath, opath):
    vb, ab = open(vpath, 'rb').read(), open(apath, 'rb').read()
    vtop, atop = parse(vb, 0, len(vb)), parse(ab, 0, len(ab))
    vmoov = [b for b in vtop if b.typ == b'moov'][0]
    amoov = [b for b in atop if b.typ == b'moov'][0]
    vtrak = [t for t in vmoov.children if t.typ == b'trak' and handler(t) == b'vide'][0]
    atrak = [t for t in amoov.children if t.typ == b'trak' and handler(t) == b'soun'][0]
    ftyp = [b for b in vtop if b.typ == b'ftyp'][0]
    vts, vdur = mvhd_info(vmoov.find(b'mvhd'))
    ats, adur = mvhd_info(amoov.find(b'mvhd'))
    # audio durations in the new movie time units
    a_tk = tkhd_duration(atrak.find(b'tkhd'))
    tkhd_set(atrak.find(b'tkhd'), track_id=2, duration=int(round(a_tk * vts / ats)))
    tkhd_set(vtrak.find(b'tkhd'), track_id=1)
    elst = atrak.path(b'edts', b'elst')
    if elst is not None:
        raise SystemExit('audio track has an edit list: not handled')
    # sample data: every video chunk and every audio chunk, in that order
    vstbl = vtrak.path(b'mdia', b'minf', b'stbl')
    astbl = atrak.path(b'mdia', b'minf', b'stbl')
    _, voffs = table_stco(vstbl)
    _, aoffs = table_stco(astbl)
    vsizes, asizes = chunk_sizes(vstbl), chunk_sizes(astbl)
    vdata = [vb[o:o + s] for o, s in zip(voffs, vsizes)]
    adata = [ab[o:o + s] for o, s in zip(aoffs, asizes)]
    mvhd = vmoov.find(b'mvhd')
    mvhd_set(mvhd, max(vdur, int(round(adur * vts / ats))), 3)
    moov = Box(b'moov', children=[mvhd, vtrak, atrak])
    # offsets do not change the moov size, so place it, then fill the offsets
    set_offsets(vstbl, [0] * len(vdata))
    set_offsets(astbl, [0] * len(adata))
    head = len(ftyp.bytes()) + len(moov.bytes())
    total = sum(map(len, vdata)) + sum(map(len, adata))
    big = total + 8 >= 2 ** 32
    pos = head + (16 if big else 8)
    vo, ao = [], []
    for c in vdata:
        vo.append(pos)
        pos += len(c)
    for c in adata:
        ao.append(pos)
        pos += len(c)
    set_offsets(vstbl, vo)
    set_offsets(astbl, ao)
    assert len(ftyp.bytes()) + len(moov.bytes()) == head
    with open(opath, 'wb') as f:
        f.write(ftyp.bytes())
        f.write(moov.bytes())
        if big:
            f.write(struct.pack('>I4sQ', 1, b'mdat', total + 16))
        else:
            f.write(struct.pack('>I4s', total + 8, b'mdat'))
        for c in vdata:
            f.write(c)
        for c in adata:
            f.write(c)
    print('wrote %s: video %d chunks (%.1f MB), audio %d chunks (%.1f MB), %.3f s' %
          (opath, len(vdata), sum(map(len, vdata)) / 1e6, len(adata), sum(map(len, adata)) / 1e6,
           max(vdur, adur * vts / ats) / vts))


if __name__ == '__main__':
    main(*sys.argv[1:4])
