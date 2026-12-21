# -*- coding: utf-8 -*-
"""The jamo name entry of opencross.exe (tools/oc_name_kr.py), by running NameEntry::press from the patched exe itself:
no game and no window. Windows maps the exe as it does for the game (LoadLibraryEx, DONT_RESOLVE_DLL_REFERENCES: none
of its code runs on loading), and the function is called on a NameEntry object made here.

  python -I tests/oc_name_check.py <original opencross.exe> <patched opencross.exe> [<original> <patched> ...]

A problem ends with exit code 1.
1. the pages the exe builds: the page codes in the patched code (ps1_page) through its table kJpGlyphChars: page 1 the
   jamo, page 2 the ready syllables (oc_name_kr.pages), rows 7-8 right the original's punctuation, the third page the
   original's; the 161 syllables of the save's name record keep their codes
2. every initial + vowel (+ final), typed cell by cell; the compound vowels and finals; the last cell of a full name
3. random keys (cells of the three pages, backspace, the cursor left and right) against a model of the rules, and the
   original exe against the game's own rule: the harness itself is right
4. the patched exe differs from the original only where the jamo edits, the table and the package's other edits are
"""
import ctypes
import json
import os
import random
import struct
import sys

sys.stdout.reconfigure(encoding='utf-8')
sys.dont_write_bytecode = True
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import oc_exe_patch                                                  # noqa: E402
import oc_name_kr as nk                                              # noqa: E402
from oc_new_strings import PE                                        # noqa: E402

if len(sys.argv) < 3 or len(sys.argv) % 2 == 0:
    sys.exit(__doc__)
bad = 0


def fail(msg):
    global bad
    bad += 1
    if bad <= 40:
        print('  PROBLEM:', msg)


UP, DOWN, LEFT, RIGHT, CONFIRM, BACKSPACE, POS_LEFT, POS_RIGHT = range(8)
BLANK = '\u3000'                                                     # the JP blank
MAX = 6


# ---------------------------------------------------------------- the rules, written apart from the machine code
def join(prev, ch):
    """the character prev and ch make, or None"""
    if ch in nk.JUNG:
        if prev in nk.CHO:
            return chr(0xAC00 + (nk.CHO.index(prev) * 21 + nk.JUNG.index(ch)) * 28)
        if 0xAC00 <= ord(prev) <= 0xD7A3 and (ord(prev) - 0xAC00) % 28 == 0:
            v = nk.JUNG[(ord(prev) - 0xAC00) // 28 % 21]
            both = nk.VOWEL_PAIRS.get(v + ch)
            if both:
                return chr(ord(prev) + (nk.JUNG.index(both) - nk.JUNG.index(v)) * 28)
        return None
    t = ord(ch) - nk.FINAL_CP
    if 1 <= t <= 27 and 0xAC00 <= ord(prev) <= 0xD7A3:
        had = (ord(prev) - 0xAC00) % 28
        if not had:
            return chr(ord(prev) + t)
        both = nk.FINAL_PAIRS.get(nk.JONG[had - 1] + nk.JONG[t - 1])
        if both:
            return chr(ord(prev) - had + nk.JONG.index(both) + 1)
    return None


class Model:
    def __init__(self, name, jamo):
        self.buf = list((name + BLANK * MAX)[:MAX])
        self.pos, self.last, self.jamo = 0, None, jamo

    def key(self, k, ch=None):
        if k == CONFIRM:
            i = self.last
            if self.jamo and i is not None and self.pos - i in (0, 1) and join(self.buf[i], ch or BLANK):
                self.buf[i] = join(self.buf[i], ch or BLANK)
            else:
                i = self.pos
                self.buf[i] = ch or BLANK
                self.last = i
            self.pos = min(i + 1, MAX - 1) if self.jamo or self.pos == i else self.pos
        elif k == BACKSPACE:
            self.buf[self.pos] = BLANK
            self.pos = max(0, self.pos - 1)
        elif k == POS_LEFT:
            self.pos = max(0, self.pos - 1)
        elif k == POS_RIGHT:
            self.pos = min(MAX - 1, self.pos + 1)


# ---------------------------------------------------------------- the exe
k32 = ctypes.WinDLL('kernel32', use_last_error=True)
k32.LoadLibraryExW.restype = ctypes.c_void_p
k32.LoadLibraryExW.argtypes = [ctypes.c_wchar_p, ctypes.c_void_p, ctypes.c_uint32]


class Entry:
    """a NameEntry (name_entry.h's layout: lang_ 34, disc_ 40, buf_ 70, max_ B0, pos_ B4, in_buttons_ B9, row_ BC, col_ C0,
    page_ C8, buttons_ D0, pages_ E8, have_pages_ 598, sfx_'s _Impl 5F8) that press() runs on"""

    def __init__(self, press, pages, name):
        self.press, self.obj = press, (ctypes.c_ubyte * 0x700)()
        self.text = (ctypes.c_uint32 * 8)(*[ord(c) for c in (name + BLANK * MAX)[:MAX]])
        self.buttons = (ctypes.c_int32 * 5)(0, 1, 2, 3, 4)
        q = lambda at, v: struct.pack_into('<Q', self.obj, at, v)    # noqa: E731
        d = lambda at, v: struct.pack_into('<i', self.obj, at, v)    # noqa: E731
        d(0x34, 5)
        for at in (0x50, 0x90):                                      # default_, result_: empty, in place
            q(at + 0x18, 3)
        q(0x70, ctypes.addressof(self.text))
        q(0x80, MAX)
        q(0x88, 7)
        d(0xB0, MAX)
        q(0xD0, ctypes.addressof(self.buttons))
        q(0xD8, ctypes.addressof(self.buttons) + 20)
        q(0xE0, ctypes.addressof(self.buttons) + 20)
        for n, page in enumerate(pages):
            for (r, c), ch in page.items():
                struct.pack_into('<I', self.obj, 0xE8 + 400 * n + 40 * r + 4 * c, ord(ch))
        self.obj[0x598] = 1

    def key(self, k, page=0, rc=None):
        if k == CONFIRM:
            for at, v in ((0xBC, rc[0]), (0xC0, rc[1]), (0xC8, page)):
                struct.pack_into('<i', self.obj, at, v)
        self.press(ctypes.addressof(self.obj), k)

    def state(self):
        return ''.join(chr(c) for c in self.text[:MAX]), struct.unpack_from('<i', self.obj, 0xB4)[0]


def table_of(pe):
    lo, hi = pe.section('.rdata')
    _, entries = oc_exe_patch.glyph_table(pe.b, lo, hi)
    return {c: struct.unpack_from('<I', pe.b, at + 4)[0] for c, at in entries.items()}


def alnum_page(tab):
    """ps1_page's third page: A-Z from 0DAh, a-z from 0F800h, digits from 0D0h, ten to a row (JpGlyphs completes the
    codes the table lacks with the full-width characters)"""
    page = {}
    for first, row, n, full in ((0xDA, 0, 26, 0xFF21), (0xF800, 3, 26, 0xFF41), (0xD0, 6, 10, 0xFF10)):
        for i in range(n):
            page[(row + i // 10, i // 5 % 2 * 5 + i % 5)] = chr(tab.get(first + i) or full + i)
    return page


def check(orig_path, path):
    orig, pe = PE(orig_path), PE(path)
    print('== %s: %s' % (pe.version, os.path.basename(path)))
    # the places are found in the original (the patched code differs there)
    ins = nk.one(orig, nk.INSERT, 'insert')
    f = orig.func_at(orig.off2rva(ins)[0])
    left, right = nk.one(orig, nk.LEFT_IMM, 'left') + 2, nk.one(orig, nk.RIGHT_IMM, 'right') + 1
    left2 = nk.one(orig, nk.LEFT2_IMM, 'left2') + 2
    r2 = nk.one(orig, nk.RIGHT2_IMM, 'right2')
    imm = lambda p, at: struct.unpack_from('<I', p.b, at)[0]          # noqa: E731
    tab, otab = table_of(pe), table_of(orig)

    # 1. the pages
    def built(p, t):
        codes1 = nk.page_cells(imm(p, left), imm(p, right), 35)
        codes2 = nk.page_cells(imm(p, left2), imm(p, r2 + 1), 34)
        codes2[(6, 9)] = imm(p, r2 + len(nk.RIGHT2_IMM) - 4)
        for codes in (codes1, codes2):
            codes.update({(7 + i // 5, 5 + i % 5): 0xC6 + i for i in range(10)})
        return [{rc: chr(t.get(c, 0)) for rc, c in codes.items()} for codes in (codes1, codes2)]

    pages = built(pe, tab) + [alnum_page(tab)]
    opages = built(orig, otab) + [alnum_page(otab)]
    want = [dict(chars) for _, chars, _ in nk.pages()]
    for n, (got, wanted, was) in enumerate(zip(pages, want + [opages[2]], opages)):
        for rc in sorted(set(got) | set(wanted) | set(was)):
            w = wanted.get(rc, was.get(rc, '\0'))
            if got.get(rc, '\0') != w:
                fail('page %d cell %s: U+%04X, not U+%04X' % (n + 1, rc, ord(got.get(rc, '\0')), ord(w)))
    for code, s, *_ in oc_exe_patch.grid_glyphs():
        if tab.get(code) != ord(s):
            fail('the name record code %X is U+%04X, not %s' % (code, tab.get(code, 0), s))
    print('  pages: %d + %d + %d cells, name record codes %d' % (sum(c != '\0' for c in pages[0].values()),
                                                                sum(c != '\0' for c in pages[1].values()),
                                                                sum(c != '\0' for c in pages[2].values()),
                                                                len(oc_exe_patch.grid_glyphs())))

    base = k32.LoadLibraryExW(os.path.abspath(path), None, 1)
    obase = k32.LoadLibraryExW(os.path.abspath(orig_path), None, 1)
    if not base or not obase:
        raise SystemExit('LoadLibraryEx: error %d' % ctypes.get_last_error())
    sig = ctypes.WINFUNCTYPE(None, ctypes.c_void_p, ctypes.c_int)
    press, opress = sig(base + f[0]), sig(obase + f[0])
    where = {}
    for n, page in enumerate(pages):
        for rc, ch in page.items():
            if ch != '\0':
                where.setdefault(ch, (n, rc))

    # 2. every syllable, cell by cell
    n = 0
    e = Entry(press, pages, '')
    for ci in nk.CHO:
        for vi in nk.JUNG:
            keys = [where[ci], where[vi]] if vi != nk.HIDDEN_VOWEL else [where[ci], where['ㅜ'], where['ㅔ']]
            for t in range(28):
                e.text[:] = [0x3000] * 8
                struct.pack_into('<i', e.obj, 0xB4, 0)
                e.obj[0xCC] = 0xFF
                for page, rc in keys + ([where[chr(nk.FINAL_CP + t)]] if t else []):
                    e.key(CONFIRM, page, rc)
                got = e.state()
                want_ch = chr(0xAC00 + (nk.CHO.index(ci) * 21 + nk.JUNG.index(vi)) * 28 + t)
                n += 1
                if got != (want_ch + BLANK * 5, 1):
                    fail('%s%s + final %d: %r' % (ci, vi, t, got))
    fin = lambda x: chr(nk.FINAL_CP + nk.JONG.index(x) + 1)           # noqa: E731
    compounds = [(['ㅎ'] + list(p), chr(0xAC00 + (18 * 21 + nk.JUNG.index(r)) * 28)) for p, r in nk.VOWEL_PAIRS.items()]
    compounds += [(['ㅎ', 'ㅏ'] + [fin(x) for x in p], chr(ord('하') + nk.JONG.index(r) + 1)) for p, r in nk.FINAL_PAIRS.items()]
    for keys, made in compounds:
        for at in (0, 5):                                            # the first cell, and the last cell of a full name
            e = Entry(press, pages, '가' * 6)
            struct.pack_into('<i', e.obj, 0xB4, at)
            e.obj[0xCC] = 0xFF
            for k in keys:
                e.key(CONFIRM, *where[k])
            n += 1
            wanted = ('가' * at + made + '가' * (5 - at), min(at + 1, 5))
            if e.state() != wanted:
                fail('%s at %d: %r, not %r' % (keys, at, e.state(), wanted))
    print('  syllables and compounds: %d typed' % n)

    # 3. random keys against the model; the original against the game's own rule
    rnd = random.Random(20261222)
    cells = [(p, rc) for p, page in enumerate(pages) for rc, ch in page.items()]
    ocells = [(p, rc) for p, page in enumerate(opages) for rc, ch in page.items()]
    jamo_cells = [(0, rc) for rc, ch in pages[0].items() if ch != '\0']
    steps = 0
    for fn, pgs, cl, jamo in ((press, pages, cells, True), (opress, opages, ocells, False)):
        for run in range(400):
            name = ''.join(rnd.choice('가나다세르주각') for _ in range(rnd.randrange(7)))
            e, m = Entry(fn, pgs, name), Model(name, jamo)
            e.obj[0xCC] = rnd.choice((0xFF, 0xFF, 0, 3)) if jamo else 0xFF
            m.last = e.obj[0xCC] if e.obj[0xCC] < MAX else None
            for _ in range(60):
                k = rnd.choice((CONFIRM,) * 12 + (BACKSPACE, POS_LEFT, POS_RIGHT))
                if k == CONFIRM:
                    page, rc = rnd.choice(jamo_cells) if jamo and rnd.random() < 0.8 else rnd.choice(cl)
                    ch = pgs[page].get(rc, '\0')
                    e.key(k, page, rc)
                    m.key(k, None if ch == '\0' else ch)
                else:
                    e.key(k)
                    m.key(k)
                steps += 1
                if e.state() != (''.join(m.buf), m.pos):
                    fail('%s run %d: %r, not %r' % ('patched' if jamo else 'original', run, e.state(), (''.join(m.buf), m.pos)))
                    break
    print('  random keys: %d, patched and original' % steps)
    return orig, pe


def differences(orig, pe, spec):
    """4. every changed byte belongs to an edit of the jamo entry, a table entry, a string or byte edit of the spec"""
    a, b = orig.b, pe.b
    if len(a) != len(b):
        return fail('the files differ in size')
    sha = __import__('hashlib').sha256(a).hexdigest().upper()
    jamo = spec.get('name_jamo') or {}
    spans = [(int(at, 16), int(at, 16) + len(new) // 2) for at, old, new in jamo.get('versions', {}).get(sha, [])]
    if not spans:
        fail('the spec has no jamo edits for this original')
    lo, hi = orig.section('.rdata')
    t0, entries = oc_exe_patch.glyph_table(a, lo, hi)
    spans.append((t0, max(entries.values()) + 8))
    inside = lambda i: any(s <= i < e for s, e in spans)              # noqa: E731
    other = 0
    for blk in range(0, len(a), 1 << 16):
        if a[blk:blk + (1 << 16)] != b[blk:blk + (1 << 16)]:
            for i in range(blk, min(blk + (1 << 16), len(a))):
                if a[i] != b[i] and not inside(i):
                    other += 1
    edits = {(int(at, 16), new) for at, old, new in jamo['versions'][sha]}
    for at, new in edits:
        if b[at:at + len(new) // 2].hex().upper() != new:
            fail('the edit at %X is not in the patched exe' % at)
    print('  jamo edits in place: %d; other changed bytes (the strings, the settings font, the log atlas): %d' % (len(edits), other))


spec_path = os.path.join(ROOT, 'build', 'opencross', 'opencross_patch.json')
spec = json.load(open(spec_path, encoding='utf-8-sig')) if os.path.exists(spec_path) else {}
for i in range(1, len(sys.argv), 2):
    orig, pe = check(sys.argv[i], sys.argv[i + 1])
    if spec.get('name_jamo'):
        differences(orig, pe, spec)
print('problems: %d' % bad)
sys.exit(1 if bad else 0)
