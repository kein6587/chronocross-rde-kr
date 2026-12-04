# -*- coding: utf-8 -*-
"""Hangul name entry for RADICAL DREAMERS (launcher language 5): jamo composition -> tools/rd_name_kr.json

RD's name entry is the ROM's (C0BEB9): the cursor walks a grid of cells, A appends the cell's character to the name,
B deletes the last one. The Korean slot runs the English front end, whose grid is A-Z a-z. This script makes the
machine code and data that give language 5 a grid of Hangul jamo and compose syllables as they are typed, and writes
them as byte edits of RADICALDREAMERS.exe:

  tools/rd_kr.json names the file in "name_entry"; tools/rd_kr.cs adds its "exe" edits to its own and puts its
  "name_chars" into every font (the 2,350 KS X 1001 syllables, the 51 jamo, the hint's letters), so the names that can
  be typed show on the name entry and in the dialogue. "[NAME]" stays in the text: RD puts in the name typed.
  tests/rd_name_check.py runs the machine code (tests/x86emu.py) against build/rd.

  python -I tools/rd_name_kr.py            (re)write tools/rd_name_kr.json
  python -I tools/rd_name_kr.py --check    exit 1 when tools/rd_name_kr.json is not what this script makes

Needs backup/RADICALDREAMERS.exe (the original; tools/rd_kr.ps1 copies it there) and reads tools/rd_kr.json, whose own
edits this code relies on: 00423E81 and 00424071 jne -> jmp leave the bytes after them unused (LABEL, HINT go there),
and no edit at 00423F92, so that language 5 takes the hint branch of its own.

The screen (the ROM's grid has 29 columns, 0..28; columns 0-1 hold the row's label, drawn but never selectable):
  row 1  자음 + the 19 initials (cols 2..20)       row 4  A-Z (cols 2..27)
  row 2  모음 + the 21 vowels   (cols 2..22)       row 5  a-z (cols 2..27)
  row 3  받침 + the 27 finals   (cols 2..28)
  under 이름 입력: "[START]/[Space] 로 결정    [Enter] 입력    [Backspace] 지우기" (the default keys of config.ini)
A vowel typed right after a lone initial turns it into the syllable; a final typed right after a syllable without one
adds it; anything else is appended as it is (a lone jamo stays a jamo). B deletes the last character (a whole syllable).
The cursor starts on ㄱ; the default name is 세르주.

Codes in the name buffer ($7E:4000, 16-bit): a jamo = U+3131..3163 - 6000h = D131..D163 (0041E040 already decodes
lead A0..DF as (lead+60h)<<8|trail); a syllable = U+AC00..D7A3 - 6000h = 4C00..77A3 (0041E040 is taught the same for
lead 4C..77). The ROM treats both as "no glyph" (A40D ends normally); only FFFF must never be drawn. The confirmed name
is copied byte for byte to $7E:0950 (C0BF83..BFA1), which [NAME] reads (0041F8D0 -> 0041E040).

The edits (file offsets: .text = VA - 400C00h, .rdata = VA - 401200h):
  0041DD76  the end of the hook dispatcher's chain (cmp ecx,0C0A00Bh / jne 0041DDE8) -> jmp DISPATCH (in the cave):
            C0A00B as before; C0C310 (A pressed, before JSR C3E4 = the dakuten combine) -> HOOK_A:
              the cursor on row 2 (a vowel) and the previous character a lone initial  -> previous = LV syllable
              the cursor on row 3 (a final) and the previous character a syllable without a final -> previous + final
            (V = column - 2, T = column - 1: the jamo start at column 2)
            either way it does what C3E4 does after a combine (DEC $6B, $7E:4014[$6B] = FF, $54 |= 2) and goes to C333 (RTS);
            otherwise the ROM goes on (appends the cell's character)
  00424450  00424420's column check cmp bl,1Ch -> 1Dh (column 28 reaches GRID; GRID keeps it empty for other languages)
  0042446C  the character of a cell: movzx ecx,word [eax*2+5CC770h] -> call CAVE_GRID (language 5: the 29-column grid)
  0041DBBB  C0C001 (a grid cell is drawn): call 004241E0 -> call LABEL (00423E83, the Japanese title branch that
            00423E81 jmp skips): language 5, rows 1..3, columns 0..1 -> A = the label's syllable, then 004241E0 draws it
            like any cell (the cell itself is empty, so the cursor skips it); the rest of those 79 bytes: CAVE_FONTW
  00423F94, 00423F9B  the hint line, language 5: the Japanese branch (push 0Ah / push 005EAA9C) -> push 3Bh / push HINT;
            HINT sits at 00424073 (the other Japanese branch, which 00424071 jmp skips)
  0041E0C7  0041E040 (code -> Unicode): lead 4C..77 decodes like lead A0..DF, in place (27 bytes)
  0041DCE8  the intro's default name (C0BEED hook, front end 0): language 5 writes 세 르 주 853F 853F instead of "Serge"
            (5 codes, as the loop at C0BEFB draws 5; 853F = space, never FFFF) and puts the cursor on column 2
            ($59 = 2: BECD cleared it and BED8 set row 1, and the ROM never checks that the first cell is a character)
  0041F9B4, 0041FA81  [NAME] when the save has none / the ROM's "セルジュ" -> CAVE_NAME (language 5: UTF-8 "세르주")
  00423C5E, 00423C67  the grey name of an empty entry: by the launcher language, L"세르주"
  0041CD27  the grid font ENFONTN 25 x 51 -> FONTW x 51 for language 5
  005C75D0  data in the unused lead-87h row of the SJIS table (all zero in the original): the grid, the initial table,
            the divisor 28, L"세르주", UTF-8 "세르주", the labels
"""
import hashlib, json, os, struct, sys, unicodedata

sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORIG = os.path.join(ROOT, 'backup', 'RADICALDREAMERS.exe')
CONF = os.path.join(ROOT, 'tools', 'rd_kr.json')
OUT = os.path.join(ROOT, 'tools', 'rd_name_kr.json')
FONTW = 32                            # the grid font's width for language 5 (ENFONTN 25 x 51 -> 32 x 51)


def text_off(va): return va - 0x400C00
def rdata_off(va): return va - 0x401200
def u32(v): return struct.pack('<I', v & 0xFFFFFFFF)
def h(b): return b.hex().upper()


conf = json.load(open(CONF, encoding='utf-8'))
if not os.path.exists(ORIG):
    sys.exit('%s is missing: run tools\\rd_kr.ps1 once (it copies the original from the game folder)' % ORIG)
exe = open(ORIG, 'rb').read()
if hashlib.sha256(exe).hexdigest().upper() != conf['exe_sha256']:
    sys.exit('%s is not the original RADICALDREAMERS.exe tools/rd_kr.json names' % ORIG)
by_at = {e['at']: e for e in conf['exe']}
for at, old, new, why in (('23281', '754F', 'EB4F', '00423E81 jne -> jmp (LABEL goes into the bytes it skips)'),
                          ('23471', '757D', 'EB7D', '00424071 jne -> jmp (HINT goes into the bytes it skips)')):
    e = by_at.get(at)
    if not e or e.get('hex') != old or e.get('to') != new:
        sys.exit('tools/rd_kr.json must keep the edit at %s: %s' % (at, why))
if '23392' in by_at:
    sys.exit('tools/rd_kr.json must not edit 23392 (00423F92): language 5 takes the hint branch of its own')

LANG = u32(0x0060EBA8)                # the launcher language (5 = the Korean slot)

# --- the grid -----------------------------------------------------------------------------------------------------
CHO = 'ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ'
JUNG = ''.join(chr(c) for c in range(0x314F, 0x3164))
JONG = 'ㄱㄲㄳㄴㄵㄶㄷㄹㄺㄻㄼㄽㄾㄿㅀㅁㅂㅄㅅㅆㅇㅈㅊㅋㅌㅍㅎ'
# the columns must be Unicode's own orders: initial L = TABL, vowel V = column - 2, final T = column - 1
for i, c in enumerate(CHO):
    assert unicodedata.name(chr(0x1100 + i)).split()[-1] == unicodedata.name(c).split()[-1], c
for i, c in enumerate(JUNG):
    assert unicodedata.name(chr(0x1161 + i)).split()[-1] == unicodedata.name(c).split()[-1], c
for i, c in enumerate(JONG):
    assert unicodedata.name(chr(0x11A8 + i)).split()[-1] == unicodedata.name(c).split()[-1], c
COLS, FIRST = 29, 2                   # the ROM's columns 0..28; the characters start at column 2
ROWS = [CHO, JUNG, JONG, 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz']
LABELS = ['자음', '모음', '받침']       # columns 0-1 of rows 1-3
GRID = ''.join((' ' * FIRST + r).ljust(COLS) for r in ROWS)   # ' ' = an empty cell (0 in the table: the cursor skips it)
assert len(GRID) == 5 * COLS and all(len(' ' * FIRST + r) <= COLS for r in ROWS)
HINT = '               /      로 결정    [Enter] 입력    [Backspace] 지우기'
OLD_HINT = '               /      로 결정'  # tools/rd_kr.json's 1CB544 (the table entry the other path still uses)
assert HINT.startswith(OLD_HINT) and len(HINT) < 0x80
assert by_at.get('1CB544', {}).get('to') == OLD_HINT, 'tools/rd_kr.json 1CB544 is not the hint this one extends'
NAME = '세르주'                        # the default name (the main game's translation)

KRGRID = 0x5C75D0                     # 5 x 29 UTF-16 cells (row 1 first)
TABL = KRGRID + 2 * len(GRID)         # U+3131..3163 -> the initial's index L, FF = not an initial
C28 = (TABL + 51 + 3) & ~3            # dword 28
W = C28 + 4                           # L"세르주"
U = W + 8                             # UTF-8 "세르주"
LBL = U + 10                          # the labels: 3 rows x 2 codes (Unicode - 6000h)
DATA_END = LBL + 12
ROW87 = 0x5BAAD0 + 2 * (0x87 * 192 + 0x40)
assert ROW87 == KRGRID and C28 % 4 == 0 and LBL % 2 == 0 and DATA_END <= ROW87 + 384, hex(DATA_END)
assert exe[rdata_off(ROW87):rdata_off(ROW87) + 384] == bytes(384), 'the lead-87h row is not empty'


def code(c): return ord(c) - 0x6000


data = bytearray()
for c in GRID:
    data += struct.pack('<H', 0 if c == ' ' else ord(c))
data += bytes(CHO.index(chr(c)) if chr(c) in CHO else 0xFF for c in range(0x3131, 0x3164))
data += bytes(C28 - (TABL + 51)) + u32(28) + (NAME + '\0').encode('utf-16-le') + (NAME + '\0').encode('utf-8')
assert KRGRID + len(data) == LBL
for lab in LABELS:
    data += b''.join(struct.pack('<H', code(c)) for c in lab)
assert KRGRID + len(data) == DATA_END


# --- a tiny assembler: bytes, labels, short and near jumps --------------------------------------------------------
class Asm:
    def __init__(self, org):
        self.org, self.items, self.at = org, [], {}

    def b(self, x): self.items.append(('b', bytes.fromhex(x) if isinstance(x, str) else bytes(x)))
    def label(self, n): self.items.append(('l', n))
    def j8(self, op, t): self.items.append(('j8', op, t))         # 1-byte opcode + rel8
    def j32(self, op, t): self.items.append(('j32', op, t))       # opcode bytes + rel32

    def size(self, it):
        return {'b': lambda: len(it[1]), 'l': lambda: 0, 'j8': lambda: 2, 'j32': lambda: len(it[1]) + 4}[it[0]]()

    def build(self):
        pc = self.org
        for it in self.items:
            if it[0] == 'l':
                self.at[it[1]] = pc
            pc += self.size(it)
        out, pc = bytearray(), self.org
        for it in self.items:
            n = self.size(it)
            if it[0] == 'b':
                out += it[1]
            elif it[0] in ('j8', 'j32'):
                t = self.at[it[2]] if isinstance(it[2], str) else it[2]
                d = t - (pc + n)
                if it[0] == 'j8':
                    assert -128 <= d <= 127, (it, d)
                    out += bytes([it[1], d & 0xFF])
                else:
                    out += it[1] + struct.pack('<i', d)
            pc += n
        return bytes(out)


G = 0x5A5913                          # after the 19 bytes of 005A5900 (tools/rd_kr.json); .text ends at 005A5A00
a = Asm(G)
a.label('DISPATCH')
a.b('81F90BA0C000')                   # cmp ecx,0C0A00Bh          (the original check)
a.j32(b'\x0F\x84', 0x41DD7E)          # je 0041DD7E
a.b('81F910C3C000')                   # cmp ecx,0C0C310h
a.j8(0x74, 'HOOK_A')                  # je HOOK_A
a.label('BACK')
a.j32(b'\xE9', 0x41DDE8)              # jmp 0041DDE8              (the rest of every hook)
a.label('HOOK_A')
a.b('8B7304')                         # mov esi,[ebx+4]           WRAM (direct page 0 in the NMI)
a.b('0FB6466A')                       # movzx eax,byte [esi+6Ah]  $6A = position
a.b('48')                             # dec eax
a.j8(0x78, 'BACK')                    # js BACK                   nothing before it
a.b('8DBC4600400000')                 # lea edi,[esi+eax*2+4000h] &buffer[pos-1]
a.b('0FB717')                         # movzx edx,word [edi]      the previous character
a.b('0FB64E59')                       # movzx ecx,byte [esi+59h]  $59 = column
a.b('8A465A')                         # mov al,[esi+5Ah]          $5A = row
a.b('3C02')                           # cmp al,2
a.j8(0x75, 'FINAL')                   # jne FINAL
a.b('80FED1')                         # cmp dh,0D1h               a lone jamo?
a.j8(0x75, 'BACK')                    # jne BACK
a.b(b'\x0F\xB6\x82' + u32(TABL - 0xD131))   # movzx eax,byte [edx+TABL-0D131h]
a.b('3C13')                           # cmp al,13h                an initial?
a.j8(0x73, 'BACK')                    # jae BACK
a.b('6BC015')                         # imul eax,eax,15h          L*21
a.b('01C8')                           # add eax,ecx               +column (V = column - 2)
a.b('6BC01C')                         # imul eax,eax,1Ch          *28
a.b(b'\x05' + u32(0x4C00 - FIRST * 28))     # add eax,4BC8h      the syllable's code (4C00h - 2*28: V = column - 2)
a.j8(0xEB, 'STORE')                   # jmp STORE
a.label('FINAL')
a.b('3C03')                           # cmp al,3
a.j8(0x75, 'BACK')                    # jne BACK
a.b('8D8200B4FFFF')                   # lea eax,[edx-4C00h]
a.b('3DA42B0000')                     # cmp eax,2BA4h             a syllable?
a.j8(0x73, 'BACK')                    # jae BACK
a.b('99')                             # cdq                       (edx = 0)
a.b(b'\xF7\x35' + u32(C28))           # div dword [C28]           edx = T
a.b('85D2')                           # test edx,edx              no final yet?
a.j8(0x75, 'BACK')                    # jnz BACK
a.b('0FB707')                         # movzx eax,word [edi]
a.b(b'\x8D\x44\x08' + bytes([(1 - FIRST) & 0xFF]))  # lea eax,[eax+ecx-1]   +T (T = column - 1)
a.label('STORE')
a.b('668907')                         # mov [edi],ax              buffer[pos-1] = the syllable
a.b('FE4E6B')                         # dec byte [esi+6Bh]        as C3E4: DEC $6B
a.b('0FB6466B')                       # movzx eax,byte [esi+6Bh]
a.b('C6840614400000FF')               # mov byte [esi+eax+4014h],0FFh   $7E:4014[$6B] = FF
a.b('804E5402')                       # or byte [esi+54h],2       $54 |= 2 (redraw)
a.b('8B4308')                         # mov eax,[ebx+8]           the CPU
a.b('66C7403433C3')                   # mov word [eax+34h],0C333h PC = C333 (RTS)
a.j32(b'\xE9', 0x41DDE8)              # jmp 0041DDE8
a.label('GRID')                       # 0042446C: eax = row*28+col (row 1..5, col 0..28), bl = col, dl = row;
                                      # out: ecx = the cell's character, 0 = empty
a.b(b'\x83\x3D' + LANG + b'\x05')     # cmp dword [0060EBA8],5
a.j8(0x75, 'G_LAT')                   # jne G_LAT
a.b('0FB6CA')                         # movzx ecx,dl
a.b('01C8')                           # add eax,ecx               row*29+col
a.b(b'\x0F\xB7\x0C\x45' + u32(KRGRID - 2 * COLS))   # movzx ecx,word [eax*2+KRGRID-3Ah]   (row 0 is never asked)
a.b('C3')                             # ret
a.label('G_LAT')
a.b('33C9')                           # xor ecx,ecx
a.b('80FB1C')                         # cmp bl,1Ch                column 28: empty, as before
a.j8(0x73, 'G_RET')                   # jae G_RET
a.b(b'\x0F\xB7\x0C\x45' + u32(0x5CC770))   # movzx ecx,word [eax*2+5CC770h]   the Latin grid (as before)
a.label('G_RET')
a.b('C3')                             # ret
a.label('NAME')                       # 0041F9B4 / 0041FA81: the default name for [NAME]
a.b('58')                             # pop eax                   (where to go back to; eax is free at both callers)
a.b(b'\x83\x3D' + LANG + b'\x05')     # cmp dword [0060EBA8],5
a.j8(0x75, 'N_EN')                    # jne N_EN
a.b(b'\x6A' + bytes([len(NAME.encode('utf-8'))]) + b'\x68' + u32(U))   # push 9 / push "세르주" (UTF-8)
a.b('FFE0')                           # jmp eax
a.label('N_EN')
a.b(b'\x6A\x05\x68' + u32(0x5EA91C))  # push 5 / push "Serge"   (as before)
a.b('FFE0')                           # jmp eax
a.label('END')
cave = a.build()
DISPATCH, HOOK_A, GRIDF, NAMEF = a.at['DISPATCH'], a.at['HOOK_A'], a.at['GRID'], a.at['NAME']
assert a.at['END'] - a.at['NAME'] == 28
assert a.at['END'] <= 0x5A5A00, hex(a.at['END'])
assert exe[text_off(G):text_off(G) + len(cave)] == bytes(len(cave)), 'the cave is not empty'

# --- LABEL (00423E83, 79 unused bytes): called for every grid cell drawn (C0C001), ecx = the name-entry object -------
L_AT, L_ROOM = 0x423E83, 79
assert exe[text_off(0x423E81):text_off(0x423E83)] == bytes.fromhex('754F')      # jne 00423ED2 (tools/rd_kr.json: -> jmp)
lb = Asm(L_AT)
lb.label('LABEL')
lb.b(b'\x83\x3D' + LANG + b'\x05')    # cmp dword [0060EBA8],5
lb.j8(0x75, 'L_GO')                   # jne L_GO
lb.b('8B8140110000')                  # mov eax,[ecx+1140h]       the cell's column (counted by 004241E0, reset per row)
lb.b('83F802')                        # cmp eax,2
lb.j8(0x73, 'L_GO')                   # jae L_GO
lb.b('8B9144110000')                  # mov edx,[ecx+1144h]       the row (Y of C199, set by the C0BF05 hook)
lb.b('4A')                            # dec edx
lb.b('83FA03')                        # cmp edx,3
lb.j8(0x73, 'L_GO')                   # jae L_GO                  rows 1..3 only
lb.b('8D0450')                        # lea eax,[eax+edx*2]       (row-1)*2 + column
lb.b(b'\x0F\xB7\x04\x45' + u32(LBL))  # movzx eax,word [eax*2+LBL]
lb.b('8B5308')                        # mov edx,[ebx+8]           the CPU (ebx = the hook dispatcher's object)
lb.b('66894238')                      # mov [edx+38h],ax          A = the label's syllable
lb.label('L_GO')
lb.j32(b'\xE9', 0x4241E0)             # jmp 004241E0              draw the cell as always
lb.label('FONTW')                     # 0041CD27 calls it: the grid font's width
lb.b(b'\x58')                         # pop eax   (free: 0041B410's result, unused)
lb.b(b'\x83\x3D' + LANG + b'\x05')    # cmp dword [0060EBA8],5
lb.j8(0x75, 'F_EN')                   # jne F_EN
lb.b(bytes([0x6A, FONTW]))            # push FONTW
lb.j8(0xEB, 'F_GO')                   # jmp F_GO
lb.label('F_EN')
lb.b('6A19')                          # push 19h  (as before)
lb.label('F_GO')
lb.b('8D8BF8120000')                  # lea ecx,[ebx+12F8h]
lb.b('FFE0')                          # jmp eax
lb.label('L_END')
label_code = lb.build()
LABELF, FONTWF = lb.at['LABEL'], lb.at['FONTW']
assert len(label_code) <= L_ROOM, len(label_code)
label_code += b'\xCC' * (L_ROOM - len(label_code))

# --- HINT (00424073, 125 unused bytes) -----------------------------------------------------------------------------
H_AT, H_ROOM = 0x424073, 125
assert exe[text_off(0x424071):text_off(0x424073)] == bytes.fromhex('757D')      # jne 004240F0 (tools/rd_kr.json: -> jmp)
hint_bytes = HINT.encode('utf-16-le') + b'\0\0'
assert len(hint_bytes) <= H_ROOM, len(hint_bytes)

# --- 0041E0C7: lead 4C..77 like A0..DF (eax is 0 on this path; ecx = lead, edx = trail; ecx is overwritten at E0E2) --
d = Asm(0x41E0C7)
d.b('80E9A0')                         # sub cl,0A0h
d.b('80F940')                         # cmp cl,40h                lead A0..DF
d.j8(0x72, 'MAP')                     # jb MAP
d.b('80C154')                         # add cl,54h                (cl = lead - 4Ch)
d.b('80F92C')                         # cmp cl,2Ch                lead 4C..77
d.j8(0x73, 0x41E0E2)                  # jae 0041E0E2
d.b('80E954')                         # sub cl,54h                (cl = lead + 60h, mod 100h)
d.label('MAP')
d.b('8AE1')                           # mov ah,cl
d.b('8AC2')                           # mov al,dl
d.b('90909090')                       # nop x4
dec_new = d.build()
assert len(dec_new) == 27
assert exe[text_off(0x41E0C7):text_off(0x41E0C7) + 27] == bytes.fromhex(
    '81F9A00000007213' '81F9E0000000730B' '8D4160' 'C1E008' '0BC2' '0FB7C0')

# --- 0041DCE8: the intro's default name (eax = [ebx+12F4h], front end 0) -----------------------------------------------
i = Asm(0x41DCE8)
i.b('8B4004')                                         # mov eax,[eax+4]   WRAM
i.b(b'\xBA' + struct.pack('<HH', 0x8572, 0x8584))     # mov edx: S e
i.b(b'\xB9' + struct.pack('<HH', 0x8591, 0x8586))     # mov ecx: r g
i.b(b'\x66\xBE' + struct.pack('<H', 0x8584))          # mov si: e
i.b(b'\x83\x3D' + LANG + b'\x05')                     # cmp dword [0060EBA8],5
i.j8(0x75, 'W')                                       # jne W
i.b(b'\xC6\x40\x59' + bytes([FIRST]))                 # mov byte [eax+59h],2   the cursor starts on column 2
                                                      # (BECD cleared $59; the ROM never checks the first cell)
assert len(NAME) == 3
i.b(b'\xBA' + struct.pack('<HH', code(NAME[0]), code(NAME[1])))
i.b(b'\xB9' + struct.pack('<HH', code(NAME[2]), 0x853F))   # 주, space
i.b(b'\x66\xBE' + struct.pack('<H', 0x853F))          # space (never FFFF: A40D would loop forever)
i.label('W')
i.b('899000400000')                                   # mov [eax+4000h],edx
i.b('898804400000')                                   # mov [eax+4004h],ecx
i.b('6689B008400000')                                 # mov [eax+4008h],si
i.j32(b'\xE9', 0x41DDE8)                              # jmp 0041DDE8
i.label('I_END')
intro = i.build()
assert len(intro) <= 89
intro += b'\xCC' * (89 - len(intro))
assert exe[text_off(0x41DCE8):text_off(0x41DCE8) + 89] == bytes.fromhex(
    '8B4004' '66C780004000007285' '8B83F4120000' '8B4004' '66C780024000008485' '8B83F4120000' '8B4004'
    '66C780044000009185' '8B83F4120000' '8B4004' '66C780064000008685' '8B83F4120000' '8B4004'
    '66C780084000008485' 'E9A7000000')


def call(src, dst, n):
    return b'\xE8' + struct.pack('<i', dst - (src + 5)) + b'\x90' * (n - 5)


def jmp(src, dst, n):
    return b'\xE9' + struct.pack('<i', dst - (src + 5)) + b'\x90' * (n - 5)


def edit(va, new, old_hex, note, rdata=False):
    off = rdata_off(va) if rdata else text_off(va)
    old = exe[off:off + len(new)]
    if old_hex is not None:
        assert old == bytes.fromhex(old_hex), '%08X: %s' % (va, h(old))
    return {'at': '%X' % off, 'hex': h(old), 'to': h(new), 'note': note}


edits = [
    edit(0x41DD76, jmp(0x41DD76, DISPATCH, 8), '81F90BA0C000756A',
         '0041DD76 (the hook chain\'s last check, C0A00B): -> jmp %08X (C0A00B as before; C0C310 = A pressed: '
         'jamo composition, %08X)' % (DISPATCH, HOOK_A)),
    edit(G, cave, None, '%08X: dispatch + the composition hook (row 2 vowel after a lone initial -> LV; row 3 final after a '
                        'syllable without one -> +T; V = column - 2, T = column - 1; then as C3E4 does and PC = C333); '
                        '%08X: the cell\'s character (language 5: the 29-column grid at %08X); %08X: the name for [NAME] '
                        'when the save has none (push 9 / UTF-8 at %08X, else push 5 / "Serge")' % (G, GRIDF, KRGRID, NAMEF, U)),
    edit(0x424450, bytes.fromhex('80FB1D'), '80FB1C',
         '00424450 (00424420, the column check): cmp bl,1Ch -> 1Dh (column 28 reaches %08X, which keeps it empty '
         'for every language but 5)' % GRIDF),
    edit(0x42446C, call(0x42446C, GRIDF, 8), '0FB70C4570C75C00',
         '0042446C (name entry, the character of a cell): movzx ecx,word [eax*2+5CC770h] -> call %08X' % GRIDF),
    edit(0x41DBBB, call(0x41DBBB, LABELF, 5), 'E820660000',
         '0041DBBB (C0C001, a grid cell is drawn): call 004241E0 -> call %08X (language 5: the row labels)' % LABELF),
    edit(L_AT, label_code, None, '%08X (the Japanese title branch 00423E81 jumps over): language 5, rows 1-3, columns 0-1 '
                                 '-> A = the label (%s) at %08X, then jmp 004241E0; %08X: the grid font width'
                                 % (L_AT, ' '.join(LABELS), LBL, FONTWF)),
    edit(0x423F94, b'\x6A' + bytes([len(HINT)]), '6A0A',
         '00423F94 (the hint line, language 5): push 0Ah -> push %d' % len(HINT)),
    edit(0x423F9B, b'\x68' + u32(H_AT), '689CAA5E00',
         '00423F9B: push 005EAA9C -> push %08X (L"%s")' % (H_AT, HINT.strip())),
    edit(H_AT, hint_bytes, None, '%08X (the other Japanese hint branch, 00424071 jumps over): L"%s"' % (H_AT, HINT)),
    edit(0x41E0C7, dec_new, None, '0041E0C7 (0041E040, code -> Unicode): lead 4Ch..77h decodes like A0h..DFh '
                                  '((lead+60h)<<8|trail): the 11,172 syllables as U+AC00.. - 6000h'),
    edit(0x41DCE8, intro, None, '0041DCE8 (C0BEED, the intro\'s default name): language 5 writes %s and two spaces '
                                '(853F) instead of "Serge", and $59 = %d (the cursor starts on the first character, '
                                'not on a label)' % (' '.join(NAME), FIRST)),
    edit(0x41F9B4, call(0x41F9B4, NAMEF, 7), '6A05681CA95E00',
         '0041F9B4 ("ＳＳＳＳＳＳＳＳ" = no name): push 5 / push "Serge" -> call %08X' % NAMEF),
    edit(0x41FA81, call(0x41FA81, NAMEF, 7), '6A05681CA95E00', '0041FA81 (the ROM\'s "セルジュ"): the same'),
    edit(0x423C5E, b'\x83\x3D' + LANG + b'\x05', '83B8C013000005',
         '00423C5E (the grey name of an empty entry): its Japanese branch by the launcher language'),
    edit(0x423C67, b'\x6A' + bytes([len(NAME)]) + b'\x68' + u32(W), '6A046824A95E00',
         '00423C67: that branch draws L"%s" (%d characters)' % (NAME, len(NAME))),
    edit(KRGRID, bytes(data), None, '005C75D0 (the unused lead-87h row of the SJIS table): the jamo grid (5 x 29), '
                                    'the initials\' table (%08X), 28 (%08X), L"%s" (%08X), UTF-8 "%s" (%08X), '
                                    'the labels (%08X)' % (TABL, C28, NAME, W, NAME, U, LBL), rdata=True),
    edit(0x41CD27, call(0x41CD27, FONTWF, 8), '6A198D8BF8120000',
         '0041CD27 (the name-entry grid font, ENFONTN 25 x 51): push 19h / lea ecx,[ebx+12F8h] -> '
         'call %08X (%d x 51 for language 5)' % (FONTWF, FONTW)),
]

# --- the fonts: KS X 1001's 2,350 syllables and the 51 jamo, so that every composable name that matters shows ------
KS = ''.join(chr(c) for c in range(0xAC00, 0xD7A4) if len(chr(c).encode('euc-kr')) == 2)
assert len(KS) == 2350
JAMO = ''.join(chr(c) for c in range(0x3131, 0x3164))
extra = ''.join(sorted(set(HINT + ''.join(LABELS) + NAME) - set(KS + JAMO + ' ')))

doc = {
    '_comment': 'Made by tools/rd_name_kr.py (do not edit by hand): the Hangul name entry of RADICAL DREAMERS '
                '(launcher language 5) by jamo composition. tools/rd_kr.json names this file in name_entry: '
                'tools/rd_kr.cs adds these exe edits to its own and puts name_chars into every font. '
                'tests/rd_name_check.py runs the machine code against build/rd (layout is for it).',
    'name_chars': KS + JAMO + extra,
    'exe': edits,
    'layout': {'grid': GRID, 'cols': COLS, 'first': FIRST, 'rows': ROWS, 'labels': LABELS, 'hint': HINT, 'name': NAME,
               'fontw': FONTW},
}
text = json.dumps(doc, ensure_ascii=False, indent=1) + '\n'

print('grid (5 rows of %d; labels in columns 0-1):' % COLS)
for r in range(5):
    lab = LABELS[r] if r < 3 else '  '
    print('  |' + lab + GRID[COLS * r + FIRST:COLS * r + COLS] + '|')
print('cave %08X..%08X (%d bytes, %d left before 005A5A00): dispatch %08X, hook %08X, grid %08X, name %08X'
      % (G, G + len(cave) - 1, len(cave), 0x5A5A00 - G - len(cave), DISPATCH, HOOK_A, GRIDF, NAMEF))
print('label %08X..%08X (%d of %d bytes, font width %d at %08X); hint %08X (%d of %d bytes, %d characters)'
      % (L_AT, lb.at['L_END'] - 1, lb.at['L_END'] - L_AT, L_ROOM, FONTW, FONTWF, H_AT, len(hint_bytes), H_ROOM, len(HINT)))
print('data %08X..%08X: grid, TABL %08X, 28 %08X, L"%s" %08X, UTF-8 %08X, labels %08X'
      % (KRGRID, DATA_END - 1, TABL, C28, NAME, W, U, LBL))
print('intro 0041DCE8: %d of 89 bytes' % (i.at['I_END'] - 0x41DCE8))
print('fonts: %d syllables + %d jamo + %r' % (len(KS), len(JAMO), extra))
print('%d exe edits' % len(edits))
if '--check' in sys.argv[1:]:
    same = os.path.exists(OUT) and open(OUT, encoding='utf-8').read() == text
    print('%s: %s' % (OUT, 'as this script makes it' if same else 'NOT what this script makes (run it without --check)'))
    sys.exit(0 if same else 1)
with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
    f.write(text)
print('->', OUT)
