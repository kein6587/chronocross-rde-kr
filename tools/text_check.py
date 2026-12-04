# -*- coding: utf-8 -*-
"""The built text against the game's own: what a tag in the wrong place, a lost line break or a missing glyph looks like.

  python -I tools/text_check.py [--font <font.dat>] [--rd] [--all]

  build/lang/* (tools/cc_text.py) against orig/lang/*:
    messages (jp.csv, btel_jp.csv)  the Korean line against the Japanese line it replaces: tags and their order, line
                                    and page breaks, the end of the message, speaker lines, choices, leftover Japanese,
                                    word spaces
    tables (*.txt)                  the Korean cell against the Japanese cell: tags, lines, indent, leftovers
  --font <font.dat>   every character of that text has a glyph in the six fonts the Japanese slot draws with
                      (default: build/font.dat when it is there)
  --rd                RADICAL DREAMERS: the column tools/rd_kr.json names in build/rd/radicaldreamers.dat against the
                      English column of backup/radicaldreamers.dat, whose shape the Korean follows: the blank where two
                      rows meet on a line, indented blocks, choice marks, italics, characters build/rd/fonts lack, and
                      with [NAME] kept (RD puts in the name typed in its name entry) no particle after it that depends
                      on whether that name ends with a final consonant

A problem ends the run with exit code 1. A note is a difference that is there by design (NOTES, ACCEPTED) and is only
counted. Everything found is listed in build/report/text_check.tsv (the notes too with --all).
"""
import collections, csv, io, json, os, re, struct, sys, zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cc_tables
from cc_tables import TABLES

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORIG = os.path.join(ROOT, 'orig', 'lang')
BUILT = os.path.join(ROOT, 'build', 'lang')
REPORT = os.path.join(ROOT, 'build', 'report', 'text_check.tsv')

TOK = re.compile(r'\{bpage\}\\n|\{[^{}]*\}|\\n')
TAG = re.compile(r'\{[^{}]*\}')
HANGUL = re.compile('[가-힣]')
JAPANESE = re.compile('[ぁ-ゖァ-ヺ一-鿿]')
# RD: what may follow [NAME] (the name typed in RD's name entry, with or without a final consonant) directly: particles
# that read the same either way. Anything else (은/는, 이/가, 을/를, 과/와, 이라고/라고, ...) is reworded in text/rd_fix.json
NAME_PARTICLES = ('의', '도', '만', '에', '한테', '께', '보다', '처럼', '까지', '부터', '마저', '조차', '뿐', '님', '씨', '하고', '네', '들')
PS1 =re.compile(r'\{[0-9A-F]{2}(:[0-9A-F]+)?\}|⏎|\{I\d\}')
# the debug menus and test rooms: not translated
DEBUG = re.compile(r'DUMMY|番：|番\[|宝箱[Ａ-Ｚ]|何番を選択|[０-９]{2}．|ＳＡＩＴＥＭＰ|フラグ|マップ番号|モード：|入力|デバッグ'
                   r'|まっぷ|じゃんぷ|^\{ERROR\}|ｎｏｗ|ＤＵＭＭＹ|各担当|すぺしゃる|テスト|ＴＥＳＴ|ダミー')
PUNCT = set('….,!?！？、。~―─—‥・·:;：；♪☆★「」『』（）()“”"\'‘’　 ]-')

# differences that are there by design: counted, not problems
NOTES = {
    'speech slots': 'the speech-style slots ({呼び名}, {怒り}, ...) hold Korean pieces in mesgen.csv; a Korean line uses the ones Korean needs',
    'timing tags': '{wait(n)} / {speed(n)} more or fewer than in the Japanese line',
    'order of names': 'names and slots in the order of the Korean sentence',
    'name after punctuation': 'a slot behind the punctuation of its line',
    'space at line edge': 'a narrow word space at the start or the end of a line (not drawn)',
    'indent': 'a line that starts further left or right than the Japanese one',
    'not translated': 'the same text as the Japanese line: the debug menus of the rooms',
    'wider than the Japanese cell': 'a table cell wider than the Japanese one',
    'rd: indent of the first line': 'a row that goes on behind the row before it: the blank between them is in front here, at the end of the row before in English',
    'rd: blanks at the end': 'the other side of the same',
    'rd: newline count': 'the Korean breaks its paragraphs where the Japanese text does, the English elsewhere',
    'rd: italics only in one': 'italics ({ }) where one language has them and the other does not',
    'rd: no Hangul': 'rows of dots and marks',
}
# single places looked at and left as they are: (check, file, id, message)
ACCEPTED = {
    ('leading tags', 'jp.csv', '150', '16'), ('leading tags', 'jp.csv', '152', '34'),     # worded without the slot / item first
    ('leading tags', 'jp.csv', '234', '7'), ('leading tags', 'jp.csv', '234', '9'), ('leading tags', 'jp.csv', '234', '11'),
    ('choices', 'jp.csv', '71', '2'), ('choices', 'jp.csv', '72', '75'), ('choices', 'jp.csv', '113', '110'),  # an inscription, not choices
    ('closing line break', 'sysmes.txt', '0x1A01AB', ''), ('space at edge', 'btlexit.txt', '26', ''),
}


class Found:
    def __init__(self):
        self.rows = []
        self.problems = collections.Counter()
        self.notes = collections.Counter()

    def add(self, check, where, key, sub, note, a, b):
        note_only = check in NOTES or (check, where, key, sub) in ACCEPTED
        (self.notes if note_only else self.problems)[check] += 1
        self.rows.append(('note' if note_only else 'problem', check, where, key, sub, note, a, b))


def kind(t):
    if t == '\\n':
        return 'NL'
    if t.startswith('{bpage}'):
        return 'bpage'
    m = re.fullmatch(r'\{([a-z]+)\((\d+)\)\}', t)
    if m:
        return m.group(1)
    if re.fullmatch(r'\{PARTY\d%\}', t):
        return 'PARTY'
    if re.fullmatch(r'\{[A-Z]+%\d?\}', t):
        return 'NAME'
    if re.fullmatch(r'\{[^\x00-\x7f]+\d?\}', t):
        return 'SLOT'
    return t.strip('{}').split(' ')[0]


TIMING = {'wait', 'speed'}
NAMES = {'NAME', 'PARTY', 'playwork'}
NAMEISH = NAMES | {'SLOT'}
END = {'mend', 'wend'}


def split(s):
    """-> [(is_token, text)]"""
    out, p = [], 0
    for m in TOK.finditer(s):
        if m.start() > p:
            out.append((False, s[p:m.start()]))
        out.append((True, m.group()))
        p = m.end()
    if p < len(s):
        out.append((False, s[p:]))
    return out


def pages(seg):
    """-> pages, each a list of lines, each a list of (is_token, text) without the line and page breaks"""
    pgs, lines, cur = [], [], []
    for is_tok, t in seg:
        if is_tok and kind(t) == 'NL':
            lines.append(cur); cur = []
        elif is_tok and kind(t) == 'bpage':
            lines.append(cur); cur = []
            pgs.append(lines); lines = []
        else:
            cur.append((is_tok, t))
    if cur:
        lines.append(cur)
    if lines:
        pgs.append(lines)
    return pgs


def visible(line):
    return ''.join(t for is_tok, t in line if not is_tok)


def char_width(ch):
    """in cells of the dialogue font: the narrow word space, proportional Latin letters and digits"""
    if ch == ']':
        return 0.34
    if ch.isascii() and (ch.isalpha() or ch in '-['):
        return 0.5
    if ch.isascii() and ch.isdigit():
        return 0.56
    return 1.0


def width(line):
    w = 0.0
    for is_tok, t in line:
        if is_tok:
            w += {'NAME': 5, 'PARTY': 5, 'playwork': 5, 'SLOT': 3, 'itemwork': 8, 'num': 2, 'key': 1}.get(kind(t), 0)
        else:
            w += sum(char_width(ch) for ch in t)
    return w


def shape(line):
    """N = a name or slot, p = a run of punctuation, w = a run of letters; other tags dropped"""
    s = []
    for is_tok, t in line:
        if is_tok:
            if kind(t) in NAMEISH:
                s.append('N')
            continue
        for ch in t:
            c = 'p' if ch in PUNCT else 'w'
            if not s or s[-1] != c:
                s.append(c)
    return ''.join(s)


def read_lines(base, name):
    return open(os.path.join(base, name), 'rb').read().decode('utf-8-sig').split('\n')


# ---------------------------------------------------------------- messages
def check_messages(found, info):
    data, known = [], set()
    for name in ('jp.csv', 'btel_jp.csv'):
        A, B = read_lines(ORIG, name), read_lines(BUILT, name)
        if len(A) != len(B):
            found.add('structure', name, '', '', 'line count %d -> %d' % (len(A), len(B)), '', '')
            continue
        for ln, (a, b) in enumerate(zip(A, B)):
            pa, pb = a.split('\t'), b.split('\t')
            if len(pa) != 3 or not pa[0].isdigit():
                if a != b:
                    found.add('structure', name, 'line %d' % (ln + 1), '', 'a line that is no message changed', a, b)
                continue
            if pa[:2] != pb[:2] or len(pb) != 3:
                found.add('structure', name, pa[0], pa[1], 'the id or the number of columns changed', a, b)
                continue
            known.update(TOK.findall(pa[2]))
            data.append((name, pa[0], pa[1], pa[2], pb[2]))
    stat = collections.Counter()
    untranslated = collections.Counter()
    jp_w, ko_w = [], []
    for name, f, m, jp, ko in data:
        sj, sk = split(jp), split(ko)
        pj, pk = pages(sj), pages(sk)
        debug = bool(DEBUG.search(jp))
        if not debug:
            jp_w.extend(width(l) for pg in pj for l in pg)
        if jp == ko:
            if JAPANESE.search(TOK.sub('', jp)):
                stat['same as the Japanese line, debug text' if debug else 'same as the Japanese line'] += 1
                if not debug:
                    untranslated[jp] += 1
            else:
                stat['no text to translate'] += 1
            continue
        stat['translated'] += 1

        def flag(check, note=''):
            found.add(check, name, f, m, note, jp, ko)

        tj = [t for is_tok, t in sj if is_tok]
        tk = [t for is_tok, t in sk if is_tok]
        plain = TOK.sub('', ko)
        if PS1.search(ko):
            flag('ps1 code left')
        unknown = [t for t in tk if t not in known]
        if unknown:
            flag('unknown tag', ' '.join(unknown))
        if re.search(r'[{}]', plain):
            flag('stray brace')
        # the end of the message
        if any(kind(t) in END for t in tj) != any(kind(t) in END for t in tk):
            flag('terminator')

        def after_end(seg):
            seen, rest = False, []
            for is_tok, t in seg:
                if seen and not (is_tok and kind(t) == 'NL'):
                    rest.append(t)
                if is_tok and kind(t) in END:
                    seen = True
            return ''.join(rest)
        if after_end(sk) and not after_end(sj):
            flag('text after the end', after_end(sk))
        if jp.endswith('\\n') != ko.endswith('\\n'):
            flag('closing newline', 'Japanese ends %r, Korean %r' % (jp[-4:], ko[-4:]))
        # the same tags
        cj = collections.Counter(t for t in tj if kind(t) != 'NL')
        ck = collections.Counter(t for t in tk if kind(t) != 'NL')
        if cj != ck:
            diff = (cj - ck) + (ck - cj)
            kinds = {kind(t) for t in diff}
            note = 'missing %s; extra %s' % (' '.join('%s x%d' % kv for kv in (cj - ck).items()) or '-',
                                             ' '.join('%s x%d' % kv for kv in (ck - cj).items()) or '-')
            if kinds - NAMEISH - TIMING:
                flag('control tags', note)
            elif kinds & NAMES:
                flag('name tags', note)
            elif kinds & {'SLOT'}:
                flag('speech slots', note)
            else:
                flag('timing tags', note)
        else:
            oj = [t for t in tj if kind(t) not in TIMING and kind(t) != 'NL']
            ok = [t for t in tk if kind(t) not in TIMING and kind(t) != 'NL']
            if oj != ok:
                same_control = [t for t in oj if kind(t) not in NAMEISH] == [t for t in ok if kind(t) not in NAMEISH]
                flag('order of names' if same_control else 'order of control tags', ' '.join(oj) + '  ->  ' + ' '.join(ok))

        # the tags in front of the first text and behind the last
        def lead(seg):
            r = []
            for is_tok, t in seg:
                if not is_tok:
                    if t.strip('　 「『') == '':
                        continue
                    break
                r.append(t)
            return r

        def trail(seg):
            r = []
            for is_tok, t in reversed(seg):
                if not is_tok:
                    if t.strip('　 ') == '':
                        continue
                    break
                if kind(t) != 'NL':
                    r.append(t)
            return r[::-1]

        def control(tags):
            return [t for t in tags if kind(t) not in NAMEISH and kind(t) != 'NL']
        if control(lead(sj)) != control(lead(sk)) and HANGUL.search(ko):
            flag('leading tags', '%s -> %s' % (''.join(lead(sj)) or '-', ''.join(lead(sk)) or '-'))
        if control(trail(sj)) != control(trail(sk)):
            flag('trailing tags', '%s -> %s' % (''.join(trail(sj)) or '-', ''.join(trail(sk)) or '-'))
        empty = r'\{color\(\d+\)\}\{color\(\d+\)\}'
        if re.search(empty, ko) and not re.search(empty, jp):
            flag('empty colour')
        # the text itself
        if TOK.sub('', jp).strip('　 ') and not plain.strip('　 ]') and not any(kind(t) in NAMEISH | {'itemwork', 'num'} for t in tk):
            flag('no text')
        if JAPANESE.search(plain):
            flag('japanese left', ''.join(sorted(set(JAPANESE.findall(plain))))[:40])
        if ' ' in plain:
            flag('ascii space', 'a word space the game draws wide: write ] in a line without Hangul')
        if ']]' in TOK.sub('\x00', ko):
            flag('double space')
        # pages and lines
        if len(pj) != len(pk):
            flag('page count', 'Japanese %d, Korean %d' % (len(pj), len(pk)))
        for i, pg in enumerate(pk):
            if len(pg) > 4 and (i >= len(pj) or len(pg) > len(pj[i])):
                flag('page lines', 'page %d: %d lines, Japanese %s' % (i + 1, len(pg), len(pj[i]) if i < len(pj) else '-'))

        # choices: the lines of the last page that start with three or more ideographic spaces
        def choice_lines(pg):
            r = []
            for i, l in enumerate(pg):
                v = ''.join(('\x01' if kind(t) in NAMEISH | {'itemwork'} else '') if is_tok else t for is_tok, t in l)
                if re.match(r'　{3,}[^　]', v):
                    r.append(i)
            return r
        if pj and pk:
            a, b = choice_lines(pj[-1]), choice_lines(pk[-1])
            if a or b:
                stat['messages with choices'] += 1
                if a != b or len(pj[-1]) != len(pk[-1]):
                    flag('choices', 'Japanese: %d lines, choices %s; Korean: %d lines, choices %s' % (len(pj[-1]), a, len(pk[-1]), b))
        # a first line that is one name tag in Japanese is that tag alone in Korean
        if len(pj) == len(pk):
            for i, (gj, gk) in enumerate(zip(pj, pk)):
                if len(gj) > 1 and gk and len(gj[0]) == 1 and gj[0][0][0] and kind(gj[0][0][1]) in NAMEISH:
                    if [t for _, t in gk[0]] != [gj[0][0][1]]:
                        flag('speaker line', 'page %d: %s -> %s' % (i + 1, gj[0][0][1], ''.join(t for _, t in gk[0])))
        # line by line
        same_layout = len(pj) == len(pk) and all(len(x) == len(y) for x, y in zip(pj, pk))
        for i, pg in enumerate(pk):
            for j, l in enumerate(pg):
                vis = visible(l)
                text = ''.join(t for _, t in l)
                jl = pj[i][j] if same_layout else None
                # the line with every tag that prints something as one mark
                raw = ''.join(('' if kind(t) in NAMEISH | {'itemwork', 'num', 'key'} else '') if is_tok else t for is_tok, t in l)
                if re.match(r'^[「『　]*[,.、。]', raw):
                    flag('line starts with comma', text[:40])
                sh = shape(l)
                if re.fullmatch(r'p+N', sh) and vis.strip('　「『 ]') != '' and (jl is None or not shape(jl).endswith('N')):
                    flag('name after punctuation', text[:60])
                if '　' in vis.strip('　') and not (jl is not None and '　' in visible(jl).strip('　')):
                    flag('ideographic space inside a line', vis[:30])
                if raw.startswith(']') or raw.endswith(']') or re.match(r'^[「『　]+\]', raw):
                    flag('space at line edge', text[:40])
                if jl is not None:
                    vj = visible(jl)
                    ij, ik = len(vj) - len(vj.lstrip('　')), len(vis) - len(vis.lstrip('　'))
                    if ij != ik and vj.strip('　') and vis.strip('　'):
                        flag('indent', 'page %d line %d: Japanese %d, Korean %d' % (i + 1, j + 1, ij, ik))
                ko_w.append(width(l))
    for text, n in untranslated.items():
        found.add('not translated', 'jp.csv / btel_jp.csv', '', '', '%d lines' % n, text, text)
    info.append('messages: ' + ', '.join('%s %d' % kv for kv in sorted(stat.items())))
    info.append('widest line, in cells: Japanese %.1f, Korean %.1f (%d Korean lines over 20)' % (
        max(jp_w), max(ko_w), sum(1 for w in ko_w if w > 20)))


# ---------------------------------------------------------------- tables
def check_tables(found, info):
    done = 0
    for name in TABLES:
        a, b = cc_tables.load(name, ORIG), cc_tables.load(name, BUILT)
        if 'JP' not in a.header:
            continue
        j = a.col('JP')
        if len(a.rows) != len(b.rows):
            found.add('structure', name, '', '', 'row count %d -> %d' % (len(a.rows), len(b.rows)), '', '')
            continue
        for ra, rb in list(zip(a.rows, b.rows))[1:]:
            if [x for c, x in enumerate(ra) if c != j] != [y for c, y in enumerate(rb) if c != j]:
                found.add('structure', name, ra[0], '', 'a cell outside the JP column changed', '', '')
            if j >= len(ra) or j >= len(rb):
                continue
            jp, ko = ra[j], rb[j]

            def flag(check, note=''):
                found.add(check, name, ra[0], '', note, jp, ko)
            if jp == ko:
                if JAPANESE.search(jp):
                    flag('cell not translated')
                continue
            done += 1
            plain = TAG.sub('', ko)
            if ko.count('\\n') != jp.count('\\n'):
                flag('literal \\n', 'Japanese %d, Korean %d' % (jp.count('\\n'), ko.count('\\n')))
            tj, tk = collections.Counter(TAG.findall(jp)), collections.Counter(TAG.findall(ko))
            if tj != tk:
                flag('cell tags', 'missing %s; extra %s' % (' '.join((tj - tk)) or '-', ' '.join((tk - tj)) or '-'))
            if jp.count('\n') != ko.count('\n'):
                flag('line count', 'Japanese %d, Korean %d' % (jp.count('\n') + 1, ko.count('\n') + 1))
            elif ('\r\n' in jp) != ('\r\n' in ko) and '\n' in jp:
                flag('line break style')
            if jp.endswith('\n') != ko.endswith('\n'):
                flag('closing line break')
            if JAPANESE.search(plain):
                flag('japanese left', ''.join(sorted(set(JAPANESE.findall(plain))))[:40])
            if ' ' in plain and HANGUL.search(ko):
                flag('ascii space')
            if PS1.search(ko):
                flag('ps1 code left')
            if ko != ko.strip(']') and jp == jp.strip(' '):
                flag('space at edge')
            ij, ik = len(jp) - len(jp.lstrip('　')), len(ko) - len(ko.lstrip('　'))
            if ij != ik:
                flag('cell indent', 'Japanese %d, Korean %d' % (ij, ik))
            wj = max(sum(char_width(c) for c in TAG.sub('', l)) for l in jp.split('\n'))
            wk = max(sum(char_width(c) for c in TAG.sub('', l)) for l in ko.split('\n'))
            if wk > wj + 0.01:
                flag('wider than the Japanese cell', '%.1f -> %.1f cells' % (wj, wk))
    info.append('tables: %d cells translated' % done)


# ---------------------------------------------------------------- the fonts of the Japanese slot
JP_FONTS = re.compile(r'(large|small)_font_(kb|kt|ik)_\d+\.spritefont$')


def check_font(found, info, font_dat):
    use, where = collections.Counter(), {}

    def feed(text, src):
        for ch in text:
            use[ch] += 1
            where.setdefault(ch, src)
    for name in ('jp.csv', 'btel_jp.csv', 'mesgen.csv'):
        feed(open(os.path.join(BUILT, name), encoding='utf-8-sig').read(), name)
    for name in TABLES:
        t = cc_tables.load(name, BUILT)
        if 'JP' in t.header:
            for row in t.rows[1:]:
                if t.col('JP') < len(row):
                    feed(row[t.col('JP')], name)
    chars = sorted(c for c in use if ord(c) >= 0x20)
    z = zipfile.ZipFile(font_dat)
    fonts = [n for n in z.namelist() if JP_FONTS.search(n)]
    for n in fonts:
        b = z.read(n)
        if b[:8] != b'DXTKfont':
            found.add('font', n, '', '', 'not a spritefont', '', '')
            continue
        count = struct.unpack_from('<I', b, 8)[0]
        have = {struct.unpack_from('<I', b, 12 + 32 * i)[0] for i in range(count)}
        for c in chars:
            if ord(c) not in have:
                found.add('no glyph', n, 'U+%04X' % ord(c), '', '%d times, first in %s' % (use[c], where[c]), c, c)
    info.append('fonts: %d characters in the text, %d fonts of the Japanese slot in %s' % (len(chars), len(fonts), os.path.relpath(font_dat, ROOT)))
    if len(fonts) != 6:
        found.add('font', os.path.basename(font_dat), '', '', 'expected six fonts of the Japanese slot, found %d' % len(fonts), '', '')


# ---------------------------------------------------------------- RADICAL DREAMERS
class TrueType:
    """the characters a TrueType font has (cmap format 4)"""
    def __init__(self, path):
        b = open(path, 'rb').read()
        tables = {}
        for i in range(struct.unpack('>H', b[4:6])[0]):
            tag, _, off, length = struct.unpack('>4sIII', b[12 + 16 * i:28 + 16 * i])
            tables[tag] = b[off:off + length]
        cm = tables[b'cmap']
        self.chars = set()
        for i in range(struct.unpack('>H', cm[2:4])[0]):
            pid, _, off = struct.unpack('>HHI', cm[4 + 8 * i:12 + 8 * i])
            if struct.unpack('>H', cm[off:off + 2])[0] != 4 or pid not in (0, 3):
                continue
            n = struct.unpack('>H', cm[off + 6:off + 8])[0] // 2
            ends, starts = off + 14, off + 16 + 2 * n
            deltas, ranges = starts + 2 * n, starts + 4 * n
            for s in range(n):
                end = struct.unpack('>H', cm[ends + 2 * s:ends + 2 * s + 2])[0]
                start = struct.unpack('>H', cm[starts + 2 * s:starts + 2 * s + 2])[0]
                delta = struct.unpack('>h', cm[deltas + 2 * s:deltas + 2 * s + 2])[0]
                ro = struct.unpack('>H', cm[ranges + 2 * s:ranges + 2 * s + 2])[0]
                for c in range(start, min(end, 0xFFFE) + 1):
                    if ro == 0:
                        g = (c + delta) & 0xFFFF
                    else:
                        p = ranges + 2 * s + ro + 2 * (c - start)
                        g = struct.unpack('>H', cm[p:p + 2])[0]
                    if g:
                        self.chars.add(c)
            break


def translate_rows(dat):
    raw = zipfile.ZipFile(dat).read('translate.txt')
    return list(csv.reader(io.StringIO(raw.decode('utf-16'), newline=''), delimiter='\t', quotechar='"'))


def check_rd(found, info):
    with open(os.path.join(ROOT, 'tools', 'rd_kr.json'), encoding='utf-8') as f:
        conf = json.load(f)
    old = translate_rows(os.path.join(ROOT, 'backup', 'radicaldreamers.dat'))
    new = translate_rows(os.path.join(ROOT, 'build', 'rd', 'radicaldreamers.dat'))
    where = 'translate.txt'
    col, en_col = new[0].index(conf.get('column', 'JP')), new[0].index('EN')
    if len(old) != len(new):
        found.add('structure', where, '', '', 'row count %d -> %d' % (len(old), len(new)), '', '')
        return
    centred = set((conf.get('centre') or {}).get('rows') or [])
    fonts = {}
    for name in ('ENFONT', 'ENFONTI'):
        p = os.path.join(ROOT, 'build', 'rd', 'fonts', name + '.ttf')
        if os.path.exists(p):
            fonts[name] = TrueType(p).chars

    def lead(s):
        return len(s) - len(s.lstrip(' '))

    def hangul(s):                            # [NAME], when it stays, is the Korean name typed in RD's name entry
        return HANGUL.search(s) or '[NAME]' in s
    rows = []
    for i in range(1, len(new)):
        if [x for c, x in enumerate(old[i]) if c != col] != [x for c, x in enumerate(new[i]) if c != col]:
            found.add('structure', where, new[i][0], '', 'a cell outside the %s column changed' % new[0][col], '', '')
        rows.append((new[i][0], old[i][en_col], new[i][col]))
    stat = collections.Counter()
    for n, (addr, en, ko) in enumerate(rows):
        def flag(check, note=''):
            found.add('rd: ' + check, where, addr, '', note, en, ko)
        if ko == en:
            stat['as in English'] += 1
            if re.search('[A-Za-z]{2}', en.replace('[NAME]', '')):
                flag('not translated')
            continue
        stat['Korean'] += 1
        if not hangul(ko):
            flag('no Hangul')
        if JAPANESE.search(ko):
            flag('japanese left')
        if conf.get('hero'):                  # [NAME] -> this name at build time
            if '[NAME]' in ko or ('[' in ko) != ('[' in en) and '[NAME]' not in en:
                flag('bracket')
        else:                                 # [NAME] stays: RD puts in the name typed in its name entry
            if ('[' in ko.replace('[NAME]', '')) != ('[' in en.replace('[NAME]', '')):
                flag('bracket')
            for m in re.finditer(r'\[NAME\]([가-힣]*)', ko):
                if m.group(1) and not m.group(1).startswith(NAME_PARTICLES):
                    flag('particle after [NAME]', '[NAME]%s: it depends on whether the name ends with a final consonant' % m.group(1))
        for what, pat in (('newlines at the start', r'^\n*'), ('newlines at the end', r'\n*$')):
            a, b = len(re.search(pat, en).group()), len(re.search(pat, ko).group())
            if a != b:
                flag(what, 'English %d, Korean %d' % (a, b))
        if en.count('\n') != ko.count('\n'):
            flag('newline count', 'English %d, Korean %d' % (en.count('\n'), ko.count('\n')))
        if en.count('•') != ko.count('•'):
            flag('choice marks', 'English %d, Korean %d' % (en.count('•'), ko.count('•')))
        if ko.count('{') != ko.count('}') or re.search(r'\{[^{}]*\{|\}[^{}]*\}', ko):
            flag('italic braces')
        elif ('{' in en) != ('{' in ko):
            flag('italics only in one')
        odd = [c for c in ko if c in '\r\t ​﻿　']
        if odd:
            flag('odd blank character', ' '.join('U+%04X' % ord(c) for c in sorted(set(odd))))
        el, kl = en.split('\n'), ko.split('\n')
        for k, l in enumerate(kl):
            if l.endswith(' ') and l.strip() and k < len(kl) - 1 and not (k < len(el) and el[k].endswith(' ')):
                flag('blank in front of a line break', 'line %d' % (k + 1))
            if re.search(r'\S {2,}\S', l.lstrip(' ')) and not any(re.search(r'\S {2,}\S', x.lstrip(' ')) for x in el):
                flag('blank run inside a line', 'line %d' % (k + 1))
        # where this row and the next meet on one line: a blank on one side or the other when English has one
        if n + 1 < len(rows) and not en.endswith('\n') and not ko.endswith('\n'):
            en2, ko2 = rows[n + 1][1], rows[n + 1][2]
            if (en.endswith(' ') or en2.startswith(' ')) and not (ko.endswith(' ') or ko2.startswith(' ')) \
                    and ko2 != en2 and ko[-1:] not in '“‘(' and hangul(ko) and hangul(ko2):
                flag('rows run together', 'no blank between this row and %s' % rows[n + 1][0])
        a, b = len(en) - len(en.rstrip(' ')), len(ko) - len(ko.rstrip(' '))
        if a != b and not ko.rstrip(' ').endswith('\n'):
            flag('blanks at the end', 'English %d, Korean %d' % (a, b))
        # indents: a block of lines moved right by the same number of blanks keeps that number in Korean
        if addr not in centred:
            block = {lead(l) for l in el[1:] if l.strip()}
            if len(block) == 1 and min(block) >= 3:
                bad = [k + 2 for k, l in enumerate(kl[1:]) if l.strip() and lead(l) != min(block)]
                if bad:
                    flag('indented block', 'the lines after a line break start with %d blanks in English; line %s does not' % (min(block), ', '.join(map(str, bad))))
            first_e = el[0] if el[0].strip() else next((l for l in el if l.strip()), '')
            first_k = kl[0] if kl[0].strip() else next((l for l in kl if l.strip()), '')
            if lead(first_e) != lead(first_k):
                flag('indented block' if lead(first_e) >= 4 else 'indent of the first line', 'English %d blanks, Korean %d' % (lead(first_e), lead(first_k)))
        italic = False
        for c in ko:
            if c in '{}':
                italic = c == '{'
            elif ord(c) >= 0x20:
                font = 'ENFONTI' if italic else 'ENFONT'
                if font in fonts and ord(c) not in fonts[font]:
                    flag('no glyph', 'U+%04X in %s.ttf' % (ord(c), font))
    info.append('RADICAL DREAMERS: ' + ', '.join('%s %d' % kv for kv in sorted(stat.items())) +
                ('' if fonts else '; build/rd/fonts is not there: characters not checked'))


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    args = sys.argv[1:]
    font = os.path.join(ROOT, 'build', 'font.dat')
    if '--font' in args:
        font = os.path.abspath(args[args.index('--font') + 1])
    found, info = Found(), []
    check_messages(found, info)
    check_tables(found, info)
    if os.path.exists(font):
        check_font(found, info, font)
    else:
        info.append('fonts: not checked (no build/font.dat; pass --font <font.dat>)')
    if '--rd' in args:
        check_rd(found, info)
    os.makedirs(os.path.dirname(REPORT), exist_ok=True)
    with open(REPORT, 'w', encoding='utf-8', newline='\n') as f:
        f.write('class\tcheck\tfile\tid\tmessage\tnote\toriginal\tkorean\n')
        for r in found.rows:
            if r[0] == 'problem' or '--all' in args:
                f.write('\t'.join(x.replace('\t', ' ').replace('\r', '').replace('\n', '⏎') for x in r) + '\n')
    for line in info:
        print(line)
    print('notes (by design): ' + (', '.join('%s %d' % kv for kv in sorted(found.notes.items())) or 'none'))
    if found.problems:
        print('PROBLEMS: ' + ', '.join('%s %d' % kv for kv in sorted(found.problems.items())))
    else:
        print('no problems')
    print('-> ' + os.path.relpath(REPORT, ROOT))
    return 1 if found.problems else 0


if __name__ == '__main__':
    sys.exit(main())
