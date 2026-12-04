# -*- coding: utf-8 -*-
"""Korean opening poem for a01op_jp (OpenCross plays mods/<mod>/a01op_jp.mp4).

Frames 250..870 of the six language versions are decoded to work/movie/poem/<lang>/f%03d.png (f000 = frame 250, frames
counted from 1 as the RAD converter does). The poem is static on screen (black letters with a white outline) over a
slowly moving background, in two stanzas.

  1. Per stanza and language, the text area: letter and outline pixels (that differ from another language) over a few
     frames of the stanza, grown by the soft edge.
  2. Under the Japanese text area each pixel takes the mean of the languages with no text there; the pixels every
     language covers are filled by diffusion (warm-started from the previous frame, so the fill does not flicker).
  3. Each Japanese line's opacity per frame is measured on its dark letter pixels against that background, and the
     Korean line (hospi0's cc_movie_001) is drawn at the Japanese line's place with that opacity.

  python -I tools/movie_poem.py analyze             -> build/report/poem_*.png, poem_lines.json
  python -I tools/movie_poem.py render [from to]    -> work/movie/kr/k%04d.png (movie frame numbers)
  python -I tools/movie_poem.py sheet               -> build/report/poem_sheet.png (before / after)
"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POEM = os.path.join(ROOT, 'work', 'movie', 'poem')
OUT = os.path.join(ROOT, 'work', 'movie', 'kr')
REPORT = os.path.join(ROOT, 'build', 'report')
LANGS = ['jp', 'en', 'fr', 'it', 'de', 'es']   # the movies say de where the guides say du
FIRST, LAST = 250, 870
# stanza frame ranges and the frames whose text (in every language) makes up its text area
STANZAS = [dict(frames=(250, 545), refs=(262, 300, 340, 380, 420, 450, 480, 505), full=(440, 460, 480, 500)),
           dict(frames=(546, 870), refs=(580, 620, 650, 690, 730, 780, 800, 820), full=(785, 795, 805, 812))]
# `full`: frames where every line of the stanza shows in every language; the background moves between them
FONT = r'C:\Windows\Fonts\NotoSerifKR-VF.ttf'
FONT_WEIGHT = 900
# hospi0's table: the hospi0 submodule (git submodule update --init), else a copy in ps1/tsv
KO = next((p for p in (os.path.join(ROOT, 'hospi0', 'my files', 'tsv', 'cc_movie_001.tsv'),
                       os.path.join(ROOT, 'ps1', 'tsv', 'cc_movie_001.tsv')) if os.path.isfile(p)),
          os.path.join(ROOT, 'hospi0', 'my files', 'tsv', 'cc_movie_001.tsv'))


def load(lang, frame):
    return np.asarray(Image.open(os.path.join(POEM, lang, 'f%03d.png' % (frame - FIRST))).convert('RGB')).astype(np.int16)


def maxf(m, k):
    return np.asarray(Image.fromarray(m.astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(k))) > 0


def text_pixels(frames):
    """per language: letter (dark) and outline (white) pixels where it agrees with no other language (the background
    is the same picture in all six, so a background pixel agrees with every language that has no text there)"""
    out = {}
    for l, a in frames.items():
        odd = np.ones(a.shape[:2], bool)
        for k, b in frames.items():
            if k != l:
                odd &= np.abs(a - b).max(-1) > 40
        out[l] = ((a.max(-1) < 80) | (a.min(-1) > 180)) & odd
    return out


def minf(m, k):
    return np.asarray(Image.fromarray(m.astype(np.uint8) * 255).filter(ImageFilter.MinFilter(k))) > 0


def stanza_areas(st, grow=9):
    """per language: union of its text pixels over the stanza's reference frames, grown by the soft edge.
    A Western language's text is also looked for among the Western languages alone: where its letters sit on the
    Japanese letters they agree with them and are not 'odd' among all six (the Italian '...' under a Japanese は).
    The Japanese area also takes every pixel near its text that differs from the other languages' clean background,
    and the pixels near its text that no other language shows clean (they are filled, never kept)."""
    acc = None
    frames = []
    west = LANGS[1:]
    for fr in st['refs']:
        fs = {l: load(l, fr) for l in LANGS}
        frames.append(fs)
        tp = text_pixels(fs)
        tw = text_pixels({l: fs[l] for l in west})
        for l in west:
            tp[l] |= tw[l]
        acc = tp if acc is None else {l: acc[l] | tp[l] for l in LANGS}
    # static: black letter or white outline in every frame of `full` while the background moves under it; this finds
    # letters that coincide with other languages' letters
    dark = {l: None for l in LANGS}
    white = {l: None for l in LANGS}
    for fr in st['full']:
        for l in LANGS:
            a = load(l, fr)
            d, w = a.max(-1) < 70, a.min(-1) > 190
            dark[l] = d if dark[l] is None else dark[l] & d
            white[l] = w if white[l] is None else white[l] & w
    for l in LANGS:
        acc[l] |= (dark[l] | white[l]) & maxf(acc[l], 31)   # only next to its own text: not dark corners or the lamp
    areas = {l: maxf(acc[l], grow) for l in LANGS}
    clean = np.stack([~areas[l] for l in west]).astype(np.float32)
    known = clean.sum(0) > 0
    near = maxf(acc['jp'], 25)
    extra = np.zeros(near.shape, bool)
    for fs in frames:
        others = np.stack([fs[l] for l in west]).astype(np.float32)
        bg = (others * clean[..., None]).sum(0) / np.maximum(clean.sum(0), 1)[..., None]
        extra |= near & known & (np.abs(fs['jp'] - bg).max(-1) > 40)
    areas['jp'] = maxf(acc['jp'] | extra, grow) | (maxf(acc['jp'], 15) & ~known)
    return areas


def jp_lines(st, area):
    """Japanese line boxes of a stanza: row bands of its dark letter pixels at the reference frames"""
    dark = np.zeros(area.shape, bool)
    for fr in st['refs']:
        fs = {l: load(l, fr) for l in LANGS}
        tp = text_pixels(fs)['jp']
        dark |= tp & (fs['jp'].max(-1) < 70)
    prof = dark.sum(1)
    rows = prof > 3
    bands, y = [], 0
    H = len(rows)
    while y < H:
        if rows[y]:
            y0 = y
            while y < H and (rows[y] or (y + 3 < H and rows[y + 1:y + 4].any())):
                y += 1
            if y - y0 > 12:
                # columns: drop stray specks, keep the span holding 99.6 % of the line's letter pixels
                cs = np.cumsum(dark[y0:y].sum(0))
                left = int(np.searchsorted(cs, cs[-1] * 0.002))
                right = int(np.searchsorted(cs, cs[-1] * 0.998)) + 1
                bands.append(dict(top=int(y0), bottom=int(y), left=left, right=right))
        y += 1
    return bands, dark


def analyze():
    os.makedirs(REPORT, exist_ok=True)
    info = []
    for si, st in enumerate(STANZAS):
        areas = stanza_areas(st)
        F = areas['jp']
        known = np.zeros(F.shape, bool)
        for l in LANGS[1:]:
            known |= ~areas[l]
        U = F & ~known
        bands, dark = jp_lines(st, F)
        print('stanza %d: JP area %d px, other-language background for %d px, %d px to fill; %d lines' %
              (si + 1, F.sum(), (F & known).sum(), U.sum(), len(bands)))
        for b in bands:
            print('   line rows %d-%d cols %d-%d' % (b['top'], b['bottom'], b['left'], b['right']))
        ref = load('jp', st['refs'][-3]).astype(np.uint8)
        vis = ref.copy()
        vis[F & known] = (vis[F & known] * 0.4 + np.array([0, 200, 0]) * 0.6).astype(np.uint8)
        vis[U] = (255, 0, 0)
        im = Image.fromarray(vis)
        d = ImageDraw.Draw(im)
        for b in bands:
            d.rectangle((b['left'], b['top'], b['right'], b['bottom']), outline=(255, 255, 0))
        im.resize((640, 480)).save(os.path.join(REPORT, 'poem_stanza%d.png' % (si + 1)))
        info.append(dict(lines=bands))
        np.save(os.path.join(POEM, 'stanza%d_areas.npy' % (si + 1)), np.stack([areas[l] for l in LANGS]))
        np.save(os.path.join(POEM, 'stanza%d_dark.npy' % (si + 1)), dark)
    with open(os.path.join(POEM, 'poem_lines.json'), 'w') as f:
        json.dump(info, f, indent=1)


def korean_lines():
    rows = [l.rstrip('\n').split('\t') for l in open(KO, encoding='utf-8')][1:]
    return [r[5] for r in rows if len(r) > 5]


def font(size):
    f = ImageFont.truetype(FONT, size)
    try:
        f.set_variation_by_axes([FONT_WEIGHT])
    except Exception:
        pass
    return f


def line_layer(text, band, size, W, H, stroke=4):
    """RGBA layer of one Korean line: black letters, white outline; ink left at the Japanese line's left, the Hangul
    ink centred on the Japanese line's letters"""
    f = font(size)
    l, t, r, b = f.getbbox(text, anchor='ls')
    ht, hb = f.getbbox('한', anchor='ls')[1::2]
    x = band['left'] - l
    y = (band['top'] + band['bottom']) / 2 - (ht + hb) / 2
    outline = Image.new('L', (W, H), 0)
    ImageDraw.Draw(outline).text((x, y), text, font=f, anchor='ls', fill=255, stroke_width=stroke, stroke_fill=255)
    fill = Image.new('L', (W, H), 0)
    ImageDraw.Draw(fill).text((x, y), text, font=f, anchor='ls', fill=255)
    a = np.asarray(outline.filter(ImageFilter.GaussianBlur(0.6))).astype(np.float32) / 255
    k = np.asarray(fill).astype(np.float32) / 255
    rgb = np.repeat((1 - k)[..., None] * 255, 3, -1)         # white outline, black letters (k blends the edge)
    rgb[..., :] = rgb * 1.0 + np.array([12, 10, 10]) * k[..., None]
    ys, xs = np.nonzero(a > 0)
    box = (ys.min(), ys.max() + 1, xs.min(), xs.max() + 1)   # the layer is kept as this crop
    y0, y1, x0, x1 = box
    return rgb[y0:y1, x0:x1], a[y0:y1, x0:x1], box


def diffuse(img, U, iters, box):
    """harmonic fill of U inside box (y0, y1, x0, x1) by Jacobi sweeps, img float32 in place"""
    y0, y1, x0, x1 = box
    sub = img[y0:y1, x0:x1]            # a view: updated in place
    u = U[y0 + 1:y1 - 1, x0 + 1:x1 - 1]
    for _ in range(iters):
        avg = (sub[:-2, 1:-1] + sub[2:, 1:-1] + sub[1:-1, :-2] + sub[1:-1, 2:]) * 0.25
        sub[1:-1, 1:-1][u] = avg[u]


def pick_size(info, ko, right_limit=1235, target=0.9):
    """one font size for the whole poem: Hangul ink `target` x the Japanese letter height, smaller if the longest
    Korean line would run past right_limit"""
    bands = [b for s in info for b in s['lines']]
    jp_h = np.median([b['bottom'] - b['top'] for b in bands])
    f = font(100)
    t, b = f.getbbox('한글', anchor='ls')[1::2]
    size = int(jp_h * target * 100 / (b - t))
    while size > 30:
        f = font(size)
        if all(b['left'] + f.getbbox(k, anchor='ls')[2] - f.getbbox(k, anchor='ls')[0] <= right_limit
               for b, k in zip(bands, ko)):
            break
        size -= 1
    return size


def render(first=FIRST, last=LAST):
    global SIZE
    os.makedirs(OUT, exist_ok=True)
    info = json.load(open(os.path.join(POEM, 'poem_lines.json')))
    ko = korean_lines()
    W, H = 1280, 960
    SIZE = pick_size(info, ko)
    stanzas = []
    k = 0
    for si, st in enumerate(STANZAS):
        areas = np.load(os.path.join(POEM, 'stanza%d_areas.npy' % (si + 1)))
        dark = np.load(os.path.join(POEM, 'stanza%d_dark.npy' % (si + 1)))
        F = areas[0]
        clean = ~areas[1:]                       # (5, H, W): the other languages with no text there
        known = clean.any(0)
        U = F & ~known
        ys, xs = np.nonzero(maxf(U, 5))
        box = (max(0, ys.min() - 2), min(H, ys.max() + 3), max(0, xs.min() - 2), min(W, xs.max() + 3))
        lines = []
        size = SIZE
        # each pixel of the Japanese area belongs to the line whose band centre is nearest (by row)
        centres = np.array([(b['top'] + b['bottom']) / 2 for b in info[si]['lines']])
        owner = np.abs(np.arange(H)[:, None] - centres[None, :]).argmin(1)
        for i, b in enumerate(info[si]['lines']):
            m = np.zeros((H, W), bool)
            m[b['top']:b['bottom'], b['left']:b['right']] = True
            rgb, a, lbox = line_layer(ko[k], b, size, W, H)
            lines.append(dict(band=b, ink=dark & m, rgb=rgb, a=a, text=ko[k], box=lbox,
                              F=F & (owner == i)[:, None]))
            k += 1
        fy, fx = np.nonzero(F)
        fbox = (fy.min(), fy.max() + 1, fx.min(), fx.max() + 1)
        stanzas.append(dict(F=F, clean=clean.astype(np.float32), known=known, U=U, box=box, lines=lines, size=size,
                            fbox=fbox))
        print('stanza %d: font %d px, %d px to fill in box %s' % (si + 1, size, U.sum(), box))
    curves = {}
    prev = {}
    for fr in range(first, last + 1):
        si = 0 if fr <= STANZAS[0]['frames'][1] else 1
        S = stanzas[si]
        fs = {l: load(l, fr).astype(np.float32) for l in LANGS}
        jp = fs['jp']
        y0, y1, x0, x1 = S['fbox']
        others = np.stack([fs[l][y0:y1, x0:x1] for l in LANGS[1:]])
        w = S['clean'][:, y0:y1, x0:x1]
        cnt = np.maximum(w.sum(0), 1e-6)
        bg = jp.copy()
        mean = (others * w[..., None]).sum(0) / cnt[..., None]
        kn = S['known'][y0:y1, x0:x1]
        bg[y0:y1, x0:x1][kn] = mean[kn]
        if si in prev:
            bg[S['U']] = prev[si][S['U']]
            diffuse(bg, S['U'], 40, S['box'])
        else:
            bg[S['U']] = bg[S['known'] & maxf(S['U'], 9)].mean(0)
            diffuse(bg, S['U'], 600, S['box'])
        prev[si] = bg.copy()
        # each Japanese line's opacity: how far its letter pixels have gone from the background towards black
        lb, lj = bg.mean(-1), jp.mean(-1)
        alphas = []
        for L in S['lines']:
            m = L['ink']
            a = np.median(np.clip((lb[m] - lj[m]) / np.maximum(lb[m] - 18, 20), 0, 1.2))
            alphas.append(float(a))
        curves[fr] = alphas
        # only the lines on screen take the rebuilt background (elsewhere the Japanese frame is already clean), blended
        # in with the line's opacity: a nearly gone line keeps the original pixels instead of showing the filled patch
        # that its faint Korean text would not cover
        out = jp.copy()
        for L, a in zip(S['lines'], alphas):
            w = min(1.0, max(0.0, (a - 0.02) / 0.33))
            if w > 0:
                m = L['F']
                out[m] = bg[m] * w + jp[m] * (1 - w)
        for L, a in zip(S['lines'], alphas):
            a = min(1.0, max(0.0, (a - 0.04) / 0.92))
            if a <= 0:
                continue
            ly0, ly1, lx0, lx1 = L['box']
            A = L['a'][..., None] * a
            out[ly0:ly1, lx0:lx1] = out[ly0:ly1, lx0:lx1] * (1 - A) + L['rgb'] * A
        Image.fromarray(np.clip(out + 0.5, 0, 255).astype(np.uint8)).save(os.path.join(OUT, 'k%04d.png' % fr))
        if fr % 25 == 0:
            print('frame %d  alphas %s' % (fr, ' '.join('%.2f' % a for a in alphas)))
    path = os.path.join(POEM, 'alpha_curves.json')
    old = {int(k): v for k, v in json.load(open(path)).items()} if os.path.exists(path) else {}
    old.update(curves)
    json.dump({str(k): old[k] for k in sorted(old)}, open(path, 'w'))


def fades(lo=0.02, hi=0.45, pad=2):
    """re-render the frames where a line is fading (alpha_curves.json from a full render), range by range"""
    curves = {int(k): v for k, v in json.load(open(os.path.join(POEM, 'alpha_curves.json'))).items()}
    frames = sorted(f for f, a in curves.items() if any(lo < x < hi for x in a))
    ranges = []
    for f in frames:
        if ranges and f - pad <= ranges[-1][1] + 1:
            ranges[-1][1] = f + pad
        else:
            ranges.append([max(FIRST, f - pad), f + pad])
    print('fade ranges:', ranges)
    for a, b in ranges:
        render(a, min(b, LAST))


def sheet(frames=(262, 300, 360, 400, 450, 505, 580, 650, 700, 790, 830)):
    tiles = []
    for fr in frames:
        a = Image.open(os.path.join(POEM, 'jp', 'f%03d.png' % (fr - FIRST))).convert('RGB').resize((480, 360))
        b = Image.open(os.path.join(OUT, 'k%04d.png' % fr)).convert('RGB').resize((480, 360))
        t = Image.new('RGB', (968, 380), (20, 20, 20))
        t.paste(a, (0, 20)); t.paste(b, (488, 20))
        ImageDraw.Draw(t).text((4, 3), 'frame %d' % fr, fill=(255, 220, 120))
        tiles.append(t)
    s = Image.new('RGB', (968 * 2, 380 * ((len(tiles) + 1) // 2)), (20, 20, 20))
    for i, t in enumerate(tiles):
        s.paste(t, ((i % 2) * 968, (i // 2) * 380))
    p = os.path.join(REPORT, 'poem_sheet.png')
    s.save(p)
    print(p)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'analyze'
    if cmd == 'analyze':
        analyze()
    elif cmd == 'render':
        render(*[int(a) for a in sys.argv[2:4]])
    elif cmd == 'fades':
        fades()
    elif cmd == 'sheet':
        sheet(*[tuple(int(a) for a in sys.argv[2:])] if len(sys.argv) > 2 else ())
