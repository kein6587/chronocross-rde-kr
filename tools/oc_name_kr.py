# -*- coding: utf-8 -*-
"""Jamo name entry for OpenCross: pick a consonant, a vowel and a final, and they join into a syllable (as in RADICAL
DREAMERS, tools/rd_name_kr.py) -> build/opencross/oc_name_kr.json, which tools/oc_exe_patch.ps1 puts into the spec.

  python -I tools/oc_name_kr.py          for every backup/opencross_*.exe (the originals) -> build/opencross/oc_name_kr.json
  python -I tools/oc_name_kr.py --dump   also prints the pages (build/report/oc_name_jamo.txt has them too)

OpenCross's name entry (src/ui/title/name_entry.cpp) shows two kana pages of 10 x 10 cells and an alphanumeric one, and
writes the picked character into the name: buf_[pos_] = ch, then pos_ moves on (NameEntry::press, inlined insert). The
kana pages come from ps1_page (name_codec.cpp); here they become

  page 1 (tab ㄱ～ㅎ)      rows 0-1 the 19 initials, rows 2-3 the vowels (ㅞ is not a cell: ㅜ then ㅔ makes it), rows 4-6
                         the 27 finals, drawn small at the bottom of the cell (U+11A8..11C2: tools/font_jamo.ps1); left of
                         the panel 자음, 모음, 받침 name the three groups, each group in a colour of its own; the label
                         of the group the cursor is in lights up. The cursor stops at row 6
  page 2 (tab 특수문자)   SYMBOLS, 100 special characters (full width; every one in the six Japanese-slot fonts)

Picking a letter:
  a vowel right after an initial          -> the syllable; right after a syllable without a final -> the compound
                                             vowel when there is one (ㅗ+ㅏ=ㅘ, ㅜ+ㅔ=ㅞ, ㅡ+ㅣ=ㅢ, ㅑ+ㅣ=ㅒ ...)
  a final right after a syllable          -> adds it; after a syllable with a final: the compound final (ㄹ+ㄱ=ㄺ ...)
  anything else                           -> written as it is, as before (an initial starts the next syllable)
"right after" = the letter written last, with the cursor on it (the name full, or moved back onto it) or right after it:
the code keeps that index in a padding byte of the NameEntry object (+0xCC, after page_).

The table the save's 16-byte name record is coded with (kJpGlyphChars) is not touched here: the 161 syllables that
oc_exe_patch.py put on the kana codes keep them, so names in saves stay as they are.

The edits of one original (all checked against its bytes):
  .text  the insert in NameEntry::press: `mov [rdx+rax*4],ecx / mov ecx,[rbx+0B4h]` -> jmp CAVE; CAVE writes the
         character (joined or not) and goes back to the code that moves pos_ on
  .text  CAVE in the section's file slack (zeros after its last function); .rdata: its tables in the slack there
  .text  ps1_page's two kana cases (348 and 516 bytes): each now copies its page from a table (PAGES); the room left
         holds the two tables, LABELS (draws the group labels and colours the cells) and its data
  .text  the call that draws a cell in NameEntry::draw -> call LABELS (which goes on to that same function)
  .text  fill_kana_left, which only those two cases called: MOVES (DOWN twice, ENTER)
  .text  the last row in Down: `cmp eax, 9 / jge` -> jmp DOWN (row 6 on page 1), in NameEntry::press and in the copy of it
         that the compiler put into NameEntry::update (the one the game's keys go through)
  .text  the page's button in press (Confirm): `mov byte [rbx+0B9h], 0` -> jmp ENTER (from a lower row of another page the
         cursor comes in on page 1's last row)
  .pdata the second case's entry: unwind data for LABELS' stack frame (in the .rdata slack)
  headers: .text's and .rdata's VirtualSize now cover the slack in use
and the two tabs' labels (`labels`).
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
from oc_new_strings import PE, find_all                             # noqa: E402

OUT = os.path.join(ROOT, 'build', 'opencross', 'oc_name_kr.json')
CHARS = os.path.join(ROOT, 'build', 'opencross', 'oc_name_chars.txt')
REPORT = os.path.join(ROOT, 'build', 'report', 'oc_name_jamo.txt')

# ---------------------------------------------------------------- the letters
CHO = 'ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ'
JUNG = 'ㅏㅐㅑㅒㅓㅔㅕㅖㅗㅘㅙㅚㅛㅜㅝㅞㅟㅠㅡㅢㅣ'
JONG = 'ㄱㄲㄳㄴㄵㄶㄷㄹㄺㄻㄼㄽㄾㄿㅀㅁㅂㅄㅅㅆㅇㅈㅊㅋㅌㅍㅎ'
HIDDEN_VOWEL = 'ㅞ'                                                   # not a cell: composed ㅜ + ㅔ
VOWEL_PAIRS = {'ㅗㅏ': 'ㅘ', 'ㅗㅐ': 'ㅙ', 'ㅗㅣ': 'ㅚ', 'ㅜㅓ': 'ㅝ', 'ㅜㅔ': 'ㅞ', 'ㅜㅣ': 'ㅟ', 'ㅡㅣ': 'ㅢ',
               'ㅏㅣ': 'ㅐ', 'ㅑㅣ': 'ㅒ', 'ㅓㅣ': 'ㅔ', 'ㅕㅣ': 'ㅖ'}
FINAL_PAIRS = {'ㄱㄱ': 'ㄲ', 'ㄱㅅ': 'ㄳ', 'ㄴㅈ': 'ㄵ', 'ㄴㅎ': 'ㄶ', 'ㄹㄱ': 'ㄺ', 'ㄹㅁ': 'ㄻ', 'ㄹㅂ': 'ㄼ', 'ㄹㅅ': 'ㄽ',
               'ㄹㅌ': 'ㄾ', 'ㄹㅍ': 'ㄿ', 'ㄹㅎ': 'ㅀ', 'ㅂㅅ': 'ㅄ', 'ㅅㅅ': 'ㅆ'}
FINAL_CP = 0x11A7                                                     # + final index 1..27 (U+11A8..11C2)
# page 2, row by row: marks, quotes and lines, brackets (2), signs, sums and units, shapes, triangles and arrows, cards, notes
SYMBOLS = ['！？．，：；…・～ー', '‘’“”＇＂＿－／＼', '（）［］｛｝＜＞〈〉', '「」『』【】〔〕《》', '＃＆＠＊※†‡∞№〒',
           '＋×＝％＄￥′″｜＾', '☆★○●◎◇◆□■◯', '△▲▽▼←→↑↓⇒⇔', '♡♥♧♣♤♠♢♦♂♀', '♪♭♯☀☁☂☃☎☞。']

# ---------------------------------------------------------------- the groups of page 1
GROUPS = [0, 0, 1, 1, 2, 2, 2, 3, 3, 3]                               # row -> initials, vowels, finals, none
GROUP_LABELS = ['자음', '모음', '받침']
LAST_ROW = 6
NORMAL, FOCUS = 0xFFA5A5A5, 0xFF0078C0                               # the game's cell colours (ABGR)


def rgb(r, g, b):
    return 0xFF000000 | b << 16 | g << 8 | r


TINTS = [rgb(204, 184, 146), rgb(142, 178, 206), rgb(154, 192, 138)]  # the cells of each group
LABEL_TINTS = [rgb(226, 204, 160), rgb(156, 198, 230), rgb(172, 214, 154)]
ROW = 24 * 2.2222                                                    # a row on the 1280 x 960 canvas
LABEL_DX = -133.0                                                    # from the first cell's centre to the labels' centre
LABEL_DY = [0.5 * ROW, 2.5 * ROW, 5.0 * ROW]                         # the middle of each group's rows

LABELS = [['カタカナ', 'ㄱ～ㅎ'], ['ひらがな', '특수문자'], ['カタカナひらがな', 'ㄱ～ㅎ특수문자']]


def pages():
    """[(name, {(row, col): character})] of the two pages ('\\0' = an empty cell)"""
    vowels = [v for v in JUNG if v != HIDDEN_VOWEL]
    rows = [CHO[:10], CHO[10:], ''.join(vowels[:10]), ''.join(vowels[10:])]
    finals = ''.join(chr(FINAL_CP + k) for k in range(1, len(JONG) + 1))
    rows += [finals[:10], finals[10:20], finals[20:]]
    if [bool(r) for r in rows] != [True] * (LAST_ROW + 1) or any(len(r) != 10 for r in SYMBOLS) or len(SYMBOLS) != 10:
        raise SystemExit('a page has the wrong shape')
    if len(set(''.join(SYMBOLS))) != 100:
        raise SystemExit('SYMBOLS has a character twice')
    out = []
    for name, lines in (('ㄱ～ㅎ', rows), ('특수문자', SYMBOLS)):
        out.append((name, {(r, c): lines[r][c] if r < len(lines) and c < len(lines[r]) else '\0'
                           for r in range(10) for c in range(10)}))
    return out


def page_table(cells):
    return struct.pack('<100H', *(ord(cells[(r, c)]) for r in range(10) for c in range(10)))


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


def label_data():
    """LABELS' data: +0 the group of each row (10 bytes, 2 of padding), +0Ch the cell colour of each group (3 = none),
    +1Ch the label colours, +28h their y from the first cell, +34h their x from it, +38h their two characters each"""
    d = bytes(GROUPS) + b'\0\0' + struct.pack('<4I', *(TINTS + [NORMAL])) + struct.pack('<3I', *LABEL_TINTS)
    d += struct.pack('<3f', *LABEL_DY) + struct.pack('<f', LABEL_DX) + b''.join(s.encode('utf-32-le') for s in GROUP_LABELS)
    assert len(d) == 0x38 + 24
    return d


# ---------------------------------------------------------------- the machine code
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


def second_case(org, size, first_va, exit_va, text_va, data_va, table2):
    """ps1_page's page 1 case, rbx = the grid: PAGES copies 100 words into it. Then LABELS, then page 2's table.
    -> (bytes, address of COPY, address of LABELS, its stack frame's end in the prologue)"""
    a = Asm(org)
    a.rel32('4C 8D 05', first_va)            # lea r8, [page 1's table]
    a.label('copy')                          #                                page 2's case comes here with its own
    a.put('B9 64000000')                     # mov ecx, 100
    a.label('next')
    a.put('41 0FB7 44 48 FE')                # movzx eax, word [r8+rcx*2-2]
    a.put('89 44 8B FC')                     # mov [rbx+rcx*4-4], eax
    a.rel8('E2', 'next')                     # loop next
    a.rel32('E9', exit_va)                   # jmp the function's end
    # LABELS, called in place of DrawList::text for every cell drawn: rcx = the list (r12), edx = the face (esi), r8 = the
    # cell's string, xmm3 = x, [rsp+28h] y, +30h colour, +38h scale (xmm6), +40h align; r13 = NameEntry, edi row, ebx column
    a.label('labels')
    a.put('41 83 BD C8000000 00')            # cmp dword [r13+0C8h], 0        page 1?
    a.rel32('0F85', text_va)                 # jne DrawList::text             no: draw the cell as it is
    a.rel32('4C 8D 15', data_va)             # lea r10, [data]
    a.put('41 0FB6 04 3A')                   # movzx eax, byte [r10+rdi]      the row's group
    a.put('81 7C 24 30 A5A5A5FF')            # cmp dword [rsp+30h], 0FFA5A5A5h
    a.put('75 09')                           # jne +9                         the cell under the cursor stays orange
    a.put('41 8B 44 82 0C')                  # mov eax, [r10+rax*4+0Ch]
    a.put('89 44 24 30')                     # mov [rsp+30h], eax             the group's colour
    a.put('89 F8 09 D8')                     # mov eax, edi / or eax, ebx
    a.rel32('0F85', text_va)                 # jnz DrawList::text             the labels go with the first cell
    a.put('48 83 EC 78')                     # sub rsp, 78h
    a.label('frame')
    a.put('4C 89 44 24 60')                  # mov [rsp+60h], r8              the cell's own string and x, for later
    a.put('F3 0F11 5C 24 68')                # movss [rsp+68h], xmm3
    a.put('C7 44 24 6C 02000000')            # mov dword [rsp+6Ch], 2         i
    a.label('one')
    a.put('8B 44 24 6C')                     # mov eax, [rsp+6Ch]
    a.rel32('4C 8D 15', data_va)             # lea r10, [data]
    a.put('45 8B 4C 82 1C')                  # mov r9d, [r10+rax*4+1Ch]       the label's colour
    a.put('41 80 BD B9000000 00')            # cmp byte [r13+0B9h], 0         the cursor among the buttons?
    a.rel8('75', 'colour')                   # jne colour
    a.put('41 8B 8D BC000000')               # mov ecx, [r13+0BCh]            its row
    a.put('41 3A 04 0A')                     # cmp al, [r10+rcx]
    a.rel8('75', 'colour')                   # jne colour
    a.put('41 B9 C07800FF')                  # mov r9d, 0FF0078C0h            in this group: orange
    a.label('colour')
    a.put('44 89 4C 24 28')                  # mov [rsp+28h], r9d
    a.put('F3 41 0F10 44 82 28')             # movss xmm0, [r10+rax*4+28h]
    a.put('F3 0F58 84 24 A0000000')          # addss xmm0, [rsp+0A0h]         y of the first cell + the group's
    a.put('F3 0F11 44 24 20')                # movss [rsp+20h], xmm0
    a.put('F3 0F11 74 24 30')                # movss [rsp+30h], xmm6
    a.put('C7 44 24 38 01000000')            # mov dword [rsp+38h], 1         centred
    a.put('49 8B 4C C2 38')                  # mov rcx, [r10+rax*8+38h]       a std::u32string of the two characters:
    a.put('48 89 4C 24 40')                  # mov [rsp+40h], rcx             DrawList::text takes it by value, moves
    a.put('48 83 64 24 48 00')               # and qword [rsp+48h], 0         from it and destroys it
    a.put('48 C7 44 24 50 02000000')         # mov qword [rsp+50h], 2         size
    a.put('48 C7 44 24 58 03000000')         # mov qword [rsp+58h], 3         capacity: in place
    a.put('4C 8D 44 24 40')                  # lea r8, [rsp+40h]
    a.put('F3 0F10 5C 24 68')                # movss xmm3, [rsp+68h]
    a.put('F3 41 0F58 5A 34')                # addss xmm3, [r10+34h]          left of the panel
    a.put('89 F2 4C 89 E1')                  # mov edx, esi / mov rcx, r12
    a.rel32('E8', text_va)                   # call DrawList::text
    a.put('FF 4C 24 6C')                     # dec dword [rsp+6Ch]
    a.rel32('0F89', 'one')                   # jns one
    a.put('4C 8B 44 24 60')                  # mov r8, [rsp+60h]
    a.put('F3 0F10 5C 24 68')                # movss xmm3, [rsp+68h]
    a.put('89 F2 4C 89 E1')                  # mov edx, esi / mov rcx, r12
    a.put('48 83 C4 78')                     # add rsp, 78h
    a.rel32('E9', text_va)                   # jmp DrawList::text             the first cell
    if len(a.b) % 2:
        a.put('CC')
    a.label('table2')
    a.b += table2
    if len(a.b) > size:
        raise SystemExit('ps1_page, page 1: %d bytes for %d' % (len(a.b), size))
    a.b += b'\xCC' * (size - len(a.b))
    return a.done(), {k: a.org + v for k, v in a.labels.items()}


def moves(org, size, downs, enter_back):
    """in fill_kana_left's place, rbx = NameEntry: DOWN for each of `downs` [(to the buttons, the next row)] (in: eax =
    row_): row 6 is page 1's last, 9 the others'; ENTER: into the grid, on page 1 no lower than row 6"""
    a = Asm(org)
    for k, (buttons, on) in enumerate(downs):
        a.label('down%d' % k)
        a.put('83 BB C8000000 01')           # cmp dword [rbx+0C8h], 1        carry: page 1
        a.put('19 D2')                       # sbb edx, edx                   -1 or 0
        a.put('8D 54 52 09')                 # lea edx, [rdx+rdx*2+9]         6 or 9
        a.put('39 D0')                       # cmp eax, edx
        a.rel32('0F8D', buttons)             # jge: to the buttons
        a.rel32('E9', on)                    # jmp: the next row
    a.label('enter')
    a.put('C6 83 B9000000 00')               # mov byte [rbx+0B9h], 0         in_buttons_ = false
    a.put('83 BB C8000000 00')               # cmp dword [rbx+0C8h], 0
    a.rel8('75', 'in')                       # jne in                         not page 1
    a.put('6A %02X 58' % LAST_ROW)           # push 6 / pop rax
    a.put('39 83 BC000000')                  # cmp [rbx+0BCh], eax
    a.rel8('7E', 'in')                       # jle in
    a.put('89 83 BC000000')                  # mov [rbx+0BCh], eax
    a.label('in')
    a.rel32('E9', enter_back)                # jmp back
    if len(a.b) > size:
        raise SystemExit('fill_kana_left: %d bytes for %d' % (len(a.b), size))
    return a.done(), {k: a.org + v for k, v in a.labels.items()}


def first_case(org, size, copy_va, table2_va, table1, data):
    """ps1_page's page 2 case (it comes first in the code): on to PAGES with page 2's table. Then page 1's table and
    LABELS' data"""
    a = Asm(org)
    a.rel32('4C 8D 05', table2_va)           # lea r8, [page 2's table]
    a.rel32('E9', copy_va)                   # jmp copy
    while len(a.b) % 4:
        a.put('CC')
    a.label('table1')
    a.b += table1
    a.label('data')
    a.b += data
    if len(a.b) > size:
        raise SystemExit('ps1_page, page 2: %d bytes for %d' % (len(a.b), size))
    a.b += b'\xCC' * (size - len(a.b))
    return a.done(), {k: a.org + v for k, v in a.labels.items()}


# ---------------------------------------------------------------- the places in one opencross.exe
H = lambda s: bytes.fromhex(s.replace(' ', ''))                       # noqa: E731
INSERT = H('B920000000 BA00300000 837B3405 0F44CA 488D5370 4883BB8800000003 7603 488B12 85C0 0F45C8 486383B4000000'
           '890C82 8B8BB4000000 8B83B0000000 FFC8 3BC8 7D09 8D4101 8983B4000000 488B8BF8050000')
HOOK, HOOK_LEN = 46, 9                                                # mov [rdx+rax*4],ecx / mov ecx,[rbx+0B4h]
CASE1 = H('41B8 1AF80000 488BD5 488BCB E8')                           # mov r8d, 0F81Ah ... (page 1: the second case)
CASE2 = H('41B8 76000000 488BD5 488BCB E8')                           # mov r8d, 76h ...    (page 2: the first)
# the cell loop of draw: cell(row edi, column ebx) of r13, its colour, ... (the operands between are addresses)
CELL_LOOP = H('4180BDB900000000 7518 413BBDBC000000 750F 413B9DC0000000 41B9C07800FF 7406 41B9A5A5A5FF')
CELL_CALL = H('4489542438 F30F11742430 44894C2428 F30F11442420 899594000000 4C8D8590000000 8BD6 498BCC E8')
# Down: eax = row_, rcx = the sound; at the last row to the buttons, else on. In press and, inlined, in update
DOWNS = [('press', H('8B83BC000000 488B8BF8050000 83F809 7D8F FFC0 8983BC000000')),
         ('update', H('8B83BC000000 488B8BF8050000 83F809 7D0A FFC0 8983BC000000'))]
DOWN_AT, DOWN_LEN = 13, 5                                             # cmp eax, 9 / jge
# Confirm on a page's button in press: buttons_[button_] - 3, Confirm or Default, else mov byte [rbx+0B9h], 0 (in_buttons_)
ENTER = H('83EA03 7440 83FA01 7409 C683B900000000 EB0C 488D5350 488BCB E8')
ENTER_AT, ENTER_LEN = 10, 7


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
    """(file offset, address, section size in use) of `need` bytes in the section's file slack; it must be zeros"""
    name_, va, vsize, rptr, rsize = next(s for s in pe.sections if s[0] == name)
    at = (vsize + 3) // 4 * 4
    if at + need > rsize:
        raise SystemExit('%s: %s has %d bytes of slack for %d' % (pe.version, name, rsize - at, need))
    if any(pe.b[rptr + vsize:rptr + rsize]):
        raise SystemExit('%s: the slack of %s is not empty' % (pe.version, name))
    if at + need > (vsize + 0xFFF) // 0x1000 * 0x1000:
        raise SystemExit('%s: the slack of %s runs past its last page' % (pe.version, name))
    return rptr + at, va + at, at + need


def runtime_function(pe, begin):
    """file offset of the .pdata entry of the function (part) that starts at this address"""
    b = pe.b
    p = struct.unpack_from('<I', b, 0x3C)[0]
    rva, size = struct.unpack_from('<II', b, p + 24 + 112 + 3 * 8)
    at = pe.rva2off(rva)
    hits = [at + 12 * k for k in range(size // 12) if struct.unpack_from('<I', b, at + 12 * k)[0] == begin]
    if len(hits) != 1:
        raise SystemExit('%s: %d .pdata entries for %X' % (pe.version, len(hits), begin))
    return hits[0]


def relocations(pe):
    """the addresses Windows adjusts when it maps the exe somewhere else (.reloc)"""
    b = pe.b
    p = struct.unpack_from('<I', b, 0x3C)[0]
    rva, size = struct.unpack_from('<II', b, p + 24 + 112 + 5 * 8)
    at, end, out = pe.rva2off(rva), pe.rva2off(rva) + size, []
    while at < end:
        page, block = struct.unpack_from('<II', b, at)
        out += [page + (e & 0xFFF) for e in struct.unpack_from('<%dH' % ((block - 8) // 2), b, at + 8) if e >> 12]
        at += block
    return out

def places(pe):
    """the addresses the edits need, from the original's code"""
    rel = lambda at: struct.unpack_from('<i', pe.b, at)[0]            # noqa: E731
    va = lambda at: pe.off2rva(at)[0]                                 # noqa: E731
    out = {'insert': one(pe, INSERT, 'NameEntry::press: insert')}
    c1, c2 = va(one(pe, CASE1, 'ps1_page: page 1')), va(one(pe, CASE2, 'ps1_page: page 2'))
    f1, f2 = pe.func_at(c1), pe.func_at(c2)
    # each case is a part of the function of its own in .pdata, page 2's right before page 1's; page 1's ends in a jump
    # to the function's end
    if f1[0] != c1 or f2 != (c2, c1) or pe.b[pe.rva2off(f1[1]) - 5] != 0xE9:
        raise SystemExit('%s: ps1_page is laid out in another way' % pe.version)
    out['case1'], out['case2'] = (c1, f1[1] - f1[0]), (c2, f2[1] - f2[0])
    out['exit'] = f1[1] + rel(pe.rva2off(f1[1]) - 4)
    loop, call = one(pe, CELL_LOOP, 'draw: the cell loop'), one(pe, CELL_CALL, 'draw: the cell call') + len(CELL_CALL) - 1
    f = pe.func_at(va(loop))
    if not 0 < call - loop < 0x200 or pe.func_at(va(call)) != f:
        raise SystemExit('%s: the cell loop and its call are apart' % pe.version)
    out['call'], out['text'] = call, va(call) + 5 + rel(call + 1)
    press = pe.func_at(va(out['insert']))
    out['press'], out['downs'] = press[0], []
    calls = lambda to: [i for i in find_all(pe.b, b'\xE8') if lo <= i < hi and va(i) + 5 + rel(i + 1) == to]   # noqa: E731
    lo, hi = pe.section('.text')
    for name, pat in DOWNS:
        d = one(pe, pat, '%s: Down' % name) + DOWN_AT
        f = pe.func_at(va(d))
        if name == 'press' and f != press:
            raise SystemExit('%s: Down is not in press' % pe.version)
        if name == 'update':
            # update is the one function that calls press
            if {pe.func_at(va(i)) for i in calls(press[0])} != {f}:
                raise SystemExit('%s: Down is not in update' % pe.version)
            out['update'] = f[0]
        out['downs'].append((d, va(d) + DOWN_LEN + struct.unpack_from('<b', pe.b, d + DOWN_LEN - 1)[0], va(d) + DOWN_LEN))
    out['enter'] = one(pe, ENTER, "press: Confirm on a page's button") + ENTER_AT
    if pe.func_at(va(out['enter'])) != press:
        raise SystemExit("%s: Confirm on a page's button is not in press" % pe.version)
    # fill_kana_left: called by the two cases and nothing else
    kana = {va(i) + 5 + rel(i + 1) for i in (one(pe, CASE1, 'page 1') + len(CASE1) - 1, one(pe, CASE2, 'page 2') + len(CASE2) - 1)}
    f = pe.func_at(min(kana))
    if len(kana) != 1 or f[0] not in kana or sorted(pe.func_at(va(i)) for i in calls(f[0])) != sorted((f1, f2)):
        raise SystemExit('%s: fill_kana_left is not where it was' % pe.version)
    out['kana'] = (f[0], f[1] - f[0])
    return out


def edits_of(pe):
    """[[file offset (hex), old bytes, new bytes]], and what went where"""
    b, out = pe.b, []

    def edit(at, new):
        out.append(['%X' % at, b[at:at + len(new)].hex().upper(), new.hex().upper()])

    va = lambda at: pe.off2rva(at)[0]                                 # noqa: E731
    p = places(pe)
    tab, count = tables()
    # CAVE and its tables
    hook = p['insert'] + HOOK
    code_at, code_va, text_size = slack(pe, '.text', len(cave(0, 0, 0, count)))
    unwind_at = (len(tab) + 3) // 4 * 4
    tab_at, tab_va, rdata_size = slack(pe, '.rdata', unwind_at + 8)
    edit(hook, b'\xE9' + struct.pack('<i', code_va - (va(hook) + 5)) + b'\x90' * 4)
    edit(code_at, cave(code_va, tab_va, va(hook) + HOOK_LEN, count))
    # the pages, LABELS and DOWN in ps1_page's cases (twice: the second time with the addresses)
    (c1, n1), (c2, n2) = p['case1'], p['case2']
    page1, page2 = (page_table(cells) for _, cells in pages())
    at1 = at2 = {'copy': c1, 'labels': c1, 'frame': c1, 'table2': c1, 'table1': c2, 'data': c2}
    for _ in range(2):
        first, at2 = first_case(c2, n2, at1['copy'], at1['table2'], page1, label_data())
        second, at1 = second_case(c1, n1, at2['table1'], p['exit'], p['text'], at2['data'], page2)
    edit(pe.rva2off(c2), first)
    edit(pe.rva2off(c1), second)
    edit(p['call'] + 1, struct.pack('<i', at1['labels'] - (va(p['call']) + 5)))
    # the moves
    code, at3 = moves(*p['kana'], [d[1:] for d in p['downs']], va(p['enter']) + ENTER_LEN)
    edit(pe.rva2off(p['kana'][0]), code)
    for k, d in enumerate(p['downs']):
        edit(d[0], b'\xE9' + struct.pack('<i', at3['down%d' % k] - (va(d[0]) + 5)))
    edit(p['enter'], b'\xE9' + struct.pack('<i', at3['enter'] - (va(p['enter']) + 5)) + b'\x90' * (ENTER_LEN - 5))
    # UNWIND_INFO: version 1, one code: 78h bytes allocated (UWOP_ALLOC_SMALL) at the end of `sub rsp, 78h`
    prolog = at1['frame'] - c1
    unwind = struct.pack('<8B', 1, prolog, 1, 0, prolog, (0x78 // 8 - 1) << 4 | 2, 0, 0)
    edit(tab_at, tab + b'\0' * (unwind_at - len(tab)) + unwind)
    edit(runtime_function(pe, c1) + 8, struct.pack('<I', tab_va + unwind_at))
    for name, used in (('.text', text_size), ('.rdata', rdata_size)):
        edit(section_header(pe, name) + 8, struct.pack('<I', used))
    spans = [(va(int(o, 16)), va(int(o, 16)) + len(n) // 2) for o, _, n in out if int(o, 16) > 0x400]
    if any(lo - 8 < r < hi for r in relocations(pe) for lo, hi in spans):
        raise SystemExit('%s: an edit covers an address Windows relocates' % pe.version)
    return out, dict(p, cave=code_va, labels=at1['labels'], page=pe.func_at(c1)[0], **{'free1': n1, 'free2': n2})


def main():
    originals = sorted(glob.glob(os.path.join(ROOT, 'backup', 'opencross_*.exe')))
    if not originals:
        raise SystemExit('no backup\\opencross_<version>.exe (the originals)')
    out = {'labels': LABELS, 'versions': {}}
    for path in originals:
        pe = PE(path)
        try:
            edits, at = edits_of(pe)
        except SystemExit as e:
            print('!! %s: %s -> no jamo name entry for this version (the syllable pages stay)' % (pe.version, e))
            continue
        sha = hashlib.sha256(pe.b).hexdigest().upper()
        out['versions'][sha] = edits
        print('%s (%s...): %d edits, %d bytes; CAVE %X, LABELS %X' % (pe.version, sha[:8], len(edits),
                                                                    sum(len(e[2]) // 2 for e in edits), at['cave'], at['labels']))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
        f.write('\n')
    os.makedirs(os.path.dirname(REPORT), exist_ok=True)
    text = []
    for name, cells in pages():
        text.append(name)
        text += [' '.join(cells[(r, c)].replace('\0', '·') for c in range(10)) for r in range(10)]
    with open(REPORT, 'w', encoding='utf-8') as f:
        f.write('\n'.join(text) + '\n')
    # what the fonts need (tools/font_jamo.ps1)
    need = {c for _, cells in pages() for c in cells.values() if c != '\0'} | set(''.join(GROUP_LABELS) + ''.join(k for _, k in LABELS))
    with open(CHARS, 'w', encoding='utf-8') as f:
        f.write(''.join(sorted(need)))
    print('-> %s (%d versions), %s (%d characters)' % (os.path.relpath(OUT, ROOT), len(out['versions']), os.path.relpath(CHARS, ROOT), len(need)))
    if '--dump' in sys.argv:
        print('\n'.join(text))


if __name__ == '__main__':
    main()
