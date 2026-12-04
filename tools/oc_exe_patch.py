# -*- coding: utf-8 -*-
"""Korean for the Japanese UI words compiled into opencross.exe -> build/opencross/opencross.exe

OpenCross keeps some UI words in its code, one table per language (en fr it de es jp), so its Japanese slot shows them in
Japanese whatever lang.dat says: the main menu list, Use/Allocate, the title's vibration page, name entry, the retry
prompt, the OpenCross menu pages (Chronicle, Extras, Achievements, options, presets), the dialogue log window, battle
commands. text/oc_exe_strings.tsv lists them (`u8` = UTF-8 `char*` literal, `u32` = UTF-32 `U""` literal) with Korean
that fits in the same bytes; every NUL-terminated occurrence in .rdata is overwritten and NUL-padded. ']' is the Korean
word space (a narrow blank glyph in our fonts, as in lang.dat).
Words OpenCross looks up in cmnmes.txt (cm(), xlat(), stat labels, status plates) are translated there instead
(tools/ui_overrides.py), so they survive OpenCross updates.

The installer (installer/installer.ps1) does the same on the player's own opencross.exe from the spec this script writes
(build/opencross/opencross_patch.json: the strings and the name-entry glyph codes), so no OpenCross binary is shipped and
a newer OpenCross with the same words is patched too. This script patches backup/opencross.exe (the original v0.8.2) to
check the table and records the expected result's SHA-256 in the spec.

  python -I tools/oc_exe_patch.py      -> build/opencross/opencross.exe + build/opencross/opencross_patch.json

tools/oc_exe_patch.ps1 (no Python) now writes the spec the package ships: these Japanese words plus the settings
window's English (text/oc_ui_*.tsv) and its Hangul font, checked against OpenCross v0.8.3. It takes the name entry
table from the spec this script wrote, so run this one first only when NAME_SYLLABLES / GRID_EXTRA change.
"""
import hashlib, json, os, shutil, struct, sys, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME = r'C:\Program Files (x86)\Steam\steamapps\common\CHRONO CROSS  THE RADICAL DREAMERS EDITION'
ORIG = os.path.join(ROOT, 'backup', 'opencross.exe')
OUT = os.path.join(ROOT, 'build', 'opencross', 'opencross.exe')
SPEC = os.path.join(ROOT, 'build', 'opencross', 'opencross_patch.json')
TABLE = os.path.join(ROOT, 'text', 'oc_exe_strings.tsv')


def sha(b):
    return hashlib.sha256(b).hexdigest()


def sections(data):
    pe = struct.unpack_from('<I', data, 0x3C)[0]
    assert data[pe:pe + 4] == b'PE\0\0'
    n = struct.unpack_from('<H', data, pe + 6)[0]
    opt = struct.unpack_from('<H', data, pe + 20)[0]
    out = {}
    for i in range(n):
        s = pe + 24 + opt + 40 * i
        name = data[s:s + 8].rstrip(b'\0').decode('ascii', 'replace')
        size, ptr = struct.unpack_from('<II', data, s + 16)
        out[name] = (ptr, ptr + size)
    return out


def load_table():
    rows = []
    for n, line in enumerate(open(TABLE, encoding='utf-8')):
        if n == 0 or not line.strip():
            continue
        enc, jp, ko, where = (line.rstrip('\n').split('\t') + [''])[:4]
        jp, ko = jp.replace('\\n', '\n'), ko.replace('\\n', '\n')
        rows.append((enc, jp, ko, where))
    return rows


def find_all(data, lo, hi, pat, step, before):
    """offsets in [lo, hi) of `pat` (with its terminator) that start on a `step` boundary right after `before` (the end of
    another string). A UTF-32 literal may also follow an ASCII string's tail (`}` NUL + padding share its last dword):
    when the text occurs once, a NUL byte right before it is enough."""
    loose, strict = [], []
    i = data.find(pat, lo, hi)
    while i >= 0:
        if i % step == 0 and data[i - 1] == 0:
            loose.append(i)
            if data[i - len(before):i] == before:
                strict.append(i)
        i = data.find(pat, i + 1, hi)
    return loose if len(loose) == 1 else strict


# ---------------------------------------------------------------- Hangul name entry
# The JP name entry's two kana pages are built from PS1 glyph codes through the compiled table kJpGlyphChars
# ({u16 code, u32 code point}, src/import/text_tables.inc): pointing those codes at Hangul syllables gives two Hangul pages,
# and the save's name record encodes the typed syllables with the same codes (OpenCross also keeps the name as UTF-8 in
# ext_save.dat). In HD art the table is otherwise only used to count characters of the disc's message lines.
# Every syllable of the default names (sysmes 0x0100xx) is on a page; page 1 = initials ㄱ..ㅅ, page 2 = ㅇ..ㅎ.
NAME_SYLLABLES = '가개갸건글나네다댄델도드디라란래량러레렌루르리마멜미뱅버베별부섯세셀슈스슬시아알야에오요용우의이자조종주즐질차츠치카코쿠크키토티파팔포프피하'
GRID_EXTRA = ('강경고공구근기길김남노누니단대동두로린만명모무문민바박배보비사산상서석선설성소송수순신'
              '안애양어연영예옥완운원유윤은인일장재전정제준중지진찬채천철초태한해현호홍화효후훈희케타테투트헤히')
KANA_TABLE_HEAD = bytes.fromhex('2000000020000000' '2100000028000000' '2200000029000000' '230000002D000000')


def grid_cells(right_count):
    """(row, col) of each code of a kana page in code order: left block (46 codes), then right block (`right_count`)"""
    left = [(r, c) for r in range(7) for c in range(5)] + [(7, 0), (7, 2), (7, 4)] + [(8, c) for c in range(5)] + \
           [(9, 0), (9, 2), (9, 4)]
    right = [(r, 5 + c) for r in range(7) for c in range(5)][:right_count]
    return left + right


def grid_glyphs():
    """[(code, syllable, page name, row, col)]: each kana page cell's new character, pages filled in reading order"""
    syl = sorted(set(NAME_SYLLABLES) | set(GRID_EXTRA))
    pages = [[s for s in syl if (ord(s) - 0xAC00) // 588 <= 10], [s for s in syl if (ord(s) - 0xAC00) // 588 > 10]]
    out = []
    for (name, left0, right0, right_count), page in zip((('katakana', 0xF81A, 0xF848, 35), ('hiragana', 0x76, 0xA4, 34)), pages):
        codes = [left0 + k for k in range(46)] + [right0 + k for k in range(right_count)]
        cells = grid_cells(right_count)
        order = sorted(range(len(codes)), key=lambda k: cells[k])     # reading order: row by row across both blocks
        if len(page) > len(order):
            raise SystemExit('%s page: %d syllables for %d cells' % (name, len(page), len(order)))
        out += [(codes[k], s, name, cells[k][0], cells[k][1]) for s, k in zip(page, order)]
    return out


def glyph_table(data, lo, hi):
    """kJpGlyphChars: {code: file offset of its entry}"""
    t = data.find(KANA_TABLE_HEAD, lo, hi)
    if t < 0:
        raise SystemExit('kJpGlyphChars not found')
    entries = {}
    i = t
    while i + 8 <= hi:
        key, pad, cp = struct.unpack_from('<HHI', data, i)
        if pad or cp > 0x10FFFF or (entries and key <= max(entries)):
            break
        entries[key] = i
        i += 8
    return t, entries


def grid_remap(data, lo, hi):
    t, entries = glyph_table(data, lo, hi)
    grids = {}
    for code, s, name, row, col in grid_glyphs():
        if code not in entries:
            raise SystemExit('code %X of the %s page is not in kJpGlyphChars' % (code, name))
        struct.pack_into('<I', data, entries[code] + 4, ord(s))
        grids.setdefault(name, [['　'] * 10 for _ in range(10)])[row][col] = s
    print('  name entry: %d table entries at 0x%X, %d cells' % (len(entries), t, len(grid_glyphs())))
    os.makedirs(os.path.join(ROOT, 'build', 'report'), exist_ok=True)
    with open(os.path.join(ROOT, 'build', 'report', 'oc_name_grid.txt'), 'w', encoding='utf-8') as f:
        f.write('\n\n'.join('%s page:\n' % n + '\n'.join(''.join(r) for r in g) for n, g in grids.items()) + '\n')
    return {s for _, s, _, _, _ in grid_glyphs()}


def font_check(text_chars):
    """characters of the Korean strings missing from the large kb/kt/ik fonts of build/font.dat"""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from cc_font import SpriteFont
    z = zipfile.ZipFile(os.path.join(ROOT, 'build', 'font.dat'))
    missing = {}
    for name in ('large_font_kb_70', 'large_font_kt_70', 'large_font_ik_70'):
        have = SpriteFont(z.read(name + '.spritefont')).chars()
        lack = sorted(c for c in text_chars if ord(c) not in have and ord(c) >= 0x80)   # ASCII comes from the originals
        if lack:
            missing[name] = ''.join(lack)
    return missing


def patch():
    data = bytearray(open(ORIG, 'rb').read())
    print('original %s  sha256 %s' % (ORIG, sha(data)[:16]))
    secs = sections(data)
    lo, hi = secs['.rdata']
    total, bad = 0, []
    chars = set()
    for enc, jp, ko, where in load_table():
        if enc == 'u8':
            old, new, step, before = jp.encode('utf-8') + b'\0', ko.encode('utf-8'), 1, b'\0'
        else:
            old, new, step, before = jp.encode('utf-32-le') + b'\0' * 4, ko.encode('utf-32-le'), 4, b'\0' * 4
        if len(new) > len(old) - len(before):
            bad.append('too long: %r -> %r (%d > %d bytes)' % (jp, ko, len(new), len(old) - len(before)))
            continue
        hits = find_all(data, lo, hi, old, step, before)
        if not hits:
            bad.append('not found: %s %r (%s)' % (enc, jp, where))
            continue
        for i in hits:
            data[i:i + len(old)] = new + b'\0' * (len(old) - len(new))
        total += len(hits)
        chars |= set(ko)
        print('  %-3s %d x  %s -> %s' % (enc, len(hits), jp.replace('\n', '/'), ko.replace('\n', '/')))
    for b in bad:
        print('!!', b)
    chars |= grid_remap(data, lo, hi)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'wb') as f:
        f.write(data)
    print('%d occurrences patched -> %s  sha256 %s' % (total, OUT, sha(data)[:16]))
    miss = font_check(chars)
    for k, v in miss.items():
        print('!! glyphs missing in %s: %s' % (k, v))
    return not bad, bytes(data)


def write_spec(original, patched):
    """the installer's input: the string table and the glyph-table edits, plus the hashes of v0.8.2 before and after"""
    spec = {
        'version': 1,
        'opencross_original_sha256': sha(original).upper(),
        'opencross_patched_sha256': sha(patched).upper(),
        'strings': [[enc, jp, ko] for enc, jp, ko, _ in load_table()],
        'glyph_table_head': KANA_TABLE_HEAD.hex(),
        'glyphs': [[code, ord(s)] for code, s, _, _, _ in grid_glyphs()],
    }
    with open(SPEC, 'w', encoding='utf-8') as f:
        json.dump(spec, f, ensure_ascii=False, indent=0)
    print('spec ->', SPEC)


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    if not os.path.exists(ORIG):
        # the first run keeps the game's exe as the original, but only when it still holds the Japanese words
        game_exe = os.path.join(GAME, 'opencross.exe')
        b = open(game_exe, 'rb').read()
        if 'ステータス'.encode('utf-8') + b'\0' not in b:
            raise SystemExit('no original: %s is missing and the game exe is already patched' % ORIG)
        shutil.copy2(game_exe, ORIG)
        print('kept the original:', ORIG)
    ok, patched = patch()
    if not ok:
        raise SystemExit('the string table needs fixing (see !! lines)')
    write_spec(open(ORIG, 'rb').read(), patched)


if __name__ == '__main__':
    main()
