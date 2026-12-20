"""What a new OpenCross release changes for the Korean patch, before tools\\oc_exe_patch.ps1 builds the spec again.

OpenCross (sp-hy/OpenCross) keeps its words as string literals in opencross.exe's .rdata. The patch translates the ones
its tables list: text\\oc_exe_strings.tsv (Japanese words of the in-game menus) and text\\oc_ui_*.tsv (the settings
window's English; a text ending in U+2026 is a prefix). For a new release this finds what the tables do not cover yet,
and it checks a spec built again:

  python -I tools\\oc_new_strings.py fetch <old tag> <new tag>
      GitHub's diff of the sources between two release tags -> build\\opencross\\compare_<old>_<new>.json
  python -I tools\\oc_new_strings.py new <old exe> <new exe> [--compare <json>] [--all] [--show <id>,<id>...]
      the strings the new exe has and the old one has not, by the source file they come from (--compare), each with
      the table row that covers it and how often the new code has the literal (a text that is also a name, an ini key
      or an icon key stays English: equal literals are one string in the exe); then the rows whose string the new exe
      has no more (OpenCross reworded or dropped it: the spec keeps those for older releases), prefix rows that match
      more than one string of the new exe, and texts the patch already translates that the new code uses again
  python -I tools\\oc_new_strings.py hunks <compare json> <part of a file name> [--context] [--grep <re>]
                                       [--show-re <re>] [--max <lines>]
      the added lines of the matching files' diff (--context: every line of it)
  python -I tools\\oc_new_strings.py sites <spec json> <exe> [<exe>...]
      the section and function (.pdata) each byte edit of the spec lands in, per exe, and whether the functions of two
      exes are the same code (equal size; bytes differing only in short runs: call and RIP-relative operands that
      moved with the code)
  python -I tools\\oc_new_strings.py cmp <original exe> <exe A> <exe B>
      where two patched builds of one original differ: the strings of .rdata, and byte runs elsewhere (A may be the
      original itself: then everything B changes)

The strings are found as the installer finds them (installer\\installer.ps1, Find-OcString): UTF-8 right after a NUL,
or on a 16-byte boundary after bytes that are no text (a control character, or no UTF-8); UTF-32 (U"...", only those
with kana, kanji or Hangul) after a NUL code unit. So a string the old exe has where that cannot find it (right after
data, off a 16-byte boundary) counts as new, and most short "strings" with no source line are bytes of data.
The output is ASCII: any other run of characters prints as <n> (its length), so no Japanese word (and no text of the
game) shows, except what --show names (new) or --show-re matches (hunks).
"""
import bisect
import json
import os
import re
import struct
import sys
import unicodedata
import urllib.error
import urllib.request
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = 'sp-hy/OpenCross'
ELLIPSIS = '\u2026'
NON_ASCII = re.compile(r'[^\x00-\x7f]+')
LIT = re.compile(r'(u8|U|u|L)?"((?:[^"\\]|\\.)*)"')
LIT_RUN = re.compile(r'(?:(?:u8|U|u|L)?"(?:[^"\\]|\\.)*"\s*)+')
ESCAPES = {'n': '\n', 't': '\t', 'r': '\r', '0': '\0'}
WORDY = 8          # unplaced ASCII strings with a blank and this many characters are listed (they read like messages)


def mask(s):
    """Every run of non-ASCII characters as <its length>."""
    return NON_ASCII.sub(lambda m: '<%d>' % len(m.group(0)), s)


def clip(s, width):
    return s if len(s) <= width else s[:width - 3] + '...'


def show(s, full=False, width=200):
    """A string for the output: quoted, control characters escaped, non-ASCII masked unless full, clipped."""
    return clip(repr(s if full else mask(s)), width)


def code(line, full=False, width=200):
    """A source line for the output: non-ASCII masked unless full, tabs as blanks, clipped."""
    return clip((line if full else mask(line)).replace('\t', '    '), width)


def unescape(s):
    """The text of a C++ string literal's body (the escapes OpenCross's literals use)."""
    return re.sub(r'\\(.)', lambda m: ESCAPES.get(m.group(1), m.group(1)), s)


def literals(line):
    """The string literals of a source line as (enc, text): U"" is UTF-32, u"" and L"" UTF-16 (the patch has none)."""
    kinds = {'U': 'u32', 'u': 'u16', 'L': 'u16'}
    return [(kinds.get(m.group(1), 'u8'), unescape(m.group(2))) for m in LIT.finditer(line)]


def printable(t):
    return all(c.isprintable() or c in '\n\t' or unicodedata.category(c) == 'Zs' for c in t)


def text_of(raw):
    """raw as printable UTF-8 text, or None."""
    try:
        t = raw.decode('utf-8')
    except UnicodeDecodeError:
        return None
    return t if printable(t) else None


def parse(argv, flags=(), values=()):
    opts = {f: False for f in flags}
    args = []
    i = 0
    while i < len(argv):
        a = argv[i]
        if a in flags:
            opts[a] = True
        elif a in values:
            if i + 1 >= len(argv):
                raise SystemExit('%s needs a value' % a)
            opts[a] = argv[i + 1]
            i += 1
        elif a.startswith('--'):
            raise SystemExit('unknown option ' + a)
        else:
            args.append(a)
        i += 1
    return opts, args


class PE:
    """A PE32+ file: its sections, its functions (.pdata) and its file version."""

    def __init__(self, path):
        self.path = path
        self.b = b = open(path, 'rb').read()
        pe = struct.unpack_from('<I', b, 0x3C)[0]
        if b[pe:pe + 4] != b'PE\0\0':
            raise SystemExit('not a PE file: ' + path)
        n = struct.unpack_from('<H', b, pe + 6)[0]
        opt_size = struct.unpack_from('<H', b, pe + 20)[0]
        opt = pe + 24
        dirs = opt + (112 if struct.unpack_from('<H', b, opt)[0] == 0x20B else 96)
        self.sections = []
        for i in range(n):
            s = opt + opt_size + 40 * i
            name = b[s:s + 8].rstrip(b'\0').decode('ascii', 'replace')
            vsize, va, rsize, rptr = struct.unpack_from('<IIII', b, s + 8)
            self.sections.append((name, va, vsize, rptr, rsize))
        exc_rva, exc_size = struct.unpack_from('<II', b, dirs + 3 * 8)
        self.funcs = []
        if exc_rva:
            off = self.rva2off(exc_rva)
            for k in range(exc_size // 12):
                beg, end, _ = struct.unpack_from('<III', b, off + 12 * k)
                if beg:
                    self.funcs.append((beg, end))
        self.funcs.sort()
        self.ends = [e for _, e in self.funcs]
        # VS_FIXEDFILEINFO: signature, struct version, file version MS, LS
        v = b.find(b'\xbd\x04\xef\xfe')
        if v >= 0:
            ms, ls = struct.unpack_from('<II', b, v + 8)
            parts = [ms >> 16, ms & 0xFFFF, ls >> 16, ls & 0xFFFF]
            while len(parts) > 3 and parts[-1] == 0:
                parts.pop()
            self.version = 'v' + '.'.join(map(str, parts))
        else:
            self.version = os.path.basename(path)

    def rva2off(self, rva):
        for name, va, vsize, rptr, rsize in self.sections:
            if va <= rva < va + max(vsize, rsize):
                return rva - va + rptr
        raise ValueError('RVA 0x%X is in no section' % rva)

    def off2rva(self, off):
        for name, va, vsize, rptr, rsize in self.sections:
            if rptr <= off < rptr + rsize:
                return off - rptr + va, name
        return None, None

    def section(self, want):
        for name, va, vsize, rptr, rsize in self.sections:
            if name == want:
                return rptr, rptr + rsize
        raise SystemExit('%s has no %s section' % (self.path, want))

    def func_at(self, rva):
        k = bisect.bisect_right(self.ends, rva)
        if k < len(self.funcs) and self.funcs[k][0] <= rva < self.funcs[k][1]:
            return self.funcs[k]
        return None


def not_text(b, s, i):
    """The installer's Test-NotText: the bytes from s (right after a NUL) to i hold a control character or are no
    UTF-8, so a string may start at i (256 bytes or more without a NUL count as text)."""
    if i - s >= 256:
        return False
    seg = b[s:i]
    if any((c < 0x20 and c not in (9, 10, 13)) or c == 0x7F for c in seg):
        return True
    try:
        seg.decode('utf-8')
    except UnicodeDecodeError:
        return True
    return False


def u8_strings(pe):
    """{file offset: text}: .rdata's UTF-8 strings of two characters or more (or any non-ASCII one)."""
    b = pe.b
    lo, hi = pe.section('.rdata')
    out = {}
    i = lo
    while i < hi:
        j = b.find(b'\0', i, hi)
        if j < 0:
            break
        if j > i:
            start, t = i, text_of(b[i:j])
            if t is None:
                start = None
                k = -(-i // 16) * 16
                while k < j:
                    t = text_of(b[k:j])
                    if t is not None and not_text(b, i, k):
                        start = k
                        break
                    k += 16
            if start is not None and (len(t) >= 2 or not t.isascii()):
                out[start] = t
        i = j + 1
    return out


def u32_strings(pe):
    """{file offset: text}: .rdata's UTF-32 literals with kana, kanji or Hangul (4-aligned, after a NUL code unit)."""
    b = pe.b
    lo, hi = pe.section('.rdata')
    out = {}
    k = (lo + 3) // 4 * 4 + 4
    while k + 4 <= hi:
        if b[k - 4:k] == b'\0\0\0\0' and b[k:k + 4] != b'\0\0\0\0':
            e = k
            while e + 4 <= hi and b[e:e + 4] != b'\0\0\0\0':
                e += 4
            try:
                t = b[k:e].decode('utf-32-le')
            except UnicodeDecodeError:
                t = None
            if t and printable(t) and any(ord(c) >= 0x3000 for c in t):
                out[k] = t
                k = e + 4
                continue
        k += 4
    return out


def read_tables():
    """The tables' rows: (enc, text, file:line, prefix?). oc_ui rows without Korean are skipped (the build does)."""
    rows = []

    def lines(name):
        with open(os.path.join(ROOT, 'text', name), encoding='utf-8-sig') as f:
            all_lines = f.read().replace('\r\n', '\n').replace('\r', '\n').split('\n')
        for n, line in enumerate(all_lines, 1):
            if n > 1 and line.strip():
                yield n, line.split('\t') + ['', '', '', '']

    for n, f in lines('oc_exe_strings.tsv'):
        rows.append((f[0], f[1].replace('\\n', '\n'), 'oc_exe_strings.tsv:%d' % n, False))
    for name in sorted(os.listdir(os.path.join(ROOT, 'text'))):
        if name.startswith('oc_ui_') and name.endswith('.tsv'):
            for n, f in lines(name):
                if f[1]:
                    text = f[0].replace('\\n', '\n')
                    rows.append(('u8', text, '%s:%d' % (name, n), text.endswith(ELLIPSIS)))
    return rows


class Cover:
    """Which table row covers a string."""

    def __init__(self, rows):
        self.exact = {}
        self.prefixes = []
        for enc, text, at, prefix in rows:
            if prefix:
                self.prefixes.append((text[:-1], at))
            else:
                self.exact.setdefault((enc, text), at)

    def row(self, enc, s):
        at = self.exact.get((enc, s))
        if at or enc != 'u8':
            return at
        for p, at in self.prefixes:
            if s.startswith(p):
                return at
        return None


def with_prefix(sorted_texts, p):
    """The texts of a sorted list that start with p."""
    out = []
    k = bisect.bisect_left(sorted_texts, p)
    while k < len(sorted_texts) and sorted_texts[k].startswith(p):
        out.append(sorted_texts[k])
        k += 1
    return out


class Sources:
    """Where a string comes from, from a GitHub compare JSON: the literal on an added line, else a run of adjacent
    literals (C++ joins "a" "b", also across lines) on the new side of a hunk."""

    def __init__(self, path):
        with open(path, encoding='utf-8-sig') as f:
            self.files = json.load(f).get('files', [])
        self.exact = {}                      # (enc, literal) -> (file, source line) of an added line
        self.runs = []                       # (file, source line, joined literals)
        self.count = Counter()               # (enc, literal) -> how often the new side of the diff has it
        self.new_literals = []               # (file, enc, literal): added to a file and not removed from it
        for f in self.files:
            patch = f.get('patch')
            if not patch:
                continue
            name = f['filename']
            side = []
            added, removed = [], set()
            for line in patch.splitlines():
                if line.startswith('@@'):
                    side.append(';')         # a hunk's end ends a run
                    continue
                lits = literals(line)
                if line.startswith('-'):
                    removed.update(lits)
                    continue
                side.append(line[1:])
                self.count.update(lits)
                if line.startswith('+'):
                    for lit in lits:
                        self.exact.setdefault(lit, (name, line[1:].strip()))
                        added.append(lit)
            seen = set()
            for lit in added:
                if lit not in removed and lit not in seen:
                    seen.add(lit)
                    self.new_literals.append((name,) + lit)
            text = '\n'.join(side)
            for r in LIT_RUN.finditer(text):
                joined = ''.join(t for _, t in literals(r.group(0)))
                ls = text.rfind('\n', 0, r.start()) + 1
                le = text.find('\n', r.start())
                self.runs.append((name, text[ls:le if le >= 0 else len(text)].strip(), joined))

    def place(self, enc, s):
        if (enc, s) in self.exact:
            return self.exact[(enc, s)]
        for name, line, joined in self.runs:
            if joined == s:
                return name, line
        if len(s) >= 12:
            for name, line, joined in self.runs:
                if s in joined:
                    return name, line
        return None


def cmd_fetch(argv):
    opts, args = parse(argv)
    if len(args) != 2:
        raise SystemExit('usage: fetch <old tag> <new tag>')
    a, b = args
    url = 'https://api.github.com/repos/%s/compare/%s...%s' % (REPO, a, b)
    req = urllib.request.Request(url, headers={'Accept': 'application/vnd.github+json', 'User-Agent': 'oc-new-strings'})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            data = json.load(r)
    except urllib.error.HTTPError as e:
        raise SystemExit('%s: HTTP %d %s' % (url, e.code, e.reason))
    out = os.path.join(ROOT, 'build', 'opencross', 'compare_%s_%s.json' % (a, b))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False)
    files = data.get('files', [])
    print('%s...%s: %d commits, %d files changed -> %s' % (a, b, data.get('total_commits', 0), len(files), out))
    if len(files) >= 300:
        print('!! GitHub lists 300 files at most: the rest of the diff is missing (strings from it come out unplaced)')
    for f in files:
        if f['filename'].startswith('src/'):
            print('  %-56s %-8s +%-5s -%-5s%s' % (f['filename'], f.get('status'), f.get('additions'),
                                               f.get('deletions'),
                                               '' if f.get('patch') else '  (no patch: too large or binary)'))


def cmd_new(argv):
    opts, args = parse(argv, flags=('--all',), values=('--compare', '--show'))
    if len(args) != 2:
        raise SystemExit('usage: new <old exe> <new exe> [--compare <json>] [--all] [--show <id>,<id>...]')
    old, new = PE(args[0]), PE(args[1])
    rows = read_tables()
    cover = Cover(rows)
    src = Sources(opts['--compare']) if opts.get('--compare') else None
    a8, a32, b8, b32 = u8_strings(old), u32_strings(old), u8_strings(new), u32_strings(new)
    in_old = {('u8', t) for t in a8.values()} | {('u32', t) for t in a32.values()}
    in_new = {('u8', t) for t in b8.values()} | {('u32', t) for t in b32.values()}
    print('%s: %d UTF-8 strings, %d UTF-32 | %s: %d, %d | new in %s: %d, gone: %d'
          % (old.version, len(a8), len(a32), new.version, len(b8), len(b32), new.version,
             len(in_new - in_old), len(in_old - in_new)))

    # the new strings, by source file (in the order of the new exe), each with an id
    fresh, seen = [], set()
    for off, enc, t in sorted([(o, 'u8', t) for o, t in b8.items()] + [(o, 'u32', t) for o, t in b32.items()]):
        if (enc, t) not in in_old and (enc, t) not in seen:
            seen.add((enc, t))
            fresh.append((off, enc, t))
    groups = defaultdict(list)
    for off, enc, t in fresh:
        p = src.place(enc, t) if src else None
        groups[p[0] if p else ''].append([None, off, enc, t, p[1] if p else '', cover.row(enc, t)])
    order = sorted(k for k in groups if k) + ([''] if '' in groups else [])
    ids = {}
    for name in order:
        for item in groups[name]:
            item[0] = 'n%d' % (len(ids) + 1)
            ids[item[0]] = item
    if opts.get('--show'):
        for sid in opts['--show'].split(','):
            if sid not in ids:
                print('%s: no such id' % sid)
                continue
            _, off, enc, t, line, at = ids[sid]
            print('%s %s at 0x%X (%s): %s' % (sid, enc, off, at or 'no table row', show(t, full=True, width=2000)))
        return

    def item_line(item):
        sid, off, enc, t, line, at = item
        uses = src.count.get((enc, t), 0) if src else 0
        ctx = ('   | ' + code(line, width=90)) if line and len(t) <= 40 else ''
        return '  %-5s %-3s %-26s %-3s %s%s' % (sid, enc, at or '-', 'x%d' % uses if uses > 1 else '',
                                               show(t, width=150), ctx)

    def wordy(t):
        return t.isascii() and ' ' in t.strip() and len(t) >= WORDY

    if src:
        print('(xN: the new side of the source diff has the literal N times. If one of them is a name, an ini key or an'
              ' icon key, the text stays English: the patch would rename that too)')
    for name in order:
        items = groups[name]
        title = name or ('no source line found' if src else 'new strings')
        print('== %s: %d new, %d of them in the tables' % (title, len(items), sum(1 for it in items if it[5])))
        if not name and src and not opts['--all']:
            listed = [it for it in items if wordy(it[3])]
            rest = [it for it in items if not wordy(it[3])]
            print('   ASCII ones with a blank and %d+ characters (they read like messages):' % WORDY)
            for item in listed:
                print(item_line(item))
            print('   the other %d (--all lists them), by length (20: 20 or more): %s; non-ASCII: %d'
                  % (len(rest), dict(sorted(Counter(min(len(it[3]), 20) for it in rest).items())),
                     sum(1 for it in rest if not it[3].isascii())))
            continue
        for item in items:
            print(item_line(item))

    print('== table rows whose string %s does not have (it reworded or dropped them; the spec keeps them for %s):'
          % (new.version, old.version))
    old_sorted = sorted(t for e, t in in_old if e == 'u8')
    new_sorted = sorted(t for e, t in in_new if e == 'u8')
    gone = ambiguous = 0
    for enc, text, at, prefix in rows:
        if prefix:
            was, now = with_prefix(old_sorted, text[:-1]), with_prefix(new_sorted, text[:-1])
            if len(now) > 1:
                ambiguous += 1
            if not (was and not now):
                continue
        elif not ((enc, text) in in_old and (enc, text) not in in_new):
            continue
        gone += 1
        print('  %-26s %-3s %s' % (at, enc, show(text, width=150)))
    print('   %d rows' % gone)
    print('== prefix rows that match more than one string of %s (give each a longer prefix):' % new.version)
    for enc, text, at, prefix in rows:
        if prefix:
            now = with_prefix(new_sorted, text[:-1])
            if len(now) > 1:
                print('  %-26s %s: %d strings' % (at, show(text, width=120), len(now)))
    print('   %d rows' % ambiguous)
    if src:
        # MSVC keeps one copy of equal literals: a text the patch already translates that the new code also uses as a
        # name or a key would be renamed with it. (Prefix rows each translate one long help text.)
        print('== texts the patch translated in %s that the new code uses again (as a name, an ini key or an icon key'
              ' the translation would break it: drop that row):' % old.version)
        k = 0
        for name, enc, lit in src.new_literals:
            at = cover.exact.get((enc, lit))
            if at and (enc, lit) in in_old:
                k += 1
                print('  %-26s %-3s %-44s %s' % (at, enc, name, show(lit, width=100)))
        print('   %d literals' % k)


def cmd_hunks(argv):
    opts, args = parse(argv, flags=('--context',), values=('--grep', '--show-re', '--max'))
    if len(args) != 2:
        raise SystemExit('usage: hunks <compare json> <part of a file name> [--context] [--grep <re>] [--show-re <re>]'
                         ' [--max <lines>]')
    with open(args[0], encoding='utf-8-sig') as f:
        files = json.load(f).get('files', [])
    grep = re.compile(opts['--grep']) if opts.get('--grep') else None
    show_re = re.compile(opts['--show-re']) if opts.get('--show-re') else None
    left = int(opts.get('--max') or 400)
    for f in files:
        if args[1] not in f['filename']:
            continue
        patch = f.get('patch') or ''
        heads = ['== %s %s +%s -%s%s' % (f['filename'], f.get('status'), f.get('additions'), f.get('deletions'),
                                        '' if patch else '  (no patch: too large or binary)')]
        if not grep:
            print(heads.pop())
        for n, line in enumerate(patch.splitlines()):
            if line.startswith('@@'):
                heads = heads[:1] if heads and heads[0].startswith('== ') else []
                heads.append(code(line, width=100))
                continue
            if not opts['--context'] and not line.startswith('+'):
                continue
            if grep and not grep.search(line):
                continue
            for head in heads:               # a file's and a hunk's head only above lines that are shown
                print(head)
            heads = []
            full = bool(show_re and show_re.search(line))
            print('%5d %s' % (n, code(line, full=full, width=220)))
            left -= 1
            if left <= 0:
                print('... (--max reached)')
                return


def find_all(b, pat):
    out, i = [], b.find(pat)
    while i >= 0:
        out.append(i)
        i = b.find(pat, i + 1)
    return out


def cmd_sites(argv):
    opts, args = parse(argv)
    if len(args) < 2:
        raise SystemExit('usage: sites <spec json> <exe> [<exe>...]')
    with open(args[0], encoding='utf-8-sig') as f:
        edits = json.load(f).get('bytes') or []
    pes = [PE(p) for p in args[1:]]
    for e in edits:
        old, label, what = bytes.fromhex(e[0]), e[3] if len(e) > 3 else '', e[2] if len(e) > 2 else ''
        print('== %s, %d bytes: %s' % (label, len(old), show(what, width=110)[1:-1]))
        found = []
        for pe in pes:
            hits = find_all(pe.b, old)
            if len(hits) != 1:
                print('  %-8s %d places (the installer makes an edit only where its bytes are found once)'
                      % (pe.version, len(hits)))
                found.append(None)
                continue
            rva, sec = pe.off2rva(hits[0])
            f = pe.func_at(rva) if sec == '.text' else None
            where = 'no function'
            if f:
                where = 'function 0x%X..0x%X (%d bytes) +0x%X' % (f[0], f[1], f[1] - f[0], rva - f[0])
            print('  %-8s file 0x%X, RVA 0x%X, %s, %s' % (pe.version, hits[0], rva, sec, where))
            found.append((pe, f, rva) if f else None)
        for x, y in zip(found, found[1:]):
            if not (x and y):
                continue
            (p, f, r), (q, g, s) = x, y
            a = p.b[p.rva2off(f[0]):p.rva2off(f[0]) + f[1] - f[0]]
            b = q.b[q.rva2off(g[0]):q.rva2off(g[0]) + g[1] - g[0]]
            if len(a) != len(b) or r - f[0] != s - g[0]:
                print('  %s / %s: the functions differ in size or in where the edit sits: not the same code'
                      % (p.version, q.version))
                continue
            runs = []
            for i in range(len(a)):
                if a[i] != b[i]:
                    if runs and i == runs[-1][1] + 1:
                        runs[-1][1] = i
                    else:
                        runs.append([i, i])
            long_runs = [r_ for r_ in runs if r_[1] - r_[0] >= 4]
            print('  %s / %s: same size, same place; %d bytes differ in %d runs%s'
                  % (p.version, q.version, sum(r_[1] - r_[0] + 1 for r_ in runs), len(runs),
                     ', each at most 4 bytes (operands that moved with the code)' if not long_runs else
                     ', %d longer: +%s' % (len(long_runs), ', +'.join('0x%X' % r_[0] for r_ in long_runs[:10]))))


def enclosing(o, i):
    """(start, end, enc) of the .rdata string holding offset i: a UTF-32 literal when the code units around i read as
    one (with kana, kanji or Hangul), else the bytes between NULs."""
    k = i - i % 4
    s = k
    while s >= 4 and o[s - 4:s] != b'\0\0\0\0' and k - s < 4096:
        s -= 4
    e = k
    while e + 4 <= len(o) and o[e:e + 4] != b'\0\0\0\0' and e - k < 4096:
        e += 4
    try:
        t = o[s:e].decode('utf-32-le')
        if e > s and printable(t) and any(ord(c) >= 0x3000 for c in t):
            return s, e, 'u32'
    except UnicodeDecodeError:
        pass
    s, e = o.rfind(b'\0', 0, i) + 1, o.find(b'\0', i)
    if text_of(o[s:e]) is None:              # a string on a 16-byte boundary right after data, as u8_strings finds it
        k = -(-s // 16) * 16
        while k <= i:
            if text_of(o[k:e]) is not None and not_text(o, s, k):
                return k, e, 'u8'
            k += 16
    return s, e, 'u8'


def decode(raw, enc):
    if enc == 'u32':
        raw = raw[:len(raw) // 4 * 4]
        return raw.decode('utf-32-le', 'replace').rstrip('\0')
    return raw.rstrip(b'\0').decode('utf-8', 'replace')


def cmd_cmp(argv):
    opts, args = parse(argv)
    if len(args) != 3:
        raise SystemExit('usage: cmp <original exe> <exe A> <exe B>')
    pe = PE(args[0])
    o = pe.b
    a = open(args[1], 'rb').read()
    b = open(args[2], 'rb').read()
    if not (len(o) == len(a) == len(b)):
        raise SystemExit('the three files differ in size')
    a_is_o = a == o
    diff = []
    step = 1 << 16
    for blk in range(0, len(a), step):
        if a[blk:blk + step] != b[blk:blk + step]:
            diff += [i for i in range(blk, min(blk + step, len(a))) if a[i] != b[i]]
    runs = []
    for i in diff:
        if runs and i - runs[-1][1] <= 4:
            runs[-1][1] = i
        else:
            runs.append([i, i])
    strings, other = [], []
    for r in runs:
        rva, sec = pe.off2rva(r[0])
        if sec != '.rdata':
            other.append((r, rva, sec))
            continue
        i = r[0]
        while i <= r[1]:                     # each string a run touches, once
            if a[i] == b[i]:
                i += 1
                continue
            s, e, enc = enclosing(o, i)
            e = max(e, i + 1)
            if not strings or strings[-1][0] != s:
                strings.append([s, e, enc])
            i = e
    print('%s: %d bytes differ in %d runs: %d strings of .rdata, %d runs elsewhere'
          % (pe.version, len(diff), len(runs), len(strings), len(other)))
    for s, e, enc in strings:
        print('  0x%X %4d B %-3s %s' % (s, e - s, enc, show(decode(o[s:e], enc), width=120)))
        if a_is_o:
            print('        -> %s' % show(decode(b[s:e], enc), width=110))
        else:
            print('        A %s | B %s' % (show(decode(a[s:e], enc), width=60), show(decode(b[s:e], enc), width=60)))
    for (r0, r1), rva, sec in other:
        n = min(r1 - r0 + 1, 16)
        print('  %-8s RVA 0x%X file 0x%X, %d bytes: original %s, A %s, B %s'
              % (sec, rva or 0, r0, r1 - r0 + 1, o[r0:r0 + n].hex(), a[r0:r0 + n].hex(), b[r0:r0 + n].hex()))


COMMANDS = {'fetch': cmd_fetch, 'new': cmd_new, 'hunks': cmd_hunks, 'sites': cmd_sites, 'cmp': cmd_cmp}


def main():
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    if len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
        print(__doc__)
        sys.exit(2)
    COMMANDS[sys.argv[1]](sys.argv[2:])


if __name__ == '__main__':
    main()
