# -*- coding: utf-8 -*-
"""Pack build/lang/* into build/lang.dat (same entries and order as the original; changed files replaced).

  python -I tools/cc_pack.py
"""
import os, sys, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'backup', 'lang.dat')
LANG = os.path.join(ROOT, 'build', 'lang')
OUT = os.path.join(ROOT, 'build', 'lang.dat')


def main():
    src = zipfile.ZipFile(SRC)
    changed = 0
    with zipfile.ZipFile(OUT + '.tmp', 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as dst:
        for info in src.infolist():
            data = src.read(info.filename)
            p = os.path.join(LANG, *info.filename.split('/'))
            if not info.is_dir() and os.path.isfile(p):
                new = open(p, 'rb').read()
                if new != data:
                    data = new
                    changed += 1
            zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
            zi.compress_type = info.compress_type
            zi.external_attr = info.external_attr
            dst.writestr(zi, data)
    os.replace(OUT + '.tmp', OUT)
    z = zipfile.ZipFile(OUT)
    assert z.testzip() is None
    assert [i.filename for i in z.infolist()] == [i.filename for i in src.infolist()]
    print('wrote %s (%d bytes, %d entries, %d changed)' % (OUT, os.path.getsize(OUT), len(z.infolist()), changed))


if __name__ == '__main__':
    main()
