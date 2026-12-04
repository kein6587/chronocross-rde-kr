# -*- coding: utf-8 -*-
"""Read/write the game's column tables (lang.dat *.txt): UTF-16 or UTF-8, tab separated, quoted cells.

  python -I tools/cc_tables.py check          round-trip every table byte-for-byte
  python -I tools/cc_tables.py show <name> [n] print parsed rows
"""
import csv, io, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORIG = os.path.join(ROOT, 'orig', 'lang')
TABLES = ['sysmes.txt', 'keyitem.txt', 'waa_spec.txt', 'shopmenu.txt', 'menutest.txt', 'memmenu.txt', 'savetbl.txt',
          'ome.txt', 'cmnmes.txt', 'btmes.txt', 'btlexit.txt', 'error.txt', 'ui_configmenu.txt', 'ui_pausemenu.txt']


class Table:
    def __init__(self, name, raw):
        self.name = name
        if raw[:2] == b'\xff\xfe':
            self.enc, self.bom, body = 'utf-16-le', raw[:2], raw[2:]
        elif raw[:3] == b'\xef\xbb\xbf':
            self.enc, self.bom, body = 'utf-8', raw[:3], raw[3:]
        else:
            self.enc, self.bom, body = 'utf-8', b'', raw
        text = body.decode(self.enc)
        self.eol = '\r\n' if '\r\n' in text else '\n'
        self.trailing = text.endswith(self.eol)
        self.rows = list(csv.reader(io.StringIO(text, newline=''), delimiter='\t', quotechar='"'))
        self.header = self.rows[0]
        # remember which cells were quoted in the source, to write them back the same way
        self.quoted = self._scan_quotes(text)

    def _scan_quotes(self, text):
        q, r, c, i, n = set(), 0, 0, 0, len(text)
        start = True
        while i < n:
            ch = text[i]
            if start and ch == '"':
                q.add((r, c))
                i += 1
                while i < n:
                    if text[i] == '"':
                        if i + 1 < n and text[i + 1] == '"':
                            i += 2
                            continue
                        i += 1
                        break
                    i += 1
                start = False
                continue
            if ch == '\t':
                c += 1; start = True
            elif text.startswith(self.eol, i):
                r += 1; c = 0; start = True; i += len(self.eol); continue
            else:
                start = False
            i += 1
        return q

    def col(self, label):
        return self.header.index(label)

    def dump(self):
        out = []
        for r, row in enumerate(self.rows):
            cells = []
            for c, v in enumerate(row):
                if (r, c) in self.quoted or '\t' in v or '\n' in v or '"' in v:
                    cells.append('"' + v.replace('"', '""') + '"')
                else:
                    cells.append(v)
            out.append('\t'.join(cells))
        text = self.eol.join(out) + (self.eol if self.trailing else '')
        return self.bom + text.encode(self.enc)


def load(name, base=ORIG):
    return Table(name, open(os.path.join(base, name), 'rb').read())


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    if sys.argv[1] == 'check':
        for n in TABLES:
            raw = open(os.path.join(ORIG, n), 'rb').read()
            t = Table(n, raw)
            same = t.dump() == raw
            print('%-18s %-9s rows %5d cols %s header %s roundtrip %s' % (
                n, t.enc, len(t.rows), sorted(set(len(r) for r in t.rows)), t.header, 'OK' if same else 'DIFF'))
    elif sys.argv[1] == 'show':
        t = load(sys.argv[2])
        k = int(sys.argv[3]) if len(sys.argv) > 3 else 8
        skip = int(sys.argv[4]) if len(sys.argv) > 4 else 1
        for row in t.rows[skip:skip + k]:
            print(' | '.join(repr(v)[1:-1][:70] for v in row[:4]))


if __name__ == '__main__':
    main()
