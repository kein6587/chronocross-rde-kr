# -*- coding: utf-8 -*-
"""Korean text for CHRONO CROSS: THE RADICAL DREAMERS EDITION (PC), written into the Japanese slot.

Source of the Korean: hospi0's PS1 JP patch tables (cc_*.tsv: id, type, loc, budget, JP, KO). They are not kept in
this repository: the hospi0 submodule (hospi0/my files/tsv, git submodule update --init), else a copy in ps1/tsv.
The PC tables are matched by their Japanese text; PS1 control codes in the Korean are turned into the PC tags
that the same Japanese line uses (per-line alignment), PC-only tags are carried over at the same anchor.

  python -I tools/cc_text.py            -> build/lang/*.csv|txt + build/report/*.tsv
"""
import collections, difflib, glob, os, re, sys, unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cc_tables import TABLES, load as load_table

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORIG = os.path.join(ROOT, 'orig', 'lang')
# hospi0's tables: the submodule (hospi0/chronocross-kr-patch at the commit this repository points to), else ps1/tsv
TSV = next((d for d in (os.path.join(ROOT, 'hospi0', 'my files', 'tsv'), os.path.join(ROOT, 'ps1', 'tsv'))
            if glob.glob(os.path.join(d, 'cc_*.tsv'))), None)
OUT = os.path.join(ROOT, 'build', 'lang')
REP = os.path.join(ROOT, 'build', 'report')

PS1_TOK = re.compile(r'\{[^{}]*\}|⏎')
PC_TOK = re.compile(r'\{bpage\}\\n|\{[^{}]*\}|\\n')
PS1_FAMILY = {'02': 'bpage', '04': 'wait', '05': 'speed', '06': 'wend', '0B': 'num', '0E': 'color', '10': 'input',
              '15': 'playwork', '16': 'fwait', '17': 'fset', '18': 'PARTY', '19': 'itemwork', '1B': 'key',
              '08': 'NAME', '12': 'SLOT'}
NUMERIC = {'wait', 'speed', 'wend', 'num', 'input', 'fwait', 'fset', 'key', 'color', 'itemwork', 'playwork'}


# ---------------------------------------------------------------- tokens

def ps1_kind(t):
    if t == '⏎':
        return 'NL', None
    m = re.fullmatch(r'\{([0-9A-F]{2}):([0-9A-F]+)\}', t)
    if m:
        return PS1_FAMILY.get(m.group(1), 'x' + m.group(1)), int(m.group(2), 16)
    if t == '{03}':
        return 'bwait', None
    return t, None


def pc_kind(t):
    if t == '\\n':
        return 'NL', None
    if t.startswith('{bpage}'):
        return 'bpage', None
    m = re.fullmatch(r'\{([a-z]+)\((\d+)\)\}', t)
    if m:
        return m.group(1), int(m.group(2))
    if re.fullmatch(r'\{PARTY\d%\}', t):
        return 'PARTY', None
    if re.fullmatch(r'\{[A-Z]+%\d?\}', t):
        return 'NAME', None
    if re.fullmatch(r'\{[^\x00-\x7f]+\d?\}', t):
        return 'SLOT', None
    return t.strip('{}'), None


def split_ps1(s):
    """-> list of (is_token, text)"""
    out, p = [], 0
    for m in PS1_TOK.finditer(s):
        if m.start() > p:
            out.append((False, s[p:m.start()]))
        out.append((True, m.group()))
        p = m.end()
    if p < len(s):
        out.append((False, s[p:]))
    return out


def norm(s, tok):
    return re.sub(r'[\s　]', '', tok.sub('', s))


# ---------------------------------------------------------------- alignment

class Learn:
    """global PS1 code -> PC tag votes, used for codes the Japanese line does not have"""

    def __init__(self):
        self.votes = collections.defaultdict(collections.Counter)

    def add(self, a, b):
        self.votes[a][b] += 1

    def best(self, a):
        v = self.votes.get(a)
        return v.most_common(1)[0][0] if v else None


def compat(a, b, learn):
    ka, pa = ps1_kind(a)
    kb, pb = pc_kind(b)
    if ka != kb:
        return None
    if ka in NUMERIC:
        return 3 if pa == pb else 1
    if ka in ('NAME', 'SLOT', 'PARTY'):
        return 3 if learn.best(a) in (None, b) else 1
    return 3


def align(A, B, learn):
    """Needleman-Wunsch over token lists -> list of (i or None, j or None)"""
    n, m = len(A), len(B)
    # fast path: same length and all compatible in order
    if n == m and all(compat(a, b, learn) for a, b in zip(A, B)):
        return [(i, i) for i in range(n)]
    NEG = -10 ** 9
    S = [[NEG] * (m + 1) for _ in range(n + 1)]
    T = [[None] * (m + 1) for _ in range(n + 1)]
    S[0][0] = 0
    for i in range(n + 1):
        for j in range(m + 1):
            if i == 0 and j == 0:
                continue
            best, bt = NEG, None
            if i and j:
                c = compat(A[i - 1], B[j - 1], learn)
                if c is not None and S[i - 1][j - 1] + c > best:
                    best, bt = S[i - 1][j - 1] + c, 'd'
            if i and S[i - 1][j] - 1 > best:
                best, bt = S[i - 1][j] - 1, 'u'
            if j and S[i][j - 1] - 1 > best:
                best, bt = S[i][j - 1] - 1, 'l'
            S[i][j], T[i][j] = best, bt
    # trailing PC-only tokens ({mend}\n and the like) are free: end at the best column of the last row
    jend = max(range(m + 1), key=lambda j: (S[n][j], -j))
    out, i, j = [(None, k) for k in range(m - 1, jend - 1, -1)], n, jend
    while i or j:
        t = T[i][j]
        if t == 'd':
            out.append((i - 1, j - 1)); i -= 1; j -= 1
        elif t == 'u':
            out.append((i - 1, None)); i -= 1
        else:
            out.append((None, j - 1)); j -= 1
    return out[::-1]


def convert(ps1_jp, pc_jp, ko, learn):
    """Korean (PS1 codes) -> Korean (PC tags) following the PC Japanese line. Returns (text, notes)."""
    A = PS1_TOK.findall(ps1_jp)
    B = PC_TOK.findall(pc_jp)
    pairs = align(A, B, learn)
    notes = []
    # per-line map: PS1 code string -> PC tokens in order of appearance
    permap = collections.defaultdict(list)
    dropped = collections.Counter()
    for i, j in pairs:
        if i is not None and j is not None and A[i] != '⏎':
            permap[A[i]].append(B[j])
        elif i is not None and j is None and A[i] != '⏎':
            dropped[A[i]] += 1
    # PC-only tokens: anchor = (PS1 token string, occurrence index) of the next aligned PS1 token, or END
    occ = collections.Counter()
    a_occ = {}
    for i, t in enumerate(A):
        a_occ[i] = occ[t]
        occ[t] += 1
    # ... except the PC-only tags the Japanese line starts with ({wmode 32 128} of every battle line): they stay in
    # front. Anchored to the next PS1 token they landed behind the speaker's name, at the first line break.
    lead = 0
    m = re.match(r'(?:\{[^{}]*\})+', pc_jp)
    if m:
        lead = len(PC_TOK.findall(m.group()))
    inserts = collections.defaultdict(list)
    pending = []
    head = []
    for i, j in pairs:
        if i is None:
            (head if j < lead and not pending else pending).append(B[j])
        elif j is not None:
            if pending:
                inserts[(A[i], a_occ[i])].extend(pending)
                pending = []
        # a PS1-only token does not take the pending PC tokens
    tail = pending
    # walk the Korean
    seg = split_ps1(ko)
    out = list(head)
    kocc = collections.Counter()
    for is_tok, s in seg:
        if not is_tok:
            out.append(s)
            continue
        k = kocc[s]
        kocc[s] += 1
        ins = inserts.pop((s, k), None)
        if ins:
            out.extend(ins)
        if s == '⏎':
            out.append('\\n')
            continue
        lst = permap.get(s)
        if lst:
            out.append(lst[min(k, len(lst) - 1)])
            if k >= len(lst):
                notes.append('extra %s' % s)
            continue
        if dropped.get(s):
            continue  # the PC line has no counterpart for this PS1 code
        g = learn.best(s)
        if g is None:
            kind, p = ps1_kind(s)
            if kind in NUMERIC and p is not None:
                g = '{%s(%d)}' % (kind, p)
            elif kind == 'bpage':
                g = '{bpage}\\n'
        if g is None:
            notes.append('unmapped %s' % s)
            continue
        notes.append('global %s->%s' % (s, g))
        out.append(g)
    for (s, k), toks in inserts.items():
        notes.append('anchor %s#%d missing, appended %s' % (s, k, ''.join(toks)))
        out.extend(toks)
    out.extend(tail)
    res = ''.join(out)
    # a speaker the PC line names with a tag where the PS1 line had the name itself ("レナ⏎「..." -> "{LEENA%}\n「..."):
    # the tag alone, not the tag and hospi0's Korean name behind it
    h = ''.join(head)
    if head and pc_kind(head[-1])[0] == 'NAME' and pc_jp.startswith(h + '\\n') and A[:1] == ['⏎'] \
            and (0, len(head)) in pairs and not ps1_jp.startswith(('⏎', '「')):
        first, nl, rest = res[len(h):].partition('\\n')
        if nl and first and not PC_TOK.search(first) and not first.startswith('「'):
            res = h + nl + rest
            notes.append('speaker %s for "%s"' % (head[-1], first))
    # a page break in the PC text is always followed by a newline token
    res = res.replace('{bpage}\\n\\n', '{bpage}\\n')
    # keep the PC line's closing newline (hospi0 sometimes dropped the PS1 one)
    if pc_jp.endswith('\\n') and not res.endswith('\\n'):
        res += '\\n'
    # ... and a PC line that ends without one gets none (battle lines: the PS1 line break behind {wend(60)})
    if not pc_jp.endswith('\\n'):
        res = re.sub(r'(?:\\n)+$', '', res)
    return res, notes


def tagbag(s):
    c = collections.Counter()
    for t in PC_TOK.findall(s):
        k, p = pc_kind(t)
        if k not in ('NL', 'SLOT', 'NAME', 'PARTY'):
            c[t] += 1
    return c


# ---------------------------------------------------------------- sources

def load_tsv():
    if TSV is None:
        sys.exit("hospi0's tables not found: run git submodule update --init (hospi0/my files/tsv), "
                 "or copy them to ps1/tsv")
    rows = []
    for f in sorted(glob.glob(os.path.join(TSV, '*.tsv'))):
        for line in open(f, encoding='utf-8').read().split('\n')[1:]:
            if not line.strip():
                continue
            p = line.split('\t') + [''] * 6
            rows.append(dict(id=p[0], type=p[1], loc=p[2], budget=p[3], jp=p[4], ko=p[5]))
    return rows


def read_pc_csv(name):
    raw = open(os.path.join(ORIG, name), 'rb').read()
    bom = raw.startswith(b'\xef\xbb\xbf')
    text = raw.decode('utf-8-sig')
    return bom, text.split('\n')


def write_pc_csv(name, bom, lines):
    os.makedirs(OUT, exist_ok=True)
    data = '\n'.join(lines).encode('utf-8')
    with open(os.path.join(OUT, name), 'wb') as f:
        f.write((b'\xef\xbb\xbf' if bom else b'') + data)


# ---------------------------------------------------------------- message files (jp.csv, btel_jp.csv)

DEBUG = re.compile(r'DUMMY|番：|番\[|宝箱[Ａ-Ｚ]|何番を選択|[０-９]{2}．|ＳＡＩＴＥＭＰ|フラグ|マップ番号|モード：|入力|デバッグ'
                   r'|まっぷ|じゃんぷ|^\{ERROR\}|ｎｏｗ|ＤＵＭＭＹ|各担当|すぺしゃる|テスト|ＴＥＳＴ|ダミー')


class Fuzzy:
    """near-identical PS1 line for a PC line whose Japanese was lightly edited (typo fixes)"""

    def __init__(self, rows):
        self.buckets = collections.defaultdict(list)
        for r in rows:
            if r['type'] in ('talk', 'btl') and r['ko'].strip():
                k = norm(r['jp'], PS1_TOK)
                self.buckets[len(k) // 8].append((k, r))

    def find(self, key):
        best, bt, bops = 0.0, None, None
        for b in (len(key) // 8 - 1, len(key) // 8, len(key) // 8 + 1):
            for k, r in self.buckets.get(b, ()):
                q = difflib.SequenceMatcher(None, key, k, autojunk=False)
                if q.real_quick_ratio() < best or q.quick_ratio() < best:
                    continue
                s = q.ratio()
                if s > best:
                    best, bt, bops = s, r, q.get_opcodes()
        if bt is None or best < 0.8:
            return None, best
        if any(op != 'equal' and max(i2 - i1, j2 - j1) > 3 for op, i1, i2, j1, j2 in bops):
            return None, best
        return bt, best


def build_message_csv(name, by_key, learn, report, fuzzy, overrides):
    bom, lines = read_pc_csv(name)
    stat = collections.Counter()
    out = []
    for ln in lines:
        p = ln.split('\t')
        if len(p) != 3 or not p[0].isdigit():
            out.append(ln)
            continue
        f, m, jp = p
        ov = overrides.get((name, f, m))
        if ov is not None:
            stat['override'] += 1
            out.append('\t'.join((f, m, narrow_spaces(ov))))
            continue
        key = norm(jp, PC_TOK)
        if not key:
            stat['no text'] += 1
            out.append(ln)
            continue
        r = by_key.get(key)
        how = 'exact'
        if r is None and not DEBUG.search(jp):
            r, ratio = fuzzy.find(key)
            how = 'fuzzy %.2f' % ratio
        if r is None:
            stat['unmatched (debug)' if DEBUG.search(jp) else 'unmatched'] += 1
            report['unmatched'].append((name, f, m, jp))
            out.append(ln)
            continue
        if not r['ko'].strip():
            stat['no korean (%s)' % r['type']] += 1
            report['nokorean'].append((name, f, m, r['id'], jp))
            out.append(ln)
            continue
        ko, notes = convert(r['jp'], jp, r['ko'], learn)
        if tagbag(ko) != tagbag(jp):
            notes.append('tags differ: %s' % (dict(tagbag(jp) - tagbag(ko)) or dict(tagbag(ko) - tagbag(jp))))
        if how != 'exact':
            notes.append(how)
            stat['korean (fuzzy)'] += 1
        else:
            stat['korean'] += 1
        if notes:
            report['notes'].append((name, f, m, r['id'], '; '.join(notes), jp, ko))
        out.append('\t'.join((f, m, narrow_spaces(ko))))
    write_pc_csv(name, bom, out)
    return stat


def learn_codes(by_key):
    learn = Learn()
    bom, lines = read_pc_csv('jp.csv')
    for ln in lines:
        p = ln.split('\t')
        if len(p) != 3:
            continue
        r = by_key.get(norm(p[2], PC_TOK))
        if not r:
            continue
        A, B = PS1_TOK.findall(r['jp']), PC_TOK.findall(p[2])
        if len(A) <= len(B) and all(ps1_kind(a)[0] == pc_kind(b)[0] for a, b in zip(A, B)):
            for a, b in zip(A, B):
                if a != '⏎':
                    learn.add(a, b)
    return learn


# ---------------------------------------------------------------- column tables (*.txt)

ICON_CH = re.compile(r'[\u0370-\u03FF]')


def tkey(s):
    s = re.sub(r'\{I\d\}|\{[^{}]*\}|⏎|\\r\\n|\\n|ww$', '', s)
    s = unicodedata.normalize('NFKC', s)
    s = ICON_CH.sub('', s)
    return re.sub(r'\s', '', s)


TYPE_ORDER = ['exe', 'item', 'prof', 'sjis', 'btl', 'talk', 'debug', 'movie']


def table_index(rows):
    idx = {}
    for t in TYPE_ORDER:
        for r in rows:
            if r['type'] != t:
                continue
            k = tkey(r['jp'])
            if k and (k not in idx or (not idx[k]['ko'].strip() and r['ko'].strip())):
                idx[k] = r
    return idx


def learn_icons(idx):
    votes = collections.defaultdict(collections.Counter)
    for name in TABLES:
        t = load_table(name)
        if 'Text' not in t.header:
            continue
        ti = t.col('Text')
        for row in t.rows[1:]:
            tx = row[ti]
            m = re.match(r'([\u0370-\u03FF])', tx)
            h = idx.get(tkey(tx))
            if m and h:
                c = re.match(r'(\{I\d\})', h['jp'])
                if c:
                    votes[c.group(1)][m.group(1)] += 1
    return {k: v.most_common(1)[0][0] for k, v in votes.items()}


def table_piece(ko, icons, learn, sep, notes):
    """one PS1 line of Korean -> PC table text"""
    def sub(m):
        s = m.group()
        if s in icons:
            return icons[s]
        if s == '⏎':
            return sep
        g = learn.best(s)
        if g:
            return g
        notes.append('dropped %s' % s)
        return ''
    return re.sub(r'\{[^{}]*\}|⏎', sub, ko)


def build_tables(rows, learn, report, overrides):
    idx = table_index(rows)
    icons = learn_icons(idx)
    print('icons:', icons)
    stats = {}
    for name in TABLES:
        t = load_table(name)
        st = collections.Counter()
        if 'JP' not in t.header:
            continue
        ji = t.col('JP')
        ti = t.col('Text') if 'Text' in t.header else None
        rr = t.rows
        i = 1
        while i < len(rr):
            row = rr[i]
            jp = row[ji]
            ov = overrides.get((name, row[0], ''))
            if ov is not None:
                sep = '\r\n' if '\r\n' in jp else '\n'
                row[ji] = narrow_spaces(ov.replace('⏎', sep))
                st['override'] += 1
                i += 1
                continue
            if not tkey(jp) or not re.search(r'[\u3040-\u30ff\u4e00-\u9fff]', jp):
                i += 1
                continue
            sep = '\r\n' if '\r\n' in jp else '\n'
            notes = []
            ko = None
            if ti is not None:
                k = i + 1
                while k < len(rr) and not rr[k][ji].strip():
                    k += 1
                target = tkey(jp)
                end = None
                for e in range(k, i, -1):
                    if tkey(''.join(rr[j][ti] for j in range(i, e))) == target:
                        end = e
                        break
                if end is not None:
                    pieces = []
                    for j in range(i, end):
                        tx = rr[j][ti]
                        if not tkey(tx):
                            pieces.append(tx)
                            continue
                        h = idx.get(tkey(tx))
                        if not h or not h['ko'].strip():
                            pieces = None
                            break
                        # each PS1 row is one screen line ending in its own ⏎; the join below is the line break,
                        # so drop that ⏎ (keeping it doubled every break and pushed the battle-end options down)
                        pieces.append(table_piece(re.sub('⏎$', '', h['ko']), icons, learn, sep, notes))
                    if pieces is not None:
                        nl = jp.count(sep) + 1
                        while len(pieces) > nl and not tkey(pieces[-1]):
                            pieces.pop()
                        ko = sep.join(pieces)
                        # the source cell's own tags ({Button1}, {0}...) are not in the PS1 text: keep them in front
                        for tag in re.findall(r'\{[^{}]*\}', jp):
                            if tag not in ko:
                                notes.append('tag %s not placed' % tag)
            if ko is None:
                h = idx.get(tkey(jp))
                if h and h['ko'].strip():
                    if re.search(r'\{[^{}]*\}', jp):
                        ko, n2 = convert(h['jp'], jp, h['ko'], learn)
                        notes += n2
                    else:
                        ko = table_piece(h['ko'], icons, learn, sep, notes)
            if ko is None:
                st['untranslated'] += 1
                report['tables_untranslated'].append((name, row[0], jp))
                i += 1
                continue
            # the PS1 profile texts end in a line 'ww' (their end mark); the PC cells have none, and it showed as a line
            if not jp.endswith('ww'):
                ko = re.sub(r'(?:\r?\n)?ww$', '', ko)
            # no line break after the last line unless the original cell has one
            if not jp.endswith(('\r\n', '\n')):
                ko = ko.rstrip('\r\n')
            # the cell's own indent: the PS1 battle messages were centred by hand with spaces in front (the PC cells
            # have none), and the PS1 "yes / no" lines had lost theirs
            ko = '　' * (len(jp) - len(jp.lstrip('　'))) + ko.lstrip('　')
            # leading icon of the cell stays (PS1 text sometimes lacks it)
            m = re.match(r'([\u0370-\u03FF])', jp)
            if m and not ko.startswith(m.group(1)):
                ko = m.group(1) + ko
            row[ji] = narrow_spaces(ko)
            st['korean'] += 1
            if notes:
                report['tables_notes'].append((name, row[0], '; '.join(notes), jp, ko))
            i += 1
        os.makedirs(OUT, exist_ok=True)
        with open(os.path.join(OUT, name), 'wb') as f:
            f.write(t.dump())
        stats[name] = dict(st)
        print('%-18s %s' % (name, dict(st)))
    return stats


# ---------------------------------------------------------------- mesgen.csv (speech-style slots)

def build_mesgen(rows, learn, report):
    raw = open(os.path.join(ORIG, 'mesgen.csv'), 'rb').read()
    bom = raw.startswith(b'\xef\xbb\xbf')
    text = raw.decode('utf-8-sig')
    eol = '\r\n' if '\r\n' in text else '\n'
    lines = text.split(eol)
    cells = [l.split(',') for l in lines]
    rowof = {c[0]: n for n, c in enumerate(cells) if c and c[0]}
    names = dict(learn.votes)

    def conv(s, label):
        def sub(m):
            c = m.group()
            if c == '{1F}':
                return '{n/a}'
            if c in ('{08:81}', '{08:82}'):
                return '{SERGE%%%s}' % c[-2]
            if c.startswith('{0E:'):
                return ('color(%d)' if label else '{color(%d)}') % int(c[4:6], 16)
            g = learn.best(c)
            return g if g else c
        return re.sub(r'\{[^{}]*\}', sub, s)

    st = collections.Counter()
    for r in rows:
        if r['type'] != 'slot':
            continue
        m = re.match(r'exe:(\d+)-(\d+) (\{12:[0-9A-F]{2}\})', r['loc'])
        if not m:
            continue
        idx, code = int(m.group(2)), m.group(3)
        tag = learn.best(code)
        if tag not in rowof:
            st['no row for %s' % code] += 1
            continue
        row = cells[rowof[tag]]
        col = idx + 1
        if col >= len(row):
            st['beyond table'] += 1
            continue
        jp = conv(r['jp'], idx == 0)
        if jp != row[col]:
            st['jp differs'] += 1
            report['mesgen'].append((tag, str(col), row[col], jp, r['ko']))
        ko = narrow_spaces(conv(r['ko'], idx == 0)) if r['ko'].strip() else '{n/a}'
        if ',' in ko:
            ko = ko.replace(',', '，')
        row[col] = ko
        st['set'] += 1
    out = eol.join(','.join(c) for c in cells)
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, 'mesgen.csv'), 'wb') as f:
        f.write((b'\xef\xbb\xbf' if bom else b'') + out.encode('utf-8'))
    print('%-18s %s' % ('mesgen.csv', dict(st)))


# ---------------------------------------------------------------- overrides (hand-made Korean)

def load_overrides():
    """text/override.tsv: file, id, msg, KO  (msg empty for column tables; \\n stays as written)"""
    p = os.path.join(ROOT, 'text', 'override.tsv')
    ov = {}
    if os.path.exists(p):
        for line in open(p, encoding='utf-8').read().split('\n')[1:]:
            if line.strip() and not line.startswith('#'):
                c = line.split('\t')
                if len(c) >= 4:
                    ov[(c[0], c[1], c[2])] = c[3].replace('\\t', '\t').replace('<CRLF>', '\r\n').replace('<LF>', '\n')
    return ov


# The JP text layout (RDE, and OpenCross after it) gives every glyph a full cell except Latin letters, '-', '[' and ']'
# (0.45 x the glyph's measure) and half-width digits. A Korean word space would take a whole cell, so word spaces in Korean
# text become ']' - only Japanese debug menus use it - and cc_font.py makes ']' a blank glyph about a third of a cell wide.
NARROW_SPACE = ']'
HANGUL = re.compile('[가-힣]')


def narrow_spaces(text):
    if not HANGUL.search(text):
        return text
    parts = re.split(r'(\{[^{}]*\})', text)  # leave tags such as {wmode 32 128} alone
    return ''.join(p if p.startswith('{') else p.replace(' ', NARROW_SPACE) for p in parts)


def write_report(report):
    os.makedirs(REP, exist_ok=True)
    spec = {'notes': 'file\tid\tmsg\tps1 id\tnotes\tJP\tKO', 'unmatched': 'file\tid\tmsg\tJP',
            'nokorean': 'file\tid\tmsg\tps1 id\tJP', 'tables_untranslated': 'file\tkey\tJP',
            'tables_notes': 'file\tkey\tnotes\tJP\tKO', 'mesgen': 'tag\tcol\tPC JP\tPS1 JP\tKO'}
    for k, head in spec.items():
        with open(os.path.join(REP, k + '.tsv'), 'w', encoding='utf-8') as f:
            f.write(head + '\n')
            for r in report[k]:
                f.write('\t'.join(x.replace('\r', '\\r').replace('\n', '\\n').replace('\t', '\\t') for x in r) + '\n')


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    rows = load_tsv()
    by_key = {}
    for r in rows:
        k = norm(r['jp'], PS1_TOK)
        if k and r['type'] != 'slot' and (k not in by_key or (not by_key[k]['ko'].strip() and r['ko'].strip())):
            by_key[k] = r
    learn = learn_codes(by_key)
    overrides = load_overrides()
    fuzzy = Fuzzy(rows)
    report = collections.defaultdict(list)
    for name in ('jp.csv', 'btel_jp.csv'):
        st = build_message_csv(name, by_key, learn, report, fuzzy, overrides)
        print('%-18s %s' % (name, dict(st)))
    build_tables(rows, learn, report, overrides)
    build_mesgen(rows, learn, report)
    write_report(report)
    kinds = collections.Counter()
    for r in report['notes']:
        for n in r[4].split('; '):
            kinds[re.sub(r'\{[^}]*\}|\(.*?\)|#\d+|:.*|[\d.]+$', '', n).strip()] += 1
    print('message notes:', dict(kinds))




if __name__ == '__main__':
    main()
