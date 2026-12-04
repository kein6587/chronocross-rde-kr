# -*- coding: utf-8 -*-
"""Add Hangul (and any other missing characters of the Korean text) to the game's Japanese spritefonts.

Glyph layers of these fonts (B4G4R4A4): R = body, G = body + outline, B = A = G plus G shifted right-down (shadow).
'large' fonts are antialiased, 'small' fonts are a pixel font scaled x4.375 with hard edges.
New glyphs copy that: body from a Korean TrueType font, outline by FreeType stroke, shadow by shift; size and
position are calibrated so the Korean font's 漢 lands on the game font's 漢.

  python -I tools/cc_font.py                  -> build/font.dat + build/report/font_preview.png
"""
import io, json, os, re, struct, sys, zipfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'backup', 'font.dat')
LANG = os.path.join(ROOT, 'build', 'lang')
OUT = os.path.join(ROOT, 'build', 'font.dat')
REP = os.path.join(ROOT, 'build', 'report')
CFG = os.path.join(ROOT, 'text', 'font.json')

DEFAULT_CFG = {
    # per game font: the Korean font that supplies its new glyphs. Vector fonts: file (+ weight for variable fonts).
    # Pixel fonts: pixel_em = the font's design size, block = texture pixels per font pixel or "match"
    # (sized so 한 matches the game font's 漢). Paths may be relative to the project folder.
    # scale: Hangul size over the default (HANGUL_TO_KANJI x 漢). Every Hangul advances a full-width cell in both
    # renderers (cc_font sets the advance; OpenCross's JP layout uses fixed cells), so a bigger Hangul only closes
    # the gaps between syllables; at 1.0 they looked letter-spaced (26 px glyphs in 36 px cells at 1280x960).
    "fonts": {
        "large_font_kb_70": {"file": "C:\\Windows\\Fonts\\NanumSquareRoundEB.ttf", "scale": 1.15},
        "large_font_kt_70": {"file": "C:\\Windows\\Fonts\\NanumSquareRoundB.ttf", "scale": 1.15},
        "large_font_ik_70": {"file": "C:\\Windows\\Fonts\\NanumSquareRoundEB.ttf", "scale": 1.15},
        "small_font_kb_70": {"file": "fonts\\neodgm\\neodgm.ttf", "pixel_em": 16, "block": "match"},
        "small_font_kt_70": {"file": "fonts\\neodgm\\neodgm.ttf", "pixel_em": 16, "block": "match"},
        "small_font_ik_70": {"file": "fonts\\neodgm\\neodgm.ttf", "pixel_em": 16, "block": "match"},
    },
    # characters the chosen font lacks (kanji of untranslated debug text, rare symbols)
    "fallback_large": {"file": "C:\\Windows\\Fonts\\NotoSansKR-VF.ttf", "weight": 700},
    "fallback_small": {"file": "C:\\Windows\\Fonts\\NotoSansKR-VF.ttf", "weight": 500},
    "extra_ranges": ["KSX1001_HANGUL"]
}
BLOCK = 70 / 16  # small fonts: one font pixel = 4.375 texture pixels


# ---------------------------------------------------------------- spritefont io

class SpriteFont:
    def __init__(self, b):
        assert b[:8] == b'DXTKfont'
        n = struct.unpack_from('<I', b, 8)[0]
        self.glyphs = [list(struct.unpack_from('<I4i3f', b, 12 + 32 * i)) for i in range(n)]
        p = 12 + 32 * n
        self.spacing, self.default = struct.unpack_from('<fI', b, p)
        self.w, self.h, self.fmt, self.stride, self.rows = struct.unpack_from('<5I', b, p + 8)
        assert self.fmt == 115 and self.stride == self.w * 2 and self.rows == self.h
        self.px = np.frombuffer(b, dtype='<u2', count=self.w * self.h, offset=p + 28).reshape(self.h, self.w).copy()

    def chars(self):
        return {g[0] for g in self.glyphs}

    def glyph(self, c):
        for g in self.glyphs:
            if g[0] == c:
                return g

    def layers(self, g):
        l, t, r, bt = g[1:5]
        tile = self.px[t:bt, l:r]
        return [((tile >> s) & 15).astype(np.float32) / 15 for s in (12, 8, 4, 0)]  # A R G B

    def dump(self):
        self.glyphs.sort(key=lambda g: g[0])
        out = io.BytesIO()
        out.write(b'DXTKfont')
        out.write(struct.pack('<I', len(self.glyphs)))
        for g in self.glyphs:
            out.write(struct.pack('<I4i3f', *g))
        out.write(struct.pack('<fI', self.spacing, self.default))
        out.write(struct.pack('<5I', self.w, self.h, self.fmt, self.w * 2, self.h))
        out.write(self.px.astype('<u2').tobytes())
        return out.getvalue()


def bbox(m, th=0.5):
    ys, xs = np.where(m >= th)
    return (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1) if len(xs) else None


# ---------------------------------------------------------------- style of one game font

def measure(sf, ref_chars='漢魔攻国'):
    for ch in ref_chars:
        g = sf.glyph(ord(ch))
        if g:
            break
    A, R, G, B = sf.layers(g)
    rb, gb, bb = bbox(R), bbox(G), bbox(B)
    outline = round(((rb[0] - gb[0]) + (rb[1] - gb[1]) + (gb[2] - rb[2]) + (gb[3] - rb[3])) / 4)
    shadow = round(((bb[2] - gb[2]) + (bb[3] - gb[3])) / 2)
    l, t, r, b, xo, yo, xa = g[1:8]
    full = sf.glyph(0x3000)
    advance = full[5] + (full[3] - full[1]) + full[7] if full else xo + (r - l) + xa
    body = (xo + rb[0], yo + rb[1], xo + rb[2], yo + rb[3])  # pen space
    return dict(ref=ch, outline=outline, shadow=shadow, body=body, advance=advance)


# ---------------------------------------------------------------- rendering

HANGUL_TO_KANJI = 0.92  # body height of 한 relative to 漢 in Korean fonts that have both (Noto Sans KR)


def has_char(path, ch):
    from fontTools.ttLib import TTFont
    return ord(ch) in TTFont(path, lazy=True).getBestCmap()


class Renderer:
    def __init__(self, path, weight, target_h, small, scale=1.0):
        self.path, self.weight, self.small = path, weight, small
        unit = BLOCK if small else 1.0
        # reference glyph: 漢 when the font has it, otherwise 한 (Hangul-only fonts such as Jua)
        self.ref, ratio = ('漢', 1.0) if has_char(path, '漢') else ('한', HANGUL_TO_KANJI)
        # pick the size whose reference body is target_h texture pixels tall
        lo, hi = 4.0, 400.0
        for _ in range(30):
            mid = (lo + hi) / 2
            h = self._body_h(mid) * unit
            lo, hi = (mid, hi) if h < target_h * scale * ratio else (lo, mid)
        self.size = (lo + hi) / 2
        self.font = self._font(self.size)

    def _font(self, size):
        f = ImageFont.truetype(self.path, size=size, layout_engine=ImageFont.Layout.BASIC)
        try:
            f.set_variation_by_axes([self.weight])
        except Exception:
            pass
        return f

    def _body_h(self, size):
        f = self._font(size)
        m = self._mask(self.ref, f, 0)
        b = bbox(m)
        return b[3] - b[1]

    def _mask(self, ch, font, stroke):
        size = int(font.size * 3) + 20
        img = Image.new('L', (size, size), 0)
        d = ImageDraw.Draw(img)
        if self.small:
            d.fontmode = '1'
        d.text((size // 3, size * 2 // 3), ch, font=font, fill=255, anchor='ls', stroke_width=stroke, stroke_fill=255)
        return np.asarray(img, dtype=np.float32) / 255

    def layers(self, ch, outline, shadow):
        """-> R, G, B masks on a common canvas (texture pixels) and the canvas origin (pen x, baseline y)"""
        if not self.small:
            R = self._mask(ch, self.font, 0)
            G = np.maximum(R, self._mask(ch, self.font, outline))
            o = (R.shape[1] // 3, R.shape[0] * 2 // 3)
        else:
            r = (self._mask(ch, self.font, 0) >= 0.5).astype(np.float32)
            k = max(1, round(outline / BLOCK))
            g = r.copy()
            for dy in range(-k, k + 1):
                for dx in range(-k, k + 1):
                    g = np.maximum(g, np.roll(np.roll(r, dy, 0), dx, 1))
            # upscale x4.375 with nearest neighbour
            H, W = r.shape
            ys = (np.arange(int(H * BLOCK)) / BLOCK).astype(int)
            xs = (np.arange(int(W * BLOCK)) / BLOCK).astype(int)
            R, G = r[ys][:, xs], g[ys][:, xs]
            o = (int(W // 3 * BLOCK), int(H * 2 // 3 * BLOCK))
        s = shadow
        sh = np.zeros_like(G)
        sh[s:, s:] = G[:-s or None, :-s or None] if s else G
        B = np.maximum(G, sh)
        return R, G, B, o


# ---------------------------------------------------------------- atlas

class PixelRenderer(Renderer):
    """pixel font drawn at its native size without antialiasing; each font pixel = `block` texture pixels,
    outline = one font pixel all round, shadow = the outline shifted one pixel right-down"""

    def __init__(self, path, px_em, block):
        self.path, self.weight, self.small, self.block = path, None, True, block
        self.size = px_em
        self.font = ImageFont.truetype(path, px_em)
        self.ref = '漢' if has_char(path, '漢') else '한'

    def _mask(self, ch, font, stroke):
        size = int(font.size * 3) + 20
        img = Image.new('L', (size, size), 0)
        d = ImageDraw.Draw(img)
        d.fontmode = '1'
        d.text((size // 3, size * 2 // 3), ch, font=font, fill=255, anchor='ls')
        return np.asarray(img, dtype=np.float32) / 255

    def layers(self, ch, outline, shadow):
        r = (self._mask(ch, self.font, 0) >= 0.5).astype(np.float32)
        g = r.copy()
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                g = np.maximum(g, np.roll(np.roll(r, dy, 0), dx, 1))
        H, W = r.shape
        k = self.block
        ys = (np.arange(int(H * k)) / k).astype(int)
        xs = (np.arange(int(W * k)) / k).astype(int)
        R, G = r[ys][:, xs], g[ys][:, xs]
        sh = np.zeros_like(G)
        s = max(1, int(round(k)))
        sh[s:, s:] = G[:-s, :-s]
        return R, G, np.maximum(G, sh), (int(W // 3 * k), int(H * 2 // 3 * k))


def match_block(path, px_em, body_h):
    """texture pixels per font pixel so that the pixel font's 한 is as tall as HANGUL_TO_KANJI x the game's 漢"""
    tmp = PixelRenderer(path, px_em, 1.0)
    R = tmp.layers('한', 0, 0)[0]
    ys = np.where(R.any(1))[0]
    return body_h * HANGUL_TO_KANJI / max(1, ys.max() - ys.min() + 1)


def make_renderer(fc, style, small):
    path = fc['file'] if os.path.isabs(fc['file']) else os.path.join(ROOT, fc['file'])
    jb = style['body']
    if fc.get('pixel_em'):
        blk = fc.get('block', 'match')
        blk = match_block(path, fc['pixel_em'], jb[3] - jb[1]) if blk == 'match' else float(blk)
        rend = PixelRenderer(path, fc['pixel_em'], blk)
    else:
        rend = Renderer(path, fc.get('weight', 400), jb[3] - jb[1], small, fc.get('scale', 1.0))
    from fontTools.ttLib import TTFont
    cmap = set(TTFont(path, lazy=True).getBestCmap())
    return rend, calibrate(rend, style), cmap


def quant(m):
    return np.clip(np.rint(m * 15), 0, 15).astype(np.uint16)


def add_glyphs(sf, chars, rend, style, calib=None):
    """append glyph tiles below the current atlas. `rend` is one renderer (with `calib`), or a list of
    (renderer, calib, cmap) tried in order: each character comes from the first font that has it."""
    chain = rend if isinstance(rend, list) else [(rend, calib, None)]
    tiles = []
    used = {}
    for ch in chars:
        pick = next((e for e in chain if e[2] is None or ord(ch) in e[2]), chain[-1])
        rend, calib = pick[0], pick[1]
        used[os.path.basename(rend.path)] = used.get(os.path.basename(rend.path), 0) + 1
        R, G, B, (ox, oy) = rend.layers(ch, style['outline'], style['shadow'])
        bb = bbox(B, 1 / 30)
        if bb is None:  # blank glyph (space-like)
            tiles.append((ch, None, None))
            continue
        x0, y0, x1, y1 = bb
        x0, y0 = max(0, x0 - 1), max(0, y0 - 1)
        tile = (quant(B[y0:y1 + 1, x0:x1 + 1]) << 12) | (quant(R[y0:y1 + 1, x0:x1 + 1]) << 8) | \
               (quant(G[y0:y1 + 1, x0:x1 + 1]) << 4) | quant(B[y0:y1 + 1, x0:x1 + 1])
        # pen space position: canvas -> game font coordinates through the 漢 calibration
        xoff = x0 - ox + calib[0]
        yoff = y0 - oy + calib[1]
        tiles.append((ch, tile, (xoff, yoff)))
    # shelf packing: first to the right of the old atlas (when widened), then below it
    area = sum((t.shape[0] + 2) * (t.shape[1] + 2) for _, t, _ in tiles if t is not None)
    neww = sf.w
    while (sf.h + area * 1.25 / neww) > 16000 and neww < 16384:
        neww *= 2
    placed = []
    x, y, rowh, xmin, ylimit = (sf.w + 1, 1, 0, sf.w + 1, sf.h) if neww > sf.w else (1, sf.h + 1, 0, 1, None)
    for ch, tile, off in tiles:
        if tile is None:
            placed.append((ch, None, None, None))
            continue
        th, tw = tile.shape
        if x + tw + 1 > neww:
            x, y, rowh = xmin, y + rowh + 2, 0
        if ylimit is not None and y + th + 1 > ylimit:
            x, y, rowh, xmin, ylimit = 1, sf.h + 1, 0, 1, None
        placed.append((ch, tile, off, (x, y)))
        x += tw + 2
        rowh = max(rowh, th)
    newh = max(sf.h, y + rowh + 2)
    if newh > 16384:
        raise SystemExit('atlas too tall: %d' % newh)
    px = np.zeros((newh, neww), np.uint16)
    px[:sf.h, :sf.w] = sf.px
    sf.w = neww
    have = {g[0] for g in sf.glyphs}
    for ch, tile, off, pos in placed:
        c = ord(ch)
        if c in have:
            continue
        if tile is None:
            sp = sf.glyph(0x20)
            if sp is not None:
                sf.glyphs.append([c] + sp[1:])
            else:  # no space in this font: transparent 1x1 at the atlas corner, a third of a full-width advance
                sf.glyphs.append([c, 0, 0, 1, 1, 0.0, 0.0, float(round(style['advance'] / 3) - 1)])
            continue
        th, tw = tile.shape
        px[pos[1]:pos[1] + th, pos[0]:pos[0] + tw] = tile
        xoff, yoff = off
        xadv = style['advance'] - xoff - tw
        sf.glyphs.append([c, pos[0], pos[1], pos[0] + tw, pos[1] + th, float(xoff), float(yoff), float(xadv)])
    sf.px, sf.h = px, newh
    return used


def narrow_space(sf, code, width):
    """turn `code` into an invisible glyph `width` font pixels wide (the Korean word space, see cc_text.narrow_spaces):
    a 1x1 transparent texel, x offset width-1 -> DirectXTK advance = width, OpenCross JP measure = width"""
    ys, xs = np.where((sf.px >> 12) == 0)
    x, y = int(xs[0]), int(ys[0])
    g = [code, x, y, x + 1, y + 1, float(width - 1), 0.0, 0.0]
    for i, old in enumerate(sf.glyphs):
        if old[0] == code:
            sf.glyphs[i] = g
            return
    sf.glyphs.append(g)


def calibrate(rend, style):
    """offset that moves the Korean font's 漢 body onto the game font's 漢 body (pen space)"""
    R, G, B, (ox, oy) = rend.layers(getattr(rend, 'ref', '漢'), style['outline'], style['shadow'])
    rb = bbox(R)
    jb = style['body']
    # align the body centres
    cx = (jb[0] + jb[2]) / 2 - ((rb[0] + rb[2]) / 2 - ox)
    cy = (jb[1] + jb[3]) / 2 - ((rb[1] + rb[3]) / 2 - oy)
    return (round(cx), round(cy))


# ---------------------------------------------------------------- characters

def ksx1001_hangul():
    out = []
    for hi in range(0xB0, 0xC9):
        for lo in range(0xA1, 0xFF):
            try:
                out.append(bytes([hi, lo]).decode('euc-kr'))
            except UnicodeDecodeError:
                pass
    return out


def needed_chars():
    """characters the Japanese slot can show: message files whole, column tables only their JP column"""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from cc_tables import TABLES, load
    s = set()
    for n in ('jp.csv', 'btel_jp.csv', 'mesgen.csv'):
        s |= set(open(os.path.join(LANG, n), encoding='utf-8-sig').read())
    for n in TABLES:
        if os.path.exists(os.path.join(LANG, n)):
            t = load(n, LANG)
            if 'JP' in t.header:
                j = t.col('JP')
                for row in t.rows[1:]:
                    s |= set(row[j]) if j < len(row) else set()
    return s


def preview(fonts, path):
    lines = ['저장하시겠습니까? 運命は、역시 이렇게 해님 얼굴을', '{세르주}「좋아, 결정이다! 잘 부탁해, 키드. ABC 123']
    rows = []
    for name, sf in fonts:
        canvas = []
        for text in lines:
            x, items, H = 0.0, [], int(sf.spacing)
            for ch in text:
                g = sf.glyph(ord(ch))
                if g is None:
                    x += 40
                    continue
                c, l, t, r, b, xo, yo, xa = g
                x += xo
                x = max(x, 0)
                items.append((int(x), int(yo), sf.px[t:b, l:r]))
                x += (r - l) + xa
            W = int(x) + 120
            img = np.full((H + 60, W, 3), (40, 70, 120), np.float32)
            for px_, py, tile in items:
                a = ((tile >> 12) & 15) / 15.0
                R = ((tile >> 8) & 15) / 15.0
                G = ((tile >> 4) & 15) / 15.0
                h, w = tile.shape
                h = min(h, img.shape[0] - py)
                if h <= 0:
                    continue
                sub = img[py:py + h, px_:px_ + w]
                shade = np.zeros(sub.shape)  # shadow black, outline dark, fill white
                col = R[:h, :, None] * 255 + (G[:h, :, None] - R[:h, :, None]).clip(0) * 20 + 0
                sub[:] = sub * (1 - a[:h, :, None]) + col * a[:h, :, None]
            canvas.append(img)
        W = max(c.shape[1] for c in canvas)
        block = np.concatenate([np.pad(c, ((0, 0), (0, W - c.shape[1]), (0, 0)), constant_values=30) for c in canvas])
        rows.append(block)
    W = max(r.shape[1] for r in rows)
    full = np.concatenate([np.pad(r, ((0, 8), (0, W - r.shape[1]), (0, 0)), constant_values=20) for r in rows])
    im = Image.fromarray(full.clip(0, 255).astype(np.uint8))
    im = im.resize((im.width // 2, im.height // 2), Image.LANCZOS)
    im.save(path)


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    cfg = dict(DEFAULT_CFG)
    if os.path.exists(CFG):
        cfg.update(json.load(open(CFG, encoding='utf-8')))
    need = needed_chars()
    if 'KSX1001_HANGUL' in cfg['extra_ranges']:
        need |= set(ksx1001_hangul())
    need = {c for c in need if c not in '\r\n\t' and ord(c) >= 0x20}
    src = zipfile.ZipFile(SRC)
    new = {}
    shown = []
    for name, fc in cfg['fonts'].items():
        sf = SpriteFont(src.read(name + '.spritefont'))
        missing = sorted(c for c in need if ord(c) not in sf.chars())
        style = measure(sf)
        small = name.startswith('small')
        chain = [make_renderer(fc, style, small), make_renderer(cfg['fallback_small' if small else 'fallback_large'], style, small)]
        h0, w0 = sf.h, sf.w
        used = add_glyphs(sf, missing, chain, style)
        nonhangul = [c for c in missing if not ('\uac00' <= c <= '\ud7a3')]
        r = chain[0][0]
        print('%-18s outline %d shadow %d adv %.2f | %s %s | +%d glyphs (%d non-Hangul) from %s | atlas %dx%d -> %dx%d' % (
            name, style['outline'], style['shadow'], style['advance'], os.path.basename(r.path),
            'size %.1f' % r.size if not isinstance(r, PixelRenderer) else '%dpx x%.2f' % (r.size, r.block),
            len(missing), len(nonhangul), used, w0, h0, sf.w, sf.h))
        narrow_space(sf, ord(']'), cfg.get('narrow_space', 32))
        new[name + '.spritefont'] = sf.dump()
        if name in ('large_font_kb_70', 'small_font_kb_70', 'large_font_kt_70'):
            shown.append((name, sf))
    os.makedirs(REP, exist_ok=True)
    preview(shown, os.path.join(REP, 'font_preview.png'))
    with zipfile.ZipFile(OUT + '.tmp', 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as dst:
        for info in src.infolist():
            data = new.get(info.filename)
            if data is None:
                data = src.read(info.filename)
            zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
            zi.compress_type = info.compress_type
            zi.external_attr = info.external_attr
            dst.writestr(zi, data)
    os.replace(OUT + '.tmp', OUT)
    print('wrote', OUT, os.path.getsize(OUT))


if __name__ == '__main__':
    main()
