# -*- coding: utf-8 -*-
"""Jamo name entry for OpenCross: pick a consonant, a vowel and a final, and they join into a syllable (as in RADICAL
DREAMERS, tools/rd_name_kr.py) -> build/opencross/oc_name_kr.json, which tools/oc_exe_patch.ps1 puts into the spec.

  python -I tools/oc_name_kr.py          for every backup/opencross_*.exe (the originals) -> build/opencross/oc_name_kr.json
  python -I tools/oc_name_kr.py --dump   also prints the pages (build/report/oc_name_jamo.txt has them too)

OpenCross's name entry (src/ui/title/name_entry.cpp) shows two kana pages of 10 x 10 cells built from PS1 glyph codes
(ps1_page: code -> character through the compiled table kJpGlyphChars) and writes the picked character into the name:
buf_[pos_] = ch, then pos_ moves on (NameEntry::press, inlined insert). The save's 16-byte name record uses the same
table, so the 161 syllables that oc_exe_patch.py put on the kana codes stay there: names in saves keep their codes.
The new cells use kanji codes instead, which only the PS1 discs' text uses:

  page 1 (tab ㄱ～ㅎ)  rows 0-1 the 19 initials, rows 2-3 the vowels (ㅞ is not a cell: ㅜ then ㅔ makes it), rows 4-6 the
                     27 finals, drawn small at the bottom of the cell (U+11A8..11C2: tools/font_jamo.ps1 draws them)
  page 2 (tab 가～하)  COMMON, ready syllables for names
  rows 7-8 on the right stay the game's punctuation (codes C6..CF, both pages)

Picking a letter:
  a vowel right after an initial          -> the syllable; right after a syllable without a final -> the compound
                                             vowel when there is one (ㅗ+ㅏ=ㅘ, ㅜ+ㅔ=ㅞ, ㅡ+ㅣ=ㅢ, ㅑ+ㅣ=ㅒ ...)
  a final right after a syllable          -> adds it; after a syllable with a final: the compound final (ㄹ+ㄱ=ㄺ ...)
  anything else                           -> written as it is, as before (an initial starts the next syllable)
"right after" = the letter written last, with the cursor on it (the name full, or moved back onto it) or right after it:
the code keeps that index in a padding byte of the NameEntry object (+0xCC, after page_).

The edits of one original (all checked against its bytes):
  .text  the insert in NameEntry::press: `mov [rdx+rax*4],ecx / mov ecx,[rbx+0B4h]` -> jmp CAVE; CAVE writes the
         character (joined or not) and goes back to the code that moves pos_ on
  .text  CAVE in the section's file slack (zeros after its last function); .rdata: its tables in the slack there
  headers: the two sections' VirtualSize now covers that slack
  .text  ps1_page: the first codes of the pages' left and right halves (four immediates) and the 35th right cell of page 2
plus, by code in kJpGlyphChars, the cells' characters (`glyphs`), and the two tabs' labels.
"""
import glob
import hashlib
import json
import os
import struct
import sys

sys.stdout.reconfigure(encoding='utf-8')
sys.dont_write_bytecode = True
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import oc_exe_patch                                                  # noqa: E402  glyph_table(), grid_cells()
from oc_new_strings import PE, find_all                             # noqa: E402

OUT = os.path.join(ROOT, 'build', 'opencross', 'oc_name_kr.json')
REPORT = os.path.join(ROOT, 'build', 'report', 'oc_name_jamo.txt')

# ---------------------------------------------------------------- the letters
CHO = 'ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ'
JUNG = 'ㅏㅐㅑㅒㅓㅔㅕㅖㅗㅘㅙㅚㅛㅜㅝㅞㅟㅠㅡㅢㅣ'
JONG = 'ㄱㄲㄳㄴㄵㄶㄷㄹㄺㄻㄼㄽㄾㄿㅀㅁㅂㅄㅅㅆㅇㅈㅊㅋㅌㅍㅎ'
HIDDEN_VOWEL = 'ㅞ'                                                   # not a cell: composed ㅜ + ㅔ
# ready syllables of page 2 (names; tools/oc_exe_patch.py's GRID_EXTRA and the defaults' syllables have most of them)
COMMON = ('가강경고구기김나남노니다대도동드라레로루르리린마명모무문미민바박배보빈서선성세소송수시신'
          '아안연영예오용우원유윤은의이인재정제주준지진채초카키태하한해현형혜호홍화희')
VOWEL_PAIRS = {'ㅗㅏ': 'ㅘ', 'ㅗㅐ': 'ㅙ', 'ㅗㅣ': 'ㅚ', 'ㅜㅓ': 'ㅝ', 'ㅜㅔ': 'ㅞ', 'ㅜㅣ': 'ㅟ', 'ㅡㅣ': 'ㅢ',
               'ㅏㅣ': 'ㅐ', 'ㅑㅣ': 'ㅒ', 'ㅓㅣ': 'ㅔ', 'ㅕㅣ': 'ㅖ'}
FINAL_PAIRS = {'ㄱㄱ': 'ㄲ', 'ㄱㅅ': 'ㄳ', 'ㄴㅈ': 'ㄵ', 'ㄴㅎ': 'ㄶ', 'ㄹㄱ': 'ㄺ', 'ㄹㅁ': 'ㄻ', 'ㄹㅂ': 'ㄼ', 'ㄹㅅ': 'ㄽ',
               'ㄹㅌ': 'ㄾ', 'ㄹㅍ': 'ㄿ', 'ㄹㅎ': 'ㅀ', 'ㅂㅅ': 'ㅄ', 'ㅅㅅ': 'ㅆ'}
FINAL_CP = 0x11A7                                                     # + final index 1..27 (U+11A8..11C2)

# ---------------------------------------------------------------- the pages' codes: kanji codes, consecutive in the table
LEFT1, RIGHT1, LEFT2, RIGHT2 = 0xF9CC, 0xFC94, 0xFC5D, 0xFB1B
LABELS = [['カタカナ', 'ㄱ～ㅎ'], ['ひらがな', '가～하'], ['カタカナひらがな', 'ㄱ～ㅎ가～하']]


def page_cells(left, right, right_count):
    """{(row, col): code} of a kana page whose halves start at these codes (ps1_page: fill_kana_left, the right loop)"""
    cells = oc_exe_patch.grid_cells(right_count)
    codes = [left + k for k in range(46)] + [right + k for k in range(right_count)]
    return dict(zip(cells, codes))


def pages():
    """[(name, {(row, col): character}, {(row, col): code})] of the two pages"""
    jamo = {}
    cho_cells = [(r, c) for r in (0, 1) for c in range(10)]
    vow_cells = [(r, c) for r in (2, 3) for c in range(10)]
    fin_cells = [(r, c) for r in (4, 5, 6) for c in range(10)]
    vowels = [v for v in JUNG if v != HIDDEN_VOWEL]
    assert len(CHO) <= len(cho_cells) and len(vowels) == len(vow_cells) and len(JONG) <= len(fin_cells)
    jamo.update(zip(cho_cells, CHO))
    jamo.update(zip(vow_cells, vowels))
    jamo.update(zip(fin_cells, (chr(FINAL_CP + k) for k in range(1, len(JONG) + 1))))
    codes1 = page_cells(LEFT1, RIGHT1, 35)
    codes2 = page_cells(LEFT2, RIGHT2, 35)                            # the 35th right cell is the immediate 0F5h
    order2 = sorted(codes2)
    common = sorted(set(COMMON))
    if len(common) != len(order2):
        raise SystemExit('COMMON has %d different syllables for %d cells' % (len(common), len(order2)))
    syl = dict(zip(order2, common))
    return [('ㄱ～ㅎ', {rc: jamo.get(rc, '\0') for rc in codes1}, codes1), ('가～하', syl, codes2)]


def glyphs():
    out = {}
    for name, chars, codes in pages():
        for rc, code in codes.items():
            if code in out:
                raise SystemExit('code %X is on two cells' % code)
            out[code] = ord(chars[rc])
    return [[c, out[c]] for c in sorted(out)]


# ---------------------------------------------------------------- the tables of CAVE
def tables():
    """30 words: the syllable (initial + ㅏ) of U+3131+k, 0 when it is no initial; then 3-byte entries {u16 key, u8 delta}:
    key = (vowel index * 28) | (second vowel << 10) for compound vowels (delta = 28 * the step to the compound), or
    final index | (final << 2 | 80h) << 8 (final index 0: the syllable has none; delta = the new final's index step)"""
    words = [0xAC00 + 588 * CHO.index(chr(0x3131 + k)) if chr(0x3131 + k) in CHO else 0 for k in range(30)]
    entries = []
    v = JUNG.index
    for pair, r in VOWEL_PAIRS.items():
        entries.append((v(pair[0]) * 28 | v(pair[1]) << 10, (v(r) - v(pair[0])) * 28))
    t = lambda ch: JONG.index(ch) + 1                                 # noqa: E731
    for k in range(1, len(JONG) + 1):
        entries.append((0 | (k << 2 | 0x80) << 8, k))
    for pair, r in FINAL_PAIRS.items():
        entries.append((t(pair[0]) | (t(pair[1]) << 2 | 0x80) << 8, t(r) - t(pair[0])))
    if len({k for k, _ in entries}) != len(entries) or any(not 0 < d < 256 for _, d in entries):
        raise SystemExit('compound table: a key twice or a step out of range')
    return struct.pack('<30H', *words) + b''.join(struct.pack('<HB', k, d) for k, d in entries), len(entries)


# ---------------------------------------------------------------- CAVE
class Asm:
    """bytes with labels: rel8 and rel32 operands to labels or absolute addresses"""

    def __init__(self, org):
        self.org, self.b, self.labels, self.fix = org, bytearray(), {}, []

    def put(self, h):
        self.b += bytes.fromhex(h)

    def label(self, name):
        self.labels[name] = len(self.b)

    def rel8(self, op, name):
        self.put(op)
        self.fix.append((len(self.b), 1, name))
        self.b.append(0)

    def rel32(self, op, target):
        """target: an address, or (address, bytes after the rel32 field: rip-relative operand)"""
        self.put(op)
        self.fix.append((len(self.b), 4, target))
        self.b += b'\0\0\0\0'

    def done(self):
        for at, size, target in self.fix:
            to = self.labels[target] + self.org if isinstance(target, str) else target
            rel = to - (self.org + at + size)
            if size == 1 and not -128 <= rel <= 127:
                raise SystemExit('%s: rel8 out of range (%d)' % (target, rel))
            self.b[at:at + size] = struct.pack('<b' if size == 1 else '<i', rel)
        return bytes(self.b)


def cave(org, table_va, back_va, count):
    """in: rbx = NameEntry, rdx = buf_'s characters, rax = pos_, ecx = the character (or the blank)"""
    a = Asm(org)
    a.put('51 52 50')                        # push rcx / push rdx / push rax: ch, buf, pos for the plain insert
    a.put('44 0FB6 8B CC000000')             # movzx r9d, byte [rbx+0CCh]     the index written last
    a.put('44 29 C8')                        # sub eax, r9d                   the cursor on it or right after it?
    a.put('83 F8 01')                        # cmp eax, 1
    a.rel8('77', 'plain')                    # ja plain
    a.put('46 8B 14 8A')                     # mov r10d, [rdx+r9*4]           c = that character
    a.rel32('4C 8D 1D', table_va)            # lea r11, [TAB]
    a.put('8D 81 59EEFFFF')                  # lea eax, [rcx-11A7h]           T of a final's cell
    a.put('6A 1C 41 58')                     # push 28 / pop r8
    a.put('83 F8 1B')                        # cmp eax, 27
    a.put('8D 0C 85 80000000')               # lea ecx, [rax*4+80h]           x = T << 2 | 80h
    a.rel8('76', 'syl')                      # jbe syl
    a.put('2D A81F0000')                     # sub eax, 1FA8h                 V = ch - 314Fh
    a.put('83 F8 14')                        # cmp eax, 20
    a.rel8('77', 'plain')                    # ja plain                       neither a vowel nor a final
    a.put('41 8D 92 CFCEFFFF')               # lea edx, [r10-3131h]           c a lone consonant?
    a.put('83 FA 1D')                        # cmp edx, 29
    a.rel8('77', 'compound')                 # ja compound
    a.put('41 0FB7 14 53')                   # movzx edx, word [r11+rdx*2]    its syllable with ㅏ
    a.put('85 D2')                           # test edx, edx
    a.rel8('74', 'plain')                    # jz plain                       (a final only)
    a.put('6B C0 1C')                        # imul eax, eax, 28
    a.put('44 8D 14 02')                     # lea r10d, [rdx+rax]
    a.rel8('EB', 'store')                    # jmp store
    a.label('compound')
    a.put('C1 E0 02 91')                     # shl eax, 2 / xchg eax, ecx     x = V << 2
    a.put('45 6B C0 15')                     # imul r8d, r8d, 21              588: vowel index * 28 + final
    a.label('syl')
    a.put('41 8D 82 0054FFFF')               # lea eax, [r10-0AC00h]
    a.put('80 FC 2C')                        # cmp ah, 2Ch                    c a syllable (AC00..D7FF)?
    a.rel8('73', 'plain')                    # jae plain
    a.put('99')                              # cdq
    a.put('41 F7 F0')                        # div r8d
    a.put('08 CE')                           # or dh, cl                      key = remainder | x << 8
    a.put('6A %02X 59' % count)              # push count / pop rcx
    a.put('49 8D 43 3C')                     # lea rax, [r11+3Ch]
    a.label('scan')
    a.put('66 39 10')                        # cmp [rax], dx
    a.rel8('74', 'hit')                      # je hit
    a.put('48 83 C0 03')                     # add rax, 3
    a.rel8('E2', 'scan')                     # loop scan
    a.label('plain')                         #                                write ch at pos_ (as the game does)
    a.put('41 59 5A 41 5A')                  # pop r9 / pop rdx / pop r10
    a.rel8('EB', 'write')                    # jmp write
    a.label('hit')
    a.put('0FB6 48 02')                      # movzx ecx, byte [rax+2]
    a.put('41 01 CA')                        # add r10d, ecx
    a.label('store')
    a.put('58 5A 59')                        # pop rax / pop rdx / pop rcx
    a.label('write')
    a.put('44 88 8B CC000000')               # mov [rbx+0CCh], r9b            the index written last
    a.put('46 89 14 8A')                     # mov [rdx+r9*4], r10d
    a.put('44 89 C9')                        # mov ecx, r9d
    a.rel32('E9', back_va)                   # jmp back: pos_ = min(ecx + 1, max_ - 1)
    return a.done()


# ---------------------------------------------------------------- the places in one opencross.exe
H = lambda s: bytes.fromhex(s.replace(' ', ''))                       # noqa: E731
INSERT = H('B920000000 BA00300000 837B3405 0F44CA 488D5370 4883BB8800000003 7603 488B12 85C0 0F45C8 486383B4000000'
           '890C82 8B8BB4000000 8B83B0000000 FFC8 3BC8 7D09 8D4101 8983B4000000 488B8BF8050000')
HOOK, HOOK_LEN = 46, 9                                                # mov [rdx+rax*4],ecx / mov ecx,[rbx+0B4h]
LEFT_IMM = H('41B8 1AF80000 488BD5 488BCB E8')                        # mov r8d, 0F81Ah (page 1, fill_kana_left)
RIGHT_IMM = H('BF 48F80000 418BF3 41BE07000000 83FF75')               # mov edi, 0F848h
LEFT2_IMM = H('41B8 76000000 488BD5 488BCB E8')                       # mov r8d, 76h (page 2)
RIGHT2_IMM = H('BE A4000000 418BFB 49BECDCCCCCCCCCCCCCC 41BF F5000000')   # mov esi, 0A4h; mov r15d, 0F5h (35th cell)


def one(pe, pat, what):
    lo, hi = pe.section('.text')
    hits = [i for i in find_all(pe.b, pat) if lo <= i < hi]
    if len(hits) != 1:
        raise SystemExit('%s: %s occurs %d times' % (pe.version, what, len(hits)))
    return hits[0]


def section_header(pe, want):
    """file offset of the section header"""
    b = pe.b
    p = struct.unpack_from('<I', b, 0x3C)[0]
    n, opt = struct.unpack_from('<H', b, p + 6)[0], struct.unpack_from('<H', b, p + 20)[0]
    for i in range(n):
        s = p + 24 + opt + 40 * i
        if b[s:s + 8].rstrip(b'\0') == want.encode():
            return s
    raise SystemExit('%s: no %s' % (pe.version, want))


def slack(pe, name, need):
    """(file offset, address) of `need` bytes in the section's file slack, after its last byte; it must be zeros"""
    name_, va, vsize, rptr, rsize = next(s for s in pe.sections if s[0] == name)
    at = (vsize + 3) // 4 * 4
    if at + need > rsize:
        raise SystemExit('%s: %s has %d bytes of slack for %d' % (pe.version, name, rsize - at, need))
    if any(pe.b[rptr + vsize:rptr + rsize]):
        raise SystemExit('%s: the slack of %s is not empty' % (pe.version, name))
    if at + need > (vsize + 0xFFF) // 0x1000 * 0x1000:
        raise SystemExit('%s: the slack of %s runs past its last page' % (pe.version, name))
    return rptr + at, va + at, at + need


def edits_of(pe):
    """[[file offset (hex), old bytes, new bytes]]"""
    b, out = pe.b, []

    def edit(at, new, old=None):
        o = b[at:at + len(new)] if old is None else old
        assert b[at:at + len(o)] == o and len(o) == len(new)
        out.append(['%X' % at, o.hex().upper(), new.hex().upper()])

    tab, count = tables()
    i = one(pe, INSERT, 'NameEntry::press: insert')
    hook = i + HOOK
    back, _ = pe.off2rva(hook + HOOK_LEN)
    hook_va, _ = pe.off2rva(hook)
    # the code's size does not depend on its address
    size = len(cave(0, 0, 0, count))
    code_at, code_va, text_size = slack(pe, '.text', size)
    tab_at, tab_va, rdata_size = slack(pe, '.rdata', len(tab))
    code = cave(code_va, tab_va, back, count)
    edit(hook, b'\xE9' + struct.pack('<i', code_va - (hook_va + 5)) + b'\x90' * 4)
    edit(code_at, code)
    edit(tab_at, tab)
    for name, used in (('.text', text_size), ('.rdata', rdata_size)):
        edit(section_header(pe, name) + 8, struct.pack('<I', used))
    edit(one(pe, LEFT_IMM, 'ps1_page: the left codes of page 1') + 2, struct.pack('<I', LEFT1))
    edit(one(pe, RIGHT_IMM, 'ps1_page: the right codes of page 1') + 1, struct.pack('<I', RIGHT1))
    edit(one(pe, LEFT2_IMM, 'ps1_page: the left codes of page 2') + 2, struct.pack('<I', LEFT2))
    r2 = one(pe, RIGHT2_IMM, 'ps1_page: the right codes of page 2')
    edit(r2 + 1, struct.pack('<I', RIGHT2))
    edit(r2 + len(RIGHT2_IMM) - 4, struct.pack('<I', RIGHT2 + 34))
    return out, size, len(tab)


def main():
    originals = sorted(glob.glob(os.path.join(ROOT, 'backup', 'opencross_*.exe')))
    if not originals:
        raise SystemExit('no backup\\opencross_<version>.exe (the originals)')
    out = {'glyphs': glyphs(), 'labels': LABELS, 'versions': {}}
    for p in originals:
        pe = PE(p)
        lo, hi = pe.section('.rdata')
        _, entries = oc_exe_patch.glyph_table(pe.b, lo, hi)
        for code, cp in out['glyphs']:
            was = struct.unpack_from('<I', pe.b, entries[code] + 4)[0] if code in entries else 0
            if not 0x4E00 <= was <= 0x9FFF:
                raise SystemExit('%s: code %X is no kanji in kJpGlyphChars' % (pe.version, code))
        try:
            edits, size, tab = edits_of(pe)
        except SystemExit as e:
            print('!! %s: %s -> no jamo name entry for this version (the syllable pages stay)' % (pe.version, e))
            continue
        sha = hashlib.sha256(pe.b).hexdigest().upper()
        out['versions'][sha] = edits
        print('%s (%s...): %d edits, code %d bytes at .text+%s, tables %d bytes' % (pe.version, sha[:8], len(edits), size,
                                                                                edits[1][0], tab))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
        f.write('\n')
    os.makedirs(os.path.dirname(REPORT), exist_ok=True)
    text = []
    for name, chars, codes in pages():
        text.append('%s' % name)
        for r in range(10):
            text.append(' '.join((chars.get((r, c)) or '').replace('\0', '') or '·' for c in range(10)))
    with open(REPORT, 'w', encoding='utf-8') as f:
        f.write('\n'.join(text) + '\n')
    print('-> %s (%d versions, %d cells)' % (os.path.relpath(OUT, ROOT), len(out['versions']), len(out['glyphs'])))
    if '--dump' in sys.argv:
        print('\n'.join(text))


if __name__ == '__main__':
    main()
