# -*- coding: utf-8 -*-
"""The jamo name entry of opencross.exe (tools/oc_name_kr.py), by running the patched exe's own code: no game and no
window. Windows maps the exe as it does for the game (LoadLibraryEx, DONT_RESOLVE_DLL_REFERENCES: none of its code runs
on loading), and its functions are called on objects made here.

  python -I tests/oc_name_check.py <original opencross.exe> <patched opencross.exe> [<original> <patched> ...]
                                   [--font <font.dat>]

A problem ends with exit code 1.
1. ps1_page, called for the two pages: the jamo, the special characters (oc_name_kr.pages); the 161 syllables of the
   save's name record keep their codes in kJpGlyphChars
2. NameEntry::press: every initial + vowel (+ final), typed cell by cell; the compound vowels and finals; the last cell
   of a full name
3. random keys (cells of the three pages, backspace, the name cursor) against a model of the rules, and the original exe
   against the game's own rule: the harness itself is right. Keys go in through press and through NameEntry::update,
   the way the game sends them (the compiler put some of press into update)
4. moving about the grid and the buttons, both ways in, against the game's rules with row 6 as page 1's last
5. LABELS (draw's cell call), with DrawList::text replaced by a recorder in this process: the three labels once, left of
   the panel, at the middle of their rows, the group under the cursor lit; every cell in its group's colour, the cell
   under the cursor and the other pages as the game draws them; the registers the loop needs unharmed; an exception
   could unwind through its frame (its .pdata entry, by RtlVirtualUnwind)
6. the patched exe differs from the original only where the jamo edits, the table and the package's other edits are
7. (--font, default build/font.dat when it is there) the six Japanese-slot fonts hold every character of the two pages
"""
import ctypes
import hashlib
import json
import os
import random
import struct
import sys
import zipfile

sys.stdout.reconfigure(encoding='utf-8')
sys.dont_write_bytecode = True
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import oc_exe_patch                                                  # noqa: E402
import oc_name_kr as nk                                              # noqa: E402
from oc_new_strings import PE                                        # noqa: E402

args = sys.argv[1:]
font = os.path.join(ROOT, 'build', 'font.dat')
if '--font' in args:
    font = args[args.index('--font') + 1]
    del args[args.index('--font'):args.index('--font') + 2]
if len(args) < 2 or len(args) % 2:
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
NAV = {UP: 0, DOWN: 1, LEFT: 2, RIGHT: 3, CONFIRM: 4, BACKSPACE: 5, POS_LEFT: 6, POS_RIGHT: 7}   # struct Nav, one bool each
PAGES = nk.pages()
PS1_PAGE = nk.H('48895C2410 48896C2418 56 57 4156 4883EC20 498BE8 8BFA 33D2 41B890010000')     # ps1_page's beginning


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
            self.pos = min(i + 1, MAX - 1)
        elif k == BACKSPACE:
            self.buf[self.pos] = BLANK
            self.pos = max(0, self.pos - 1)
        elif k == POS_LEFT:
            self.pos = max(0, self.pos - 1)
        elif k == POS_RIGHT:
            self.pos = min(MAX - 1, self.pos + 1)


class Walk:
    """NameEntry::press's moves: (in the buttons, button, page, row, column)"""

    def __init__(self, jamo):
        self.last = lambda page: nk.LAST_ROW if jamo and page == 0 else 9
        self.s = [True, 0, 0, 0, 0]

    def key(self, k):
        s = self.s
        if k == CONFIRM:                                             # on a page's button: into the grid
            if s[0] and s[1] < 3:
                s[0] = False
                s[3] = min(s[3], self.last(s[2]))
        elif s[0]:
            if k in (UP, DOWN):
                s[1] = (s[1] + (1 if k == DOWN else -1)) % 5
                if s[1] < 3:
                    s[2] = s[1]
        elif k == UP and s[3] > 0:
            s[3] -= 1
        elif k == DOWN and s[3] < self.last(s[2]):
            s[3] += 1
        elif k == LEFT and s[4] > 0:
            s[4] -= 1
        elif k == RIGHT and s[4] < 9:
            s[4] += 1
        else:
            s[0] = True


# ---------------------------------------------------------------- the exe
k32 = ctypes.WinDLL('kernel32', use_last_error=True)
ntdll = ctypes.WinDLL('ntdll')
P, U32, I32, F32 = ctypes.c_void_p, ctypes.c_uint32, ctypes.c_int32, ctypes.c_float
k32.LoadLibraryExW.restype = P
k32.LoadLibraryExW.argtypes = [ctypes.c_wchar_p, P, U32]
k32.VirtualAlloc.restype = P
k32.VirtualAlloc.argtypes = [P, ctypes.c_size_t, U32, U32]
k32.VirtualProtect.argtypes = [P, ctypes.c_size_t, U32, ctypes.POINTER(U32)]
ntdll.RtlLookupFunctionEntry.restype = P
ntdll.RtlLookupFunctionEntry.argtypes = [ctypes.c_uint64, ctypes.POINTER(ctypes.c_uint64), P]
ntdll.RtlVirtualUnwind.restype = P
ntdll.RtlVirtualUnwind.argtypes = [U32, ctypes.c_uint64, ctypes.c_uint64, P, P, ctypes.POINTER(P), ctypes.POINTER(ctypes.c_uint64), P]


def load(path):
    base = k32.LoadLibraryExW(os.path.abspath(path), None, 1)
    if not base:
        raise SystemExit('LoadLibraryEx: error %d' % ctypes.get_last_error())
    return base


class Entry:
    """a NameEntry (name_entry.h's layout: lang_ 34, disc_ 40, buf_ 70, max_ B0, pos_ B4, in_buttons_ B9, row_ BC, col_ C0,
    button_ C4, page_ C8, buttons_ D0, pages_ E8, have_pages_ 598, sfx_'s _Impl 5F8)"""

    def __init__(self, press, pages, name, update=None):
        self.press, self.update, self.obj = press, update, (ctypes.c_ubyte * 0x700)()
        self.text = (U32 * 8)(*[ord(c) for c in (name + BLANK * MAX)[:MAX]])
        self.buttons = (I32 * 5)(0, 1, 2, 3, 4)
        q = lambda at, v: struct.pack_into('<Q', self.obj, at, v)    # noqa: E731
        self.set(0x34, 5)
        for at in (0x50, 0x90):                                      # default_, result_: empty, in place
            q(at + 0x18, 3)
        q(0x70, ctypes.addressof(self.text))
        q(0x80, MAX)
        q(0x88, 7)
        self.set(0xB0, MAX)
        q(0xD0, ctypes.addressof(self.buttons))
        q(0xD8, ctypes.addressof(self.buttons) + 20)
        q(0xE0, ctypes.addressof(self.buttons) + 20)
        for n, page in enumerate(pages):
            for (r, c), ch in page.items():
                struct.pack_into('<I', self.obj, 0xE8 + 400 * n + 40 * r + 4 * c, ord(ch))
        self.obj[0x598] = 1

    def set(self, at, v):
        struct.pack_into('<i', self.obj, at, v)

    def get(self, at):
        return struct.unpack_from('<i', self.obj, at)[0]

    def key(self, k, page=0, rc=None):
        if rc is not None:
            for at, v in ((0xBC, rc[0]), (0xC0, rc[1]), (0xC8, page)):
                self.set(at, v)
        if self.update:
            nav = (ctypes.c_ubyte * 16)()
            nav[NAV[k]] = 1
            self.update(ctypes.addressof(self.obj), ctypes.addressof(nav), 1 / 60)
        else:
            self.press(ctypes.addressof(self.obj), k)

    def state(self):
        return ''.join(chr(c) for c in self.text[:MAX]), self.get(0xB4)

    def place(self):
        return [bool(self.obj[0xB9]), self.get(0xC4), self.get(0xC8), self.get(0xBC), self.get(0xC0)]


def table_of(pe):
    lo, hi = pe.section('.rdata')
    _, entries = oc_exe_patch.glyph_table(pe.b, lo, hi)
    return {c: struct.unpack_from('<I', pe.b, at + 4)[0] for c, at in entries.items()}


def alnum_page(tab):
    """ps1_page's third page: A-Z from 0DAh, a-z from 0F800h, digits from 0D0h, ten to a row (JpGlyphs completes the
    codes the table lacks with the full-width characters)"""
    page = {(r, c): '\0' for r in range(10) for c in range(10)}
    for first, row, n, full in ((0xDA, 0, 26, 0xFF21), (0xF800, 3, 26, 0xFF41), (0xD0, 6, 10, 0xFF10)):
        for i in range(n):
            page[(row + i // 10, i // 5 % 2 * 5 + i % 5)] = chr(tab.get(first + i) or full + i)
    return page


# ---------------------------------------------------------------- LABELS: called as draw's loop calls it
class Caller:
    """a little function that loads the registers draw's cell loop holds and makes its call; it returns with what they
    hold after it"""
    FIELDS = '<QQiiiIfffIQQ'                                        # entry, list, face, row, column, colour, y, x, scale, -, text, target

    def __init__(self):
        code = bytes.fromhex(
            '53 56 57 55 4154 4155'                                  # push rbx, rsi, rdi, rbp, r12, r13
            '4881EC88000000 48 89CD 0F29742470'                      # sub rsp, 88h / mov rbp, rcx / movaps [rsp+70h], xmm6
            '4C8B6D00 4C8B6508 8B7510 8B7D14 8B5D18'                 # r13, r12, esi, edi, ebx
            'F30F107528 F30F105D24 8B4520 89442420'                  # xmm6 scale, xmm3 x, y -> [rsp+20h]
            '8B451C 89442428 F30F11742430 C744243801000000'          # colour, scale, centred
            '4C8B4530 89F2 4C89E1 FF5538'                            # r8 text / mov edx, esi / mov rcx, r12 / call [rbp+38h]
            '4C896D40 4C896548 897550 897D54 895D58 F30F11755C'      # what they hold now
            '0F28742470 4881C488000000 415D 415C 5D 5F 5E 5B C3')
        self.at = k32.VirtualAlloc(None, 0x1000, 0x3000, 0x40)
        ctypes.memmove(self.at, code, len(code))
        self.fn = ctypes.WINFUNCTYPE(None, P)(self.at)

    def __call__(self, entry, row, col, colour, y, x, scale, text, target):
        regs = (ctypes.addressof(entry.obj), 0x1234567890, 7, row, col)
        block = (ctypes.c_ubyte * 0x60)()
        struct.pack_into(self.FIELDS, block, 0, *regs, colour, y, x, scale, 0, text, target)
        self.fn(ctypes.addressof(block))
        after = struct.unpack_from('<QQiiif', block, 0x40)
        return after[:5] == regs and abs(after[5] - scale) < 1e-6


class U32String:
    """a std::u32string of one character, in place"""

    def __init__(self, ch):
        self.raw = (ctypes.c_ubyte * 32)()
        struct.pack_into('<IIQQQ', self.raw, 0, ord(ch), 0, 0, 1, 3)


def check_labels(base, pe, pages, at):
    calls = []

    def text(lst, face, s, x, y, colour, scale, align):
        size, cap = struct.unpack('<QQ', ctypes.string_at(s + 16, 16))
        chars = ctypes.string_at(s, 4 * size).decode('utf-32-le') if cap == 3 and size <= 3 else '?'
        calls.append((lst, face, chars, x, y, colour, scale, align))
        ctypes.memmove(s, struct.pack('<IIQQQ', 0, 0, 0, 0, 3), 32)  # moved from, as the real one leaves it

    cb = ctypes.WINFUNCTYPE(None, P, U32, P, F32, F32, U32, F32, I32)(text)
    target = base + at['text']
    was = U32()
    k32.VirtualProtect(target, 16, 0x40, ctypes.byref(was))
    keep = ctypes.string_at(target, 12)
    ctypes.memmove(target, b'\x48\xB8' + struct.pack('<Q', ctypes.cast(cb, P).value) + b'\xFF\xE0', 12)   # -> the recorder
    call = Caller()
    drawn = 0
    try:
        for page, cells in enumerate(pages):
            for inside, frow, fcol in [(False, 0, 0)] + [(True, r, c) for r in range(10) for c in range(0, 10, 3)]:
                e = Entry(None, pages, '')
                e.obj[0xB9] = 0 if inside else 1
                for off, v in ((0xBC, frow), (0xC0, fcol), (0xC8, page)):
                    e.set(off, v)
                calls.clear()
                want = []
                for (r, c), ch in sorted(cells.items()):
                    if ch == '\0':
                        continue
                    focus = inside and (r, c) == (frow, fcol)
                    colour = nk.FOCUS if focus else nk.NORMAL
                    x, y = 396.5 + 80 * c, 128.25 + 53.3 * r
                    if page == 0 and (r, c) == (0, 0):
                        for g in (2, 1, 0):
                            lit = inside and nk.GROUPS[frow] == g
                            want.append((nk.GROUP_LABELS[g], x + nk.LABEL_DX, y + nk.LABEL_DY[g], nk.FOCUS if lit else nk.LABEL_TINTS[g]))
                    if page == 0 and not focus:
                        colour = nk.TINTS[nk.GROUPS[r]] if nk.GROUPS[r] < 3 else nk.NORMAL
                    want.append((ch, x, y, colour))
                    s = U32String(ch)
                    if not call(e, r, c, nk.FOCUS if focus else nk.NORMAL, y, x, 0.35, ctypes.addressof(s.raw), base + at['labels']):
                        fail('page %d cell %d,%d: a register the loop needs changed' % (page + 1, r, c))
                got = [(c[2], c[3], c[4], c[5]) for c in calls]
                drawn += len(got)
                same = len(got) == len(want) and all(g[0] == w[0] and g[3] == w[3] and abs(g[1] - w[1]) < 0.01 and abs(g[2] - w[2]) < 0.01
                                                     for g, w in zip(got, want))
                if not same or any((c[0], c[1], c[7]) != (0x1234567890, 7, 1) or abs(c[6] - 0.35) > 1e-6 for c in calls):
                    first = next((k for k, (g, w) in enumerate(zip(got, want)) if g != w), min(len(got), len(want)))
                    fail('page %d, cursor %s: call %d is %r, not %r' % (page + 1, (inside, frow, fcol), first, got[first:first + 1], want[first:first + 1]))
    finally:
        ctypes.memmove(target, keep, 12)
        k32.VirtualProtect(target, 16, was.value, ctypes.byref(was))
    print('  labels and colours: %d drawings, page 1: %s' % (drawn, ' '.join(nk.GROUP_LABELS)))
    # an exception passing LABELS' frame: from the instruction after its call back to its caller
    b = pe.b
    code = b.find(b'\xFF\x4C\x24\x6C', pe.rva2off(at['labels']))     # dec dword [rsp+6Ch], right after the call
    pc = base + pe.off2rva(code)[0]
    image = ctypes.c_uint64()
    entry = ntdll.RtlLookupFunctionEntry(pc, ctypes.byref(image), None)
    stack = (ctypes.c_uint64 * 64)()
    top = (ctypes.addressof(stack) + 15) // 16 * 16
    ctypes.memmove(top + 0x78, struct.pack('<Q', 0x1122334455667788), 8)
    ctx = (ctypes.c_ubyte * (1232 + 16))()
    c = (ctypes.addressof(ctx) + 15) // 16 * 16
    ctypes.memmove(c + 0x98, struct.pack('<Q', top), 8)
    ctypes.memmove(c + 0xF8, struct.pack('<Q', pc), 8)
    if not entry:
        return fail('LABELS has no .pdata entry')
    ntdll.RtlVirtualUnwind(0, image.value, pc, entry, c, ctypes.byref(P()), ctypes.byref(ctypes.c_uint64()), None)
    rsp, rip = struct.unpack('<Q', ctypes.string_at(c + 0x98, 8))[0], struct.unpack('<Q', ctypes.string_at(c + 0xF8, 8))[0]
    if (rip, rsp) != (0x1122334455667788, top + 0x80):
        fail('LABELS unwinds to %X, rsp %+d' % (rip, rsp - top))


def check(orig_path, path):
    orig, pe = PE(orig_path), PE(path)
    print('== %s: %s' % (pe.version, os.path.basename(path)))
    at = nk.edits_of(orig)[1]
    f = orig.func_at(orig.off2rva(at['insert'])[0])
    base, obase = load(path), load(orig_path)

    # 1. the pages
    where = {}
    ps1_page = ctypes.WINFUNCTYPE(P, P, I32, P)(base + orig.off2rva(nk.one(orig, PS1_PAGE, 'ps1_page'))[0])
    pages = []
    for n, (name, want) in enumerate(PAGES):
        grid = (U32 * 102)(*[0xCCCCCCCC] * 102)
        ps1_page(ctypes.addressof(grid) + 4, n, None)
        got = {(r, c): chr(grid[1 + 10 * r + c]) for r in range(10) for c in range(10)}
        if grid[0] != 0xCCCCCCCC or grid[101] != 0xCCCCCCCC:
            fail('page %d: written past the grid' % (n + 1))
        for rc in want:
            if got[rc] != want[rc]:
                fail('page %d cell %s: U+%04X, not U+%04X' % (n + 1, rc, ord(got[rc]), ord(want[rc])))
        pages.append(got)
    tab = table_of(pe)
    pages.append(alnum_page(tab))
    for code, s, *_ in oc_exe_patch.grid_glyphs():
        if tab.get(code) != ord(s):
            fail('the name record code %X is U+%04X, not %s' % (code, tab.get(code, 0), s))
    changed = sum(tab[c] != v for c, v in table_of(orig).items()) - len(oc_exe_patch.grid_glyphs())
    print('  pages: %s cells; name record codes %d, other table entries changed %d' % (
        ' + '.join(str(sum(c != '\0' for c in p.values())) for p in pages), len(oc_exe_patch.grid_glyphs()), changed))
    if changed:
        fail('kJpGlyphChars has other changed entries')
    for n, page in enumerate(pages):
        for rc, ch in page.items():
            if ch != '\0':
                where.setdefault(ch, (n, rc))

    # 2. every syllable, cell by cell
    sig = ctypes.WINFUNCTYPE(None, P, I32)
    press, opress = sig(base + f[0]), sig(obase + f[0])
    upd = ctypes.WINFUNCTYPE(None, P, P, F32)
    update, oupdate = upd(base + at['update']), upd(obase + at['update'])
    n = 0
    e = Entry(press, pages, '')
    for ci in nk.CHO:
        for vi in nk.JUNG:
            keys = [where[ci], where[vi]] if vi != nk.HIDDEN_VOWEL else [where[ci], where['ㅜ'], where['ㅔ']]
            for t in range(28):
                e.text[:] = [0x3000] * 8
                e.set(0xB4, 0)
                e.obj[0xCC] = 0xFF
                for page, rc in keys + ([where[chr(nk.FINAL_CP + t)]] if t else []):
                    e.key(CONFIRM, page, rc)
                n += 1
                want_ch = chr(0xAC00 + (nk.CHO.index(ci) * 21 + nk.JUNG.index(vi)) * 28 + t)
                if e.state() != (want_ch + BLANK * 5, 1):
                    fail('%s%s + final %d: %r' % (ci, vi, t, e.state()))
    fin = lambda x: chr(nk.FINAL_CP + nk.JONG.index(x) + 1)           # noqa: E731
    compounds = [(['ㅎ'] + list(p), chr(0xAC00 + (18 * 21 + nk.JUNG.index(r)) * 28)) for p, r in nk.VOWEL_PAIRS.items()]
    compounds += [(['ㅎ', 'ㅏ'] + [fin(x) for x in p], chr(ord('하') + nk.JONG.index(r) + 1)) for p, r in nk.FINAL_PAIRS.items()]
    for keys, made in compounds:
        for pos in (0, 5):                                           # the first cell, and the last cell of a full name
            e = Entry(press, pages, '가' * 6)
            e.set(0xB4, pos)
            e.obj[0xCC] = 0xFF
            for k in keys:
                e.key(CONFIRM, *where[k])
            n += 1
            wanted = ('가' * pos + made + '가' * (5 - pos), min(pos + 1, 5))
            if e.state() != wanted:
                fail('%s at %d: %r, not %r' % (keys, pos, e.state(), wanted))
    print('  syllables and compounds: %d typed' % n)

    # 3. random keys against the model; the original against the game's own rule
    rnd = random.Random(20261222)
    cells = [(p, rc) for p, page in enumerate(pages) for rc in page]
    jamo_cells = [(0, rc) for rc, ch in pages[0].items() if ch != '\0']
    steps = 0
    for fn, ufn, jamo in ((press, update, True), (opress, oupdate, False)):
        for run in range(400):
            name = ''.join(rnd.choice('가나다세르주각') for _ in range(rnd.randrange(7)))
            e, m = Entry(fn, pages, name, ufn if run % 2 else None), Model(name, jamo)
            e.obj[0xCC] = rnd.choice((0xFF, 0xFF, 0, 3)) if jamo else 0xFF
            m.last = e.obj[0xCC] if e.obj[0xCC] < MAX else None
            for _ in range(60):
                k = rnd.choice((CONFIRM,) * 12 + (BACKSPACE, POS_LEFT, POS_RIGHT))
                if k == CONFIRM:
                    page, rc = rnd.choice(jamo_cells) if jamo and rnd.random() < 0.8 else rnd.choice(cells)
                    ch = pages[page][rc]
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

    # 4. the cursor about the grid and the buttons
    steps = 0
    for fn, ufn, jamo in ((press, None, True), (press, update, True), (opress, None, False), (opress, oupdate, False)):
        e, w = Entry(fn, pages, '', ufn), Walk(jamo)
        e.obj[0xB9] = 1
        for _ in range(20000):
            # CONFIRM only on a page's button (in the grid it types; Confirm and Default do other things)
            k = CONFIRM if w.s[0] and w.s[1] < 3 and rnd.random() < 0.4 else rnd.choice((UP, DOWN, DOWN, LEFT, RIGHT))
            before = list(w.s)
            e.key(k)
            w.key(k)
            steps += 1
            if e.place() != w.s:
                fail('%s, %s: key %d at %s: %s, not %s' % ('patched' if jamo else 'original', 'update' if ufn else 'press', k, before, e.place(), w.s))
                break
    print('  moves: %d, by press and by update, patched and original' % steps)
    check_labels(base, pe, pages, at)
    return orig, pe


def differences(orig, pe, spec):
    """6. every changed byte belongs to an edit of the jamo entry, a table entry, a string or byte edit of the spec"""
    a, b = orig.b, pe.b
    if len(a) != len(b):
        return fail('the files differ in size')
    sha = hashlib.sha256(a).hexdigest().upper()
    edits = (spec.get('name_jamo') or {}).get('versions', {}).get(sha, [])
    if not edits:
        return fail('the spec has no jamo edits for this original')
    spans = [(int(at, 16), int(at, 16) + len(new) // 2) for at, old, new in edits]
    lo, hi = orig.section('.rdata')
    t0, entries = oc_exe_patch.glyph_table(a, lo, hi)
    spans.append((t0, max(entries.values()) + 8))
    other = 0
    for blk in range(0, len(a), 1 << 16):
        if a[blk:blk + (1 << 16)] != b[blk:blk + (1 << 16)]:
            for i in range(blk, min(blk + (1 << 16), len(a))):
                if a[i] != b[i] and not any(s <= i < e for s, e in spans):
                    other += 1
    for at, old, new in edits:
        i = int(at, 16)
        if b[i:i + len(new) // 2].hex().upper() != new:
            fail('the edit at %s is not in the patched exe' % at)
    print('  jamo edits in place: %d; other changed bytes (the strings, the settings font, the log atlas): %d' % (len(edits), other))


def check_font(path):
    need = {ord(c) for _, cells in PAGES for c in cells.values()} - {0} | {ord(c) for s in nk.GROUP_LABELS for c in s}
    need |= {ord(c) for _, ko in nk.LABELS for c in ko}
    z = zipfile.ZipFile(path)
    names = ['%s_font_%s_70.spritefont' % (a, b) for a in ('large', 'small') for b in ('kb', 'kt', 'ik')]
    for n in names:
        with z.open(n) as f:
            count = struct.unpack('<8xI', f.read(12))[0]
            rec = f.read(32 * count)
        lack = need - {struct.unpack_from('<I', rec, 32 * i)[0] for i in range(count)}
        if lack:
            fail('%s lacks %d characters: %s' % (n, len(lack), ' '.join('U+%04X' % c for c in sorted(lack)[:12])))
    print('font: %d characters of the pages and labels in %d fonts of %s' % (len(need), len(names), os.path.relpath(path, ROOT)))


spec_path = os.path.join(ROOT, 'build', 'opencross', 'opencross_patch.json')
spec = json.load(open(spec_path, encoding='utf-8-sig')) if os.path.exists(spec_path) else {}
for i in range(0, len(args), 2):
    orig, pe = check(args[i], args[i + 1])
    if spec.get('name_jamo'):
        differences(orig, pe, spec)
if os.path.exists(font):
    check_font(font)
print('problems: %d' % bad)
sys.exit(1 if bad else 0)
