# -*- coding: utf-8 -*-
"""Hangul name entry for the official CHRONOCROSS.exe (the launcher's CHRONO CROSS button) -> build/cc/cc_exe_patch.json

With the launcher language 日本語 (our Korean slot) RDE's name entry shows the kana pages of the PS1 game font: a cell is
a game-font code, and the exe turns it into a character through one compiled table of UTF-16 units in .rdata (single
byte codes at table + 2 * (code - 0x20), F8xx.. at table + 2 * (code - 0xF720), read at 00420C71 / 00420C8E; the code
there, from 00420C17, takes a page cell index 0x0B..0x124 -> code 0x76..0xFF, 0xF800..0xF88F). Pointing the codes of the two kana pages at Hangul
syllables gives two Hangul pages, as tools/oc_exe_patch.py does for OpenCross, with the same 161 codes and syllables
(oc_exe_patch.grid_glyphs: page 1 = initials ㄱ..ㅅ, page 2 = ㅇ..ㅎ), so the two programs show the same pages.
RDE keeps a typed name host-side (ext_save.dat, UTF-8) and draws it with the language's fonts; font.dat's JP fonts hold
these syllables. The PS1 name records keep the default kana either way (OpenCross docs/formats/save.md 7 and 9.1).
The screen's words (prompt, page and button labels) are UTF-8 literals in .rdata: they get OpenCross's Korean for the
same words (text/oc_exe_strings.tsv), in the same bytes or fewer, NUL padded.

  python -I tools/cc_exe_patch.py      backup/CHRONOCROSS.exe (the original) -> build/cc/CHRONOCROSS.exe (for tests)
                                       and build/cc/cc_exe_patch.json (the installer's input)

The spec has the format of rd_exe_patch.json: the installer patches the player's CHRONOCROSS.exe only when its SHA-256 is
original_sha256 (each edit's old bytes are checked too) and keeps the result only when it is patched_sha256. Check the
result with tests/cc_name_check.py (the exe's own lookup code run in tests/x86emu.py).
"""
import hashlib, json, os, struct, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import oc_exe_patch                                     # noqa: E402  grid_glyphs(), load_table(), sections(), find_all()

ORIG = os.path.join(ROOT, 'backup', 'CHRONOCROSS.exe')
OUT_DIR = os.path.join(ROOT, 'build', 'cc')
OUT = os.path.join(OUT_DIR, 'CHRONOCROSS.exe')
SPEC = os.path.join(OUT_DIR, 'cc_exe_patch.json')
# the table's entries for codes 0x20..0x27: space ( ) - , + . /
TABLE_HEAD = struct.pack('<8H', 0x20, 0x28, 0x29, 0x2D, 0x2C, 0x2B, 0x2E, 0x2F)
# the name entry screen's words, as text/oc_exe_strings.tsv has them for OpenCross
WORDS = ['名前を入力して下さい', 'カタカナ', 'ひらがな', '英数字', '決定', '初期化']


def sha(b):
    return hashlib.sha256(b).hexdigest().upper()


def table_offset(code):
    """byte offset of a game-font code's UTF-16 unit from the table's entry for code 0x20"""
    return 2 * (code - 0x20 if code < 0x100 else code - 0xF720)


def find_table(data, lo, hi):
    t = data.find(TABLE_HEAD, lo, hi)
    if t < 0 or data.find(TABLE_HEAD, t + 1, hi) >= 0:
        raise SystemExit('the glyph table is not in .rdata exactly once')
    return t


def edits_for(data):
    """[(file offset, old bytes, new bytes)] of the table entries and the words"""
    lo, hi = oc_exe_patch.sections(data)['.rdata']
    t = find_table(data, lo, hi)
    out = []
    for code, syl, page, row, col in oc_exe_patch.grid_glyphs():
        at = t + table_offset(code)
        old = data[at:at + 2]
        if not 0x3040 <= struct.unpack('<H', old)[0] < 0x3100:
            raise SystemExit('code %X (%s page) is U+%04X in the table, not kana' % (code, page, struct.unpack('<H', old)[0]))
        out.append((at, old, struct.pack('<H', ord(syl))))
    korean = {jp: ko for enc, jp, ko, where in oc_exe_patch.load_table()}
    for jp in WORDS:
        ko = korean[jp]
        old = jp.encode('utf-8') + b'\0'
        new = ko.encode('utf-8')
        if len(new) > len(old) - 1:
            raise SystemExit('too long: %s -> %s (%d > %d bytes)' % (jp, ko, len(new), len(old) - 1))
        hits = oc_exe_patch.find_all(data, lo, hi, old, 1, b'\0')
        if len(hits) != 1:
            raise SystemExit('%s: %d places in .rdata, expected one' % (jp, len(hits)))
        out.append((hits[0], old, new + b'\0' * (len(old) - len(new))))
        print('  %s -> %s' % (jp, ko))
    print('  name entry: glyph table at 0x%X, %d codes -> Hangul' % (t, len(oc_exe_patch.grid_glyphs())))
    return out


def runs(edits):
    """the byte edits merged into runs of adjacent changed bytes: [(offset, old, new)]"""
    byte = {}
    for at, old, new in edits:
        for k in range(len(old)):
            if old[k] != new[k]:
                byte[at + k] = (old[k], new[k])
    out = []
    for at in sorted(byte):
        if out and out[-1][0] + len(out[-1][1]) == at:
            out[-1][1].append(byte[at][0])
            out[-1][2].append(byte[at][1])
        else:
            out.append([at, bytearray([byte[at][0]]), bytearray([byte[at][1]])])
    return [(at, bytes(o), bytes(n)) for at, o, n in out]


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    if not os.path.exists(ORIG):
        raise SystemExit('missing %s: the game\'s original CHRONOCROSS.exe (tools/setup.py copies it)' % ORIG)
    data = open(ORIG, 'rb').read()
    print('original %s  sha256 %s' % (ORIG, sha(data)[:16]))
    edits = runs(edits_for(data))
    patched = bytearray(data)
    for at, old, new in edits:
        assert patched[at:at + len(old)] == old
        patched[at:at + len(new)] = new
    patched = bytes(patched)
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(OUT, 'wb') as f:
        f.write(patched)
    spec = {'exe': 'CHRONOCROSS.exe', 'original_sha256': sha(data), 'patched_sha256': sha(patched),
            'edits': [['%X' % at, old.hex().upper(), new.hex().upper()] for at, old, new in edits]}
    with open(SPEC, 'w', encoding='utf-8') as f:
        json.dump(spec, f, separators=(',', ':'))
    print('%d edits, %d bytes -> %s  sha256 %s' % (len(edits), sum(len(o) for _, o, _ in edits), OUT, spec['patched_sha256'][:16]))
    print('spec ->', SPEC)


if __name__ == '__main__':
    main()
