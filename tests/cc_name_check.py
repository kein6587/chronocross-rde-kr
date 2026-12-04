# -*- coding: utf-8 -*-
"""The Hangul name entry of the official CHRONOCROSS.exe (tools/cc_exe_patch.py) in build/cc, by running the exe's own
machine code in tests/x86emu.py: no game and no window.

  python -I tests/cc_name_check.py [--exe <patched exe>] [--spec <cc_exe_patch.json>] [--oc <opencross_patch.json>]
                                   [--font <a Korean font.dat>]

Defaults: build/cc/CHRONOCROSS.exe and build/cc/cc_exe_patch.json; --oc and --font take the package's
opencross_patch.json and build/font.dat when they are there. Needs backup/CHRONOCROSS.exe (the original). A problem
ends with exit code 1.
1. 00420C17, a cell of type 20h (cell index -> game-font code -> the table's UTF-16 unit), for indices 0..0x1FF in the
   original and the patched exe: indices 0x0B..0x124 reach the table read (00420C9A), the others leave at 00420EF4; the
   original reads the table entry of the code the index stands for; in the patched exe exactly the 161 cells of the two
   kana pages change, each to its syllable of oc_exe_patch.grid_glyphs, and their originals are kana
2. the screen's words: the Korean in place of the Japanese, NUL padded
3. the patched exe is the original plus the spec's edits and nothing else, the edits are exactly the table entries and
   the words, and the hashes are the spec's
4. (--oc) the same codes and syllables as OpenCross's spec; (--font) the JP fonts (kb, kt, ik) hold every syllable and
   every character of the words
"""
import argparse, hashlib, json, os, struct, sys, zipfile

sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))     # -I leaves the script's folder out
from x86emu import CPU, Mem, load_pe, Fault                        # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import cc_exe_patch, oc_exe_patch                                  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument('--exe', default=os.path.join(ROOT, 'build', 'cc', 'CHRONOCROSS.exe'))
ap.add_argument('--spec', default=os.path.join(ROOT, 'build', 'cc', 'cc_exe_patch.json'))
ap.add_argument('--oc', default=os.path.join(ROOT, 'dist', 'ChronoCrossKorean', 'payload', 'opencross_patch.json'))
ap.add_argument('--font', default=os.path.join(ROOT, 'build', 'font.dat'))
args = ap.parse_args()
ORIG = cc_exe_patch.ORIG
for p in (ORIG, args.exe, args.spec):
    if not os.path.exists(p):
        sys.exit('%s is missing: run tools\\cc_exe_patch.py first' % p)
bad = 0


def fail(msg):
    global bad
    bad += 1
    if bad <= 40:
        print('  PROBLEM:', msg)


CELL, READ, OUT_OF_RANGE, OTHER_TYPE = 0x420C17, 0x420C9A, 0x420EF4, 0x420E2B
STK = 0x7FF00000


def machine(path):
    mem = Mem()
    load_pe(path, mem)
    mem.add(STK, bytearray(0x10000))
    return CPU(mem)


def cell(cpu, index):
    """(where it stopped, ax) for a type-20h cell of this index"""
    cpu.r = [0x11111111 * (k + 1) & 0xFFFFFFFF for k in range(8)]
    cpu.r[1], cpu.r[6] = 0x20, index                   # ecx = the cell's type, esi = its index
    cpu.r[4], cpu.r[5] = STK + 0x4000, STK + 0x8000     # esp, ebp (the code writes a few locals)
    cpu.eip = CELL
    stop = cpu.run({READ, OUT_OF_RANGE, OTHER_TYPE}, limit=100)
    return stop, cpu.r[0] & 0xFFFF


def code_of(index):
    """the game-font code of a cell index, as the code at 00420C2E computes it"""
    return index + 0x6B if index + 0x6B < 0x100 else index + 0xF76B


orig_b = open(ORIG, 'rb').read()
new_b = open(args.exe, 'rb').read()
spec = json.load(open(args.spec, encoding='utf-8'))
lo, hi = oc_exe_patch.sections(orig_b)['.rdata']
table = cc_exe_patch.find_table(orig_b, lo, hi)
want = {code: ord(s) for code, s, _, _, _ in oc_exe_patch.grid_glyphs()}

print('1. 00420C17: cell index -> code -> UTF-16 unit, original vs patched')
old_cpu, new_cpu = machine(ORIG), machine(args.exe)
reached = changed = 0
try:
    for index in range(0x200):
        o_stop, o_val = cell(old_cpu, index)
        n_stop, n_val = cell(new_cpu, index)
        inside = 0x0B <= index <= 0x124
        if o_stop != (READ if inside else OUT_OF_RANGE) or n_stop != o_stop:
            fail('index %X: stopped at %X / %X' % (index, o_stop, n_stop))
            continue
        if not inside:
            continue
        reached += 1
        code = code_of(index)
        entry = struct.unpack_from('<H', orig_b, table + cc_exe_patch.table_offset(code))[0]
        if o_val != entry:
            fail('index %X (code %X): the original reads U+%04X, its table entry is U+%04X' % (index, code, o_val, entry))
        if code in want:
            changed += 1
            if not 0x3040 <= o_val < 0x3100:
                fail('code %X: the original is U+%04X, not kana' % (code, o_val))
            if n_val != want[code]:
                fail('code %X: U+%04X, expected %s' % (code, n_val, chr(want[code])))
        elif n_val != o_val:
            fail('code %X: U+%04X became U+%04X' % (code, o_val, n_val))
except Fault as e:
    fail('emulation: %s' % e)
print('  %d cell indices reach the table read; %d of them changed (expected %d), the rest as the original' % (reached, changed, len(want)))
if reached != 0x124 - 0x0B + 1 or changed != len(want):
    fail('%d cells reached, %d changed' % (reached, changed))

print('2. the screen\'s words')
korean = {jp: ko for enc, jp, ko, where in oc_exe_patch.load_table()}
word_bytes = set()
for jp in cc_exe_patch.WORDS:
    old = jp.encode('utf-8') + b'\0'
    hits = oc_exe_patch.find_all(orig_b, lo, hi, old, 1, b'\0')
    if len(hits) != 1:
        fail('%s: %d places in the original' % (jp, len(hits)))
        continue
    at = hits[0]
    new = korean[jp].encode('utf-8')
    if new_b[at:at + len(old)] != new + b'\0' * (len(old) - len(new)):
        fail('%s: the patched exe does not hold %s there' % (jp, korean[jp]))
    word_bytes |= set(range(at, at + len(old)))
    print('  %X  %s -> %s' % (at, jp, korean[jp]))

print('3. the patched exe = the original + the spec\'s edits')
sha = lambda b: hashlib.sha256(b).hexdigest().upper()
made = bytearray(orig_b)
edit_bytes = set()
for at, old, new in spec['edits']:
    at, old, new = int(at, 16), bytes.fromhex(old), bytes.fromhex(new)
    if made[at:at + len(old)] != old or len(old) != len(new):
        fail('edit at %X: the original bytes differ' % at)
    made[at:at + len(new)] = new
    edit_bytes |= set(range(at, at + len(new)))
if bytes(made) != new_b:
    fail('the original plus the edits is not the patched exe')
table_bytes = set()
for code in want:
    table_bytes |= set(range(table + cc_exe_patch.table_offset(code), table + cc_exe_patch.table_offset(code) + 2))
stray = edit_bytes - table_bytes - word_bytes
if stray:
    fail('%d edited bytes outside the table entries and the words (first at %X)' % (len(stray), min(stray)))
if spec['original_sha256'] != sha(orig_b) or spec['patched_sha256'] != sha(new_b):
    fail('the hashes are not the spec\'s')
diff = sum(1 for a, b in zip(orig_b, new_b) if a != b)
print('  %d edits, %d bytes differ from the original (%s), sizes equal: %s' % (
    len(spec['edits']), diff, 'all in the table entries and the words' if not stray else 'NOT all', len(orig_b) == len(new_b)))

print('4. OpenCross\'s spec and the fonts')
if os.path.exists(args.oc):
    oc = json.load(open(args.oc, encoding='utf-8'))
    same = {c: cp for c, cp in oc['glyphs']} == want
    if not same:
        fail('the codes and syllables differ from %s' % args.oc)
    print('  the same 161 codes and syllables as %s: %s' % (os.path.relpath(args.oc, ROOT), same))
else:
    print('  (no %s)' % args.oc)
if os.path.exists(args.font):
    need = {chr(cp) for cp in want.values()} | {ch for jp in cc_exe_patch.WORDS for ch in korean[jp]}
    z = zipfile.ZipFile(args.font)
    for name in sorted(n for n in z.namelist() if n.endswith('.spritefont') and any('_%s_' % f in n for f in ('kb', 'kt', 'ik'))):
        b = z.read(name)
        have = {struct.unpack_from('<I', b, 12 + 32 * k)[0] for k in range(struct.unpack_from('<I', b, 8)[0])}
        lack = sorted(ch for ch in need if ord(ch) not in have)
        if lack:
            fail('%s lacks %d: %s' % (name, len(lack), ''.join(lack[:20])))
    print('  %s: the kb / kt / ik fonts checked for %d characters' % (args.font, len(need)))
else:
    print('  (no %s: pass --font <a Korean font.dat>)' % args.font)

print('problems: %d' % bad)
sys.exit(1 if bad else 0)
