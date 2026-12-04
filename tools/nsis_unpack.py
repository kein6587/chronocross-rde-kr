# -*- coding: utf-8 -*-
"""Unpack the data blocks of a solid-LZMA NSIS installer without running it.

  python -I tools/nsis_unpack.py <installer.exe> <out dir>
Blocks are written as block_NNN.bin; PE files are renamed after their OriginalFilename version string.
"""
import lzma, os, re, struct, sys


def pe_name(data):
    if data[:2] != b'MZ':
        return None
    m = re.search(rb'O\x00r\x00i\x00g\x00i\x00n\x00a\x00l\x00F\x00i\x00l\x00e\x00n\x00a\x00m\x00e\x00\x00\x00((?:[^\x00]\x00)+)', data)
    if m:
        return m.group(1).decode('utf-16-le')
    return 'unnamed.exe'


def main():
    src, out = sys.argv[1], sys.argv[2]
    b = open(src, 'rb').read()
    i = b.find(b'NullsoftInst')
    hlen, dlen = struct.unpack_from('<II', b, i + 12)
    data = b[i + 20:i - 8 + dlen]
    props = data[:5]
    lc, lp, pb = props[0] % 9, (props[0] // 9) % 5, props[0] // 45
    dict_size = struct.unpack_from('<I', props, 1)[0]
    dec = lzma.LZMADecompressor(lzma.FORMAT_RAW, filters=[{'id': lzma.FILTER_LZMA1, 'dict_size': dict_size, 'lc': lc, 'lp': lp, 'pb': pb}])
    try:
        raw = dec.decompress(data[5:])
    except lzma.LZMAError as e:
        raise SystemExit('LZMA error: %s' % e)
    print('decompressed %d bytes (props lc%d lp%d pb%d dict %d)' % (len(raw), lc, lp, pb, dict_size))
    p = 0
    hsize = struct.unpack_from('<I', raw, p)[0]
    p += 4 + hsize
    print('header %d bytes (first header says %d)' % (hsize, hlen))
    os.makedirs(out, exist_ok=True)
    n = 0
    while p + 4 <= len(raw):
        size = struct.unpack_from('<I', raw, p)[0] & 0x7FFFFFFF
        p += 4
        blob = raw[p:p + size]
        p += size
        name = pe_name(blob) or 'block_%03d.bin' % n
        dst = os.path.join(out, name)
        if os.path.exists(dst):
            dst = os.path.join(out, '%03d_%s' % (n, name))
        open(dst, 'wb').write(blob)
        print('  %-28s %9d B  %s' % (os.path.basename(dst), len(blob), blob[:4].hex()))
        n += 1


if __name__ == '__main__':
    main()
