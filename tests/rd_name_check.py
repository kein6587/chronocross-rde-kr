# -*- coding: utf-8 -*-
"""The Hangul name entry of RADICAL DREAMERS (tools/rd_name_kr.py) in build/rd, by running the exe's own machine code
in tests/x86emu.py: no game, no window, and no line of the story printed (only counts and addresses).

  python -I tests/rd_name_check.py

Needs backup/RADICALDREAMERS.exe (the original) and build/rd (tools/rd_kr.ps1). A problem ends with exit code 1.
1. 0041E040 (code -> Unicode) for all 65,536 codes, original vs built: only lead 4Ch..77h (the syllables) and the
   lead-87h row (where the new data sits; nothing uses 87xx) may differ; syllables and jamo decode right
2. 00424420 (the character of a cell) for every row and column: language 5 -> the jamo grid, the others as the
   original; the row labels (C0C001 -> LABEL -> 004241E0), which the cursor skips; the hint line (00423F7B)
3. the composition hook, driven through 0041DD76 the way the ROM's C293 calls it: set sequences, all 399 LV and
   10,773 LVT names, random sequences against a model; it touches nothing but what C3E4 would
4. the intro's default name and the cursor's first column, the default for [NAME], the grey name, the grid font width
5. [NAME] in the dialogue: 0041F8D0 with the confirmed name at $7E:0950 (the ROM copies the name buffer there as is)
6. the fonts have name_chars and A-Z a-z; translate.txt keeps [NAME] (the particles after it: tools/text_check.py --rd)
"""
import csv, io, json, os, random, struct, sys, zipfile

sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))     # -I leaves the script's folder out
from x86emu import CPU, Mem, load_pe, Fault

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORIG = os.path.join(ROOT, 'backup', 'RADICALDREAMERS.exe')
OUT = os.path.join(ROOT, 'build', 'rd')
spec = json.load(open(os.path.join(ROOT, 'tools', 'rd_name_kr.json'), encoding='utf-8'))
conf = json.load(open(os.path.join(ROOT, 'tools', 'rd_kr.json'), encoding='utf-8'))
lay = spec['layout']
GRID, COLS, FIRST, NAME = lay['grid'], lay['cols'], lay['first'], lay['name']
bad = 0


def fail(msg):
    global bad
    bad += 1
    if bad <= 40:
        print('  PROBLEM:', msg)


WR, CPUS, OBJ, STK, SENT, XOBJ = 0x10000000, 0x20000000, 0x30000000, 0x7FF00000, 0xDEAD0000, 0x40000000


def machine(path):
    mem = Mem()
    load_pe(path, mem)
    mem.add(WR, bytearray(0x5000))
    mem.add(CPUS, bytearray(0x100))
    mem.add(OBJ, bytearray(0x2000))
    mem.add(STK, bytearray(0x10000))
    mem.add(XOBJ, bytearray(0x100))
    mem.write(OBJ + 4, 4, WR)
    mem.write(OBJ + 8, 4, CPUS)
    mem.write(OBJ + 0x12F4, 4, OBJ)
    mem.write(OBJ + 0x1084, 4, OBJ)
    mem.write(OBJ + 0x13C0, 4, 0)            # front end 0 (the Korean slot runs the English front end)
    mem.write(XOBJ + 4, 4, OBJ)              # 0041F8D0's object: [X+4] = OBJ, [OBJ+4] = WRAM
    return mem, CPU(mem)


for p in (ORIG, os.path.join(OUT, 'RADICALDREAMERS.exe')):
    if not os.path.exists(p):
        sys.exit('%s is missing: run tools\\rd_kr.ps1 first' % p)
new_mem, new = machine(os.path.join(OUT, 'RADICALDREAMERS.exe'))
old_mem, old = machine(ORIG)


def fresh(cpu):
    cpu.r = [0x11111111 * (k + 1) & 0xFFFFFFFF for k in range(8)]
    cpu.r[4] = STK + 0x8000


def set_lang(mem, lang): mem.write(0x0060EBA8, 4, lang)


def decode(cpu, code):
    fresh(cpu)
    cpu.r[1] = code
    cpu.push(SENT)
    cpu.eip = 0x41E040
    cpu.run({SENT})
    return cpu.r[0]


def code(ch): return (ord(ch) - 0x6000) & 0xFFFF       # a syllable or a jamo in the name buffer


# --- 1. the decoder ---------------------------------------------------------------------------------------------------
print('1. 0041E040 for all codes')
diff = []
for c in range(0x10000):
    a, b = decode(old, c), decode(new, c)
    if a != b:
        diff.append(c)
    if 0x4C00 <= c <= 0x77A3 and b != c + 0x6000:
        fail('syllable code %04X -> %04X' % (c, b))
    if 0xD131 <= c <= 0xD163 and b != c - 0xD131 + 0x3131:
        fail('jamo code %04X -> %04X' % (c, b))
    if b >> 16:
        fail('code %04X -> %08X (upper bits)' % (c, b))
n87 = len([c for c in diff if c >> 8 == 0x87])
other = [c for c in diff if not (0x4C <= c >> 8 <= 0x77) and c >> 8 != 0x87]
print('   codes that decode differently: %d = %d with lead 4C..77 + %d with lead 87 + %d others'
      % (len(diff), len(diff) - n87 - len(other), n87, len(other)))
if other:
    fail('other codes differ: %s' % ' '.join('%04X' % c for c in other[:20]))
if len([c for c in diff if 0x4C <= c >> 8 <= 0x77]) != 0x2C00:
    fail('not every 4C00..77FF code changed')
print('   samples: 4C00->%s 77A3->%s D131->%s D163->%s 8560->%s 853F->%r' % tuple(
    chr(decode(new, c)) for c in (0x4C00, 0x77A3, 0xD131, 0xD163, 0x8560, 0x853F)))


# --- 2. the cells, the labels, the hint -------------------------------------------------------------------------------
def cell(cpu, mem, row, col):
    fresh(cpu)
    cpu.r[1] = OBJ
    mem.write(CPUS + 0x38, 2, 0x1234)
    cpu.push(row)
    cpu.push(col)
    cpu.push(SENT)
    cpu.eip = 0x424420
    cpu.run({SENT})
    return cpu.r[0] & 0xFF, mem.read(CPUS + 0x38, 2)


print('2. 00424420 for rows 0..12, columns 0..31')
for lang in range(6):
    set_lang(new_mem, lang)
    set_lang(old_mem, lang)
    for row in range(13):
        for col in range(32):
            got = cell(new, new_mem, row, col)
            if lang != 5:
                want = cell(old, old_mem, row, col)
            elif row == 0 or row > 0x0B:
                want = (0, 0x1234)
            elif row > 5 or col >= COLS or GRID[(row - 1) * COLS + col] == ' ':
                want = (1, 0x81A1)
            else:
                ch = ord(GRID[(row - 1) * COLS + col])
                want = (1, (ch - 0x7AE1 if ch < 0x80 else ch - 0x6000) & 0xFFFF)
            if got != want:
                fail('language %d row %d col %d: %s, want %s' % (lang, row, col, got, want))
set_lang(new_mem, 5)
for row in range(1, 6):
    print('   language 5 row %d: |%s|' % (row, ''.join('.' if cell(new, new_mem, row, c)[1] == 0x81A1 else
                                                     chr(decode(new, cell(new, new_mem, row, c)[1])) for c in range(COLS))))

print('   the row labels (C0C001: 0041DBBB -> LABEL -> 004241E0)')
LABS = lay['labels']
NOBJ = OBJ + 0x800                           # the name-entry object (ebx+270h)
new_mem.write(NOBJ + 0x1084, 4, 0)           # (LABEL must not need it)
new_mem.write(NOBJ - 0x270 + 8, 4, CPUS)     # ebx+8 = the CPU, as in the dispatcher
drawn = {}
for lang in range(6):
    set_lang(new_mem, lang)
    for row in range(13):
        for col in range(32):
            fresh(new)
            new.r[3] = NOBJ - 0x270             # ebx: the dispatcher's object
            new_mem.write(NOBJ + 0x1140, 4, col)
            new_mem.write(NOBJ + 0x1144, 4, row)
            new_mem.write(CPUS + 0x38, 2, 0x8140)   # what BFFE leaves for an empty cell
            esp0 = new.r[4]
            new.eip = 0x41DBB5
            stop = new.run({0x4241E0, 0x41DBC0, 0x41DDE8})
            a_ = new_mem.read(CPUS + 0x38, 2)
            if stop != 0x4241E0 or new.r[1] != NOBJ or new.r[4] != esp0 - 4 or new_mem.read(new.r[4], 4) != 0x41DBC0:
                fail('label lang %d row %d col %d: stop %08X ecx %08X esp %+d' % (lang, row, col, stop, new.r[1], new.r[4] - esp0))
            if new.r[3] != NOBJ - 0x270 or new.r[5] != 0x66666666 or new.r[6] != 0x77777777 or new.r[7] != 0x88888888:
                fail('label lang %d row %d col %d: ebx/ebp/esi/edi changed' % (lang, row, col))
            want = ord(LABS[row - 1][col]) - 0x6000 if lang == 5 and 1 <= row <= 3 and col < FIRST else 0x8140
            if a_ != want:
                fail('label lang %d row %d col %d: A %04X, want %04X' % (lang, row, col, a_, want))
            if lang == 5 and a_ != 0x8140:
                drawn[(row, col)] = chr(decode(new, a_))
print('   language 5 draws %s; every other cell and language: A untouched, ecx = the object, the return address kept'
      % ' '.join('%d.%d %s' % (r, c, ch) for (r, c), ch in sorted(drawn.items())))
set_lang(new_mem, 5)
for row in range(1, 4):
    for col in range(FIRST):
        if cell(new, new_mem, row, col) != (1, 0x81A1):
            fail('label cell row %d col %d is selectable' % (row, col))
print('   the label cells are empty to 00424420 (81A1): the cursor skips them')

print('   the hint line (00423F7B -> 00413D20)')
for lang in range(6):
    set_lang(new_mem, lang)
    fresh(new)
    new.r[5] = STK + 0x9000                      # ebp
    new.eip = 0x423F7B
    stop = new.run({0x423FA4, 0x423FB2})
    if lang == 5:
        p, n = new_mem.read(new.r[4], 4), new_mem.read(new.r[4] + 4, 4)
        s = new_mem.bytes(p, 2 * n).decode('utf-16-le')
        ok = stop == 0x423FA4 and s == lay['hint'] and new.r[1] == STK + 0x9000 - 0x2C
        print('   language 5: %d characters at %08X: %r %s' % (n, p, s, 'ok' if ok else 'WRONG'))
        if not ok:
            fail('hint %08X %r' % (stop, s))
    elif stop != 0x423FB2:
        fail('hint lang %d -> %08X' % (lang, stop))
print('   other languages: the table (00423FB2) as before')

# --- 3. the composition hook ------------------------------------------------------------------------------------------
set_lang(new_mem, 5)
mem, cpu = new_mem, new


def b8(a): return mem.read(WR + a, 1)
def s8(a, v): mem.write(WR + a, 1, v & 0xFF)
def buf(i): return mem.read(WR + 0x4000 + 2 * i, 2)
def setbuf(i, v): mem.write(WR + 0x4000 + 2 * i, 2, v)


def dispatch(pc):
    fresh(cpu)
    cpu.r[1] = pc
    cpu.r[3] = OBJ
    keep = list(cpu.r)
    cpu.eip = 0x41DD76
    stop = cpu.run({0x41DDE8, 0x41DD7E})
    if cpu.r[3] != keep[3] or cpu.r[4] != keep[4] or cpu.r[5] != keep[5]:
        fail('ebx/esp/ebp changed')
    return stop


def reset():
    mem.regions[[r[0] for r in mem.regions].index(WR)][2][:] = bytearray(0x5000)
    for k in range(9):
        setbuf(k, 0xFFFF)
    s8(0x6A, 0)
    s8(0x6B, 0)


def press(key, row, col):
    """one frame of C293 with A or B pressed, the cursor on (row, col)"""
    s8(0x59, col)
    s8(0x5A, row)
    pos = b8(0x6A)
    s8(0x6B, pos)                          # BF45: $6B = $6A every frame
    s8(0x4014 + pos, pos)                  # C2D9
    ok, c = cell(cpu, mem, row, col)
    assert ok and c != 0x81A1, (row, col)
    setbuf(pos, c)                         # C2E9: the preview
    if key == 'B':
        if pos:
            s8(0x6A, pos - 1); s8(0x6B, b8(0x6B) - 1); setbuf(pos - 1, buf(pos)); s8(0x54, b8(0x54) | 2)
        return 'deleted'
    mem.write(CPUS + 0x34, 2, 0xC310)
    if dispatch(0xC0C310) != 0x41DDE8:
        fail('C0C310 did not end at 0041DDE8')
    pc = mem.read(CPUS + 0x34, 2)
    if pc == 0xC333:
        return 'combined'
    if pc != 0xC310:
        fail('PC %04X' % pc)
    if pos * 2 >= 0x10:                    # C31B (the width $6E is not modelled)
        return 'full'
    s8(0x6A, pos + 1); s8(0x6B, b8(0x6B) + 1); setbuf(pos + 1, buf(pos)); s8(0x54, b8(0x54) | 2)
    return 'appended'


CHO, JUNG, JONG = lay['rows'][0], lay['rows'][1], lay['rows'][2]
assert GRID[FIRST:FIRST + len(CHO)] == CHO and GRID[COLS + FIRST:COLS + FIRST + len(JUNG)] == JUNG


def where(kind, ch):
    row = {'I': 1, 'V': 2, 'F': 3}.get(kind) or (4 if ch.isupper() else 5)
    return row, GRID[(row - 1) * COLS:row * COLS].index(ch)


def tokens(s):
    """'ㅅㅔ_ㄴ<A': initials, vowels, _final, < = B, Latin"""
    t, k = [], 0
    while k < len(s):
        c = s[k]
        if c == '_':
            t.append(('F', s[k + 1])); k += 2; continue
        t.append(('B', None) if c == '<' else ('I', c) if c in CHO else ('V', c) if c in JUNG else ('F', c) if c in JONG else ('L', c))
        k += 1
    return t


def name():
    return ''.join(chr(decode(cpu, buf(i))) for i in range(b8(0x6A)))


def typed(seq):
    reset()
    cur = (1, FIRST)
    for kind, ch in seq:
        if kind == 'B':
            press('B', *cur)
        else:
            cur = where(kind, ch)
            press('A', *cur)
    return name()


def model(seq):
    n = []
    for kind, ch in seq:
        if kind == 'B':
            n = n[:-1]
            continue
        p = n[-1] if n else None
        if kind == 'V' and p is not None and p in set(CHO):
            n[-1] = chr(0xAC00 + (CHO.index(p) * 21 + JUNG.index(ch)) * 28)
        elif kind == 'F' and p and 0xAC00 <= ord(p) <= 0xD7A3 and (ord(p) - 0xAC00) % 28 == 0:
            n[-1] = chr(ord(p) + JONG.index(ch) + 1)
        elif len(n) < 8:
            n.append(ch)
    return ''.join(n)


print('3. the composition hook')
for s, want in [('ㅅㅔㄹㅡㅈㅜ', '세르주'), ('ㅅㅔㄹㅡㅈㅜ_ㄴ', '세르준'), ('ㄱㅏ_ㅇㅇㅏㅈㅣ', '강아지'), ('ㅋㅣㄷㅡ', '키드'),
                ('ㄷㅏ_ㄺ', '닭'), ('ㄱㅏ_ㄱ_ㄱ', '각ㄱ'), ('ㄱㅏㅏ', '가ㅏ'), ('ㅏ_ㄱㅏ', 'ㅏ가'), ('ㄳㅏ', 'ㄳㅏ'),
                ('ㅅㅔㄹㅡㅈㅜ<', '세르'), ('ㅅㅔ<ㅅㅏ', '사'), ('Serge', 'Serge'), ('Aㅏ', 'Aㅏ'), ('ㄱㅘ_ㅇ', '광'),
                ('ㄱㅏㄱㅏㄱㅏㄱㅏㄱㅏㄱㅏㄱㅏㄱㅏㄱㅏ', '가가가가가가가가'), ('ㄱㅏㄱㅏㄱㅏㄱㅏㄱㅏㄱㅏㄱㅏㄱㅏ_ㅇ', '가가가가가가가강'),
                ('ㄱㄱㄱㄱㄱㄱㄱㄱㅏ', 'ㄱㄱㄱㄱㄱㄱㄱ가'), ('ㅎㅣ_ㅎ', '힣'), ('ㅃㅢ', '쁴'), ('ㅇ_ㅇ', 'ㅇㅇ'), ('_ㅇㅏ', '아')]:
    got = typed(tokens(s))
    print('   %-26s -> %-10s %s' % (s, got, 'ok' if got == want == model(tokens(s)) else 'WANT %s (model %s)' % (want, model(tokens(s)))))
    if not got == want == model(tokens(s)):
        fail(s)
n = 0
for L in CHO:
    for V in JUNG:
        got = typed([('I', L), ('V', V)])
        if got != chr(0xAC00 + (CHO.index(L) * 21 + JUNG.index(V)) * 28):
            fail('%s+%s -> %s' % (L, V, got))
        n += 1
        for T in JONG:
            got = typed([('I', L), ('V', V), ('F', T)])
            if got != chr(0xAC00 + (CHO.index(L) * 21 + JUNG.index(V)) * 28 + JONG.index(T) + 1):
                fail('%s+%s+%s -> %s' % (L, V, T, got))
            n += 1
print('   every initial x vowel (x final): %d names' % n)
rnd = random.Random(5)
pool = [('I', c) for c in CHO] + [('V', c) for c in JUNG] * 2 + [('F', c) for c in JONG] + [('L', c) for c in 'AbZz'] + [('B', None)] * 3
for k in range(3000):
    seq = [rnd.choice(pool) for _ in range(rnd.randint(1, 16))]
    if typed(seq) != model(seq):
        fail('random %s: %s, model %s' % (seq, typed(seq), model(seq)))
print('   3,000 random sequences against the model')
# nothing but buffer[pos-1], $6B, $7E:4014[$6B], $54 and the PC
region = mem.regions[[r[0] for r in mem.regions].index(WR)][2]
for k in range(600):
    seq = [rnd.choice(pool) for _ in range(rnd.randint(0, 9))]
    typed(seq)
    kind, ch = rnd.choice(pool[:-3])
    row, col = where(kind, ch)
    s8(0x59, col); s8(0x5A, row)
    pos = b8(0x6A)
    s8(0x6B, pos)
    setbuf(pos, cell(cpu, mem, row, col)[1])
    before = bytes(region)
    mem.write(CPUS + 0x34, 2, 0xC310)
    dispatch(0xC0C310)
    after = bytes(region)
    changed = {a for a in range(len(before)) if before[a] != after[a]}
    allowed = {0x4000 + 2 * (pos - 1), 0x4001 + 2 * (pos - 1), 0x6B, 0x4014 + pos - 1, 0x54} if pos else set()
    if not changed <= allowed:
        fail('wrote %s' % ['%04X' % a for a in sorted(changed - allowed)])
    if changed and mem.read(CPUS + 0x34, 2) != 0xC333:
        fail('changed WRAM without going to C333')
print('   writes only what C3E4 would (600 presses)')
for pc in (0xC0A00B, 0xC0C30F, 0xC0C311, 0xC0C333, 0xC0D000, 0xC0A00A):
    reset()
    before = bytes(region)
    stop = dispatch(pc)
    want = 0x41DD7E if pc == 0xC0A00B else 0x41DDE8
    if stop != want or bytes(region) != before:
        fail('PC %06X -> %08X' % (pc, stop))
print('   other PCs: C0A00B -> 0041DD7E (as before), the rest -> 0041DDE8 untouched')

# --- 4. the defaults ----------------------------------------------------------------------------------------------------
print('4. the intro name, the default for [NAME], the grey name, the grid font')
for lang, want in ((5, [code(c) for c in NAME] + [0x853F] * (5 - len(NAME))), (0, [0x8572, 0x8584, 0x8591, 0x8586, 0x8584])):
    set_lang(mem, lang)
    reset()
    fresh(cpu)
    cpu.r[0], cpu.r[3] = OBJ, OBJ
    cpu.eip = 0x41DCE8
    stop = cpu.run({0x41DDE8})
    got = [buf(k) for k in range(6)]
    col0 = b8(0x59)
    others = [b8(k) for k in range(0x100) if k not in (0x59, 0x6A, 0x6B)]
    ok = (got == want + [0xFFFF] and stop == 0x41DDE8 and col0 == (FIRST if lang == 5 else 0) and not any(others)
          and cpu.r[3] == OBJ and cpu.r[4] == STK + 0x8000)
    print('   language %d: %s %s, the cursor starts on column %d' % (
        lang, ' '.join('%04X' % v for v in got), ''.join(chr(decode(cpu, v)) for v in got[:5]), col0), 'ok' if ok else 'WRONG')
    if not ok:
        fail('intro %d: stop %08X $59 %d, other direct-page bytes %s' % (lang, stop, col0, any(others)))
for lang in (5, 0, 1, 4):
    set_lang(mem, lang)
    for at in (0x41F9B4, 0x41FA81):
        fresh(cpu)
        cpu.eip = at
        cpu.run({at + 5})
        p, n = mem.read(cpu.r[4], 4), mem.read(cpu.r[4] + 4, 4)
        s = mem.bytes(p, n).decode('utf-8')
        want = (NAME, len(NAME.encode('utf-8'))) if lang == 5 else ('Serge', 5)
        if (s, n) != want or cpu.r[4] != STK + 0x8000 - 8:
            fail('[NAME] %X lang %d: %r %d' % (at, lang, s, n))
    fresh(cpu)
    cpu.eip = 0x423C5E
    stop = cpu.run({0x423C6E, 0x423C70})
    grey = mem.bytes(mem.read(cpu.r[4], 4), 2 * mem.read(cpu.r[4] + 4, 4)).decode('utf-16-le') if stop == 0x423C6E else None
    if (lang == 5) != (stop == 0x423C6E) or (lang == 5 and grey != NAME):
        fail('grey name lang %d: %08X %r' % (lang, stop, grey))
    fresh(cpu)
    cpu.r[3] = 0x12340000
    cpu.eip = 0x41CD27
    cpu.run({0x41CD2C})
    w = mem.read(cpu.r[4], 4)
    if w != (lay['fontw'] if lang == 5 else 0x19) or cpu.r[1] != 0x12340000 + 0x12F8 or cpu.r[4] != STK + 0x8000 - 4:
        fail('font width lang %d: %d' % (lang, w))
    print('   language %d: [NAME] default %r, grey name %r, grid font width %d' % (lang, NAME if lang == 5 else 'Serge', grey, w))


# --- 5. [NAME] in the dialogue ----------------------------------------------------------------------------------------
def hero_name(mem, cpu, codes, lang):
    """0041F8D0 (from 0041F8F7, after its SEH prologue, to its epilogue 0041FB1C) with the name the ROM's confirm
    (C0BF83..BFA1: $0950..$095F = FF, then the name buffer byte for byte) left at $7E:0950"""
    set_lang(mem, lang)
    for k in range(16):
        mem.write(WR + 0x950 + k, 1, 0xFF)
    for k, c in enumerate(codes):
        mem.write(WR + 0x950 + 2 * k, 2, c)
    ebp, out = STK + 0x8000, STK + 0x9000
    for k in range(32):
        mem.write(out + k, 1, 0xCC)
    cpu.r = [0x11111111 * (k + 1) & 0xFFFFFFFF for k in range(8)]
    cpu.r[5], cpu.r[4], cpu.r[1] = ebp, ebp - 0x58, XOBJ
    mem.write(ebp + 8, 4, out)
    cpu.eip = 0x41F8F7
    try:
        stop = cpu.run({0x41FB1C})
    except Fault as e:
        return 'fault: %s' % e
    if stop != 0x41FB1C or cpu.r[6] != out:
        return 'stopped at %08X' % stop
    size, cap = mem.read(out + 0x10, 4), mem.read(out + 0x14, 4)
    p = out if cap < 8 else mem.read(out, 4)
    return ''.join(chr(mem.read(p + 2 * k, 2)) for k in range(size))


print('5. [NAME] in the dialogue (0041F8D0 with the confirmed name at $7E:0950)')
for nm in ('강', '세르준', '강아지', '힣', '가가가가가가강', 'ㄱㄱㄱㄱㄱㄱ가', 'ㅏ가'):
    got = hero_name(new_mem, new, [code(c) for c in nm], 5)
    print('   %-8s -> %r %s' % (nm, got, 'ok' if got == nm else 'WRONG'))
    if got != nm:
        fail('[NAME] %s -> %r' % (nm, got))
serge = [0x8572, 0x8584, 0x8591, 0x8586, 0x8584]
for mem_, cpu_, what in ((old_mem, old, 'the original exe'), (new_mem, new, 'this exe')):
    got = hero_name(mem_, cpu_, serge, 0)
    if got != 'Serge':
        fail('[NAME] %s, language 0, "Serge" -> %r' % (what, got))
print('   the original exe and this one, language 0, "Serge" -> "Serge" (the check itself)')


# --- 6. fonts and text ------------------------------------------------------------------------------------------------
def cmap(path):
    b = open(path, 'rb').read()
    t = {}
    for k in range(struct.unpack('>H', b[4:6])[0]):
        tag, cs, off, ln = struct.unpack('>4sIII', b[12 + 16 * k:28 + 16 * k])
        t[tag] = b[off:off + ln]
    cm = t[b'cmap']
    m = set()
    for k in range(struct.unpack('>H', cm[2:4])[0]):
        pid, eid, off = struct.unpack('>HHI', cm[4 + 8 * k:12 + 8 * k])
        if struct.unpack('>H', cm[off:off + 2])[0] != 4:
            continue
        segx2 = struct.unpack('>H', cm[off + 6:off + 8])[0]
        ends = off + 14; starts = ends + segx2 + 2; deltas = starts + segx2; ros = deltas + segx2
        for s in range(segx2 // 2):
            e, st = struct.unpack('>H', cm[ends + 2 * s:ends + 2 * s + 2])[0], struct.unpack('>H', cm[starts + 2 * s:starts + 2 * s + 2])[0]
            d_ = struct.unpack('>h', cm[deltas + 2 * s:deltas + 2 * s + 2])[0]
            ro = struct.unpack('>H', cm[ros + 2 * s:ros + 2 * s + 2])[0]
            for c in range(st, min(e, 0xFFFE) + 1):
                if ro == 0:
                    g = (c + d_) & 0xFFFF
                else:
                    p = ros + 2 * s + ro + 2 * (c - st)
                    g = struct.unpack('>H', cm[p:p + 2])[0]
                    g = (g + d_) & 0xFFFF if g else 0
                if g:
                    m.add(c)
    return m


print('6. fonts and translate.txt')
need = sorted(set(spec['name_chars'] + 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz') - {' '})
for f in ('ENFONT', 'ENFONTI', 'ENFONTN'):
    m = cmap(os.path.join(OUT, 'fonts', f + '.ttf'))
    miss = [c for c in need if ord(c) not in m]
    print('   %-7s %d Hangul syllables; of the %d the name entry needs, missing: %s'
          % (f, sum(1 for c in m if 0xAC00 <= c <= 0xD7A3), len(need), ''.join(miss[:30]) or 'none'))
    if miss:
        fail('%s misses %d' % (f, len(miss)))
raw = zipfile.ZipFile(os.path.join(OUT, 'radicaldreamers.dat')).read('translate.txt')
rows = list(csv.reader(io.StringIO(raw.decode('utf-16'), newline=''), delimiter='\t', quotechar='"'))
col, en = rows[0].index(conf.get('column', 'JP')), rows[0].index('EN')
names = sum(r[col].count('[NAME]') for r in rows[1:])
print('   the Korean column keeps [NAME] %d times (English: %d)' % (names, sum(r[en].count('[NAME]') for r in rows[1:])))
if not names:
    fail('no [NAME] left in the Korean column: tools/rd_kr.json "hero" replaces it, so the name typed never shows')
print('problems: %d' % bad)
sys.exit(1 if bad else 0)
