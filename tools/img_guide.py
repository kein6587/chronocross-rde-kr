# -*- coding: utf-8 -*-
"""Korean versions of the start-up control guides (hd.dat userguide/steampad_jp.png, steamkey_jp.png).

Japanese label pixels = where the JP image differs from the median of all six language versions (the other languages
put different text in different places). Those pixels are inpainted from the panel around them and the Korean label is
drawn over the same spot, left-aligned like the original.

  python -I tools/img_guide.py regions <name>    -> build/report/guide_<name>_regions.png (numbered label boxes)
  python -I tools/img_guide.py build             -> build/hd/userguide/<name>_jp.png + preview
"""
import io, os, sys, zipfile
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HD = r'C:\Program Files (x86)\Steam\steamapps\common\CHRONO CROSS  THE RADICAL DREAMERS EDITION\data\hd.dat'
LANGS = ['jp', 'en', 'fr', 'it', 'du', 'es']


def load_all(z, name):
    out = {}
    for l in LANGS:
        n = 'userguide/%s_%s.png' % (name, l)
        if n in z.namelist():
            out[l] = np.asarray(Image.open(io.BytesIO(z.read(n))).convert('RGBA')).astype(np.int16)
    return out


def jp_mask(imgs, th=60):
    stack = np.stack([imgs[l][..., :3] for l in imgs])
    med = np.median(stack, 0)
    diff = np.abs(imgs['jp'][..., :3] - med).max(-1)
    return diff > th


def regions(mask, grow=9, min_px=40):
    """label boxes: dilate the mask so the characters of one label merge, then connected components (BFS on a coarse grid)"""
    m = Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(grow))
    a = np.asarray(m) > 0
    H, W = a.shape
    seen = np.zeros_like(a)
    boxes = []
    ys, xs = np.nonzero(a)
    for y0, x0 in zip(ys, xs):
        if seen[y0, x0]:
            continue
        stack = [(y0, x0)]
        seen[y0, x0] = True
        x1 = x2 = x0
        y1 = y2 = y0
        n = 0
        while stack:
            y, x = stack.pop()
            n += 1
            x1, x2, y1, y2 = min(x1, x), max(x2, x), min(y1, y), max(y2, y)
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                yy, xx = y + dy, x + dx
                if 0 <= yy < H and 0 <= xx < W and a[yy, xx] and not seen[yy, xx]:
                    seen[yy, xx] = True
                    stack.append((yy, xx))
        inner = mask[y1:y2 + 1, x1:x2 + 1].sum()
        if inner >= min_px:
            boxes.append((x1, y1, x2 + 1, y2 + 1))
    boxes.sort(key=lambda b: (round(b[1] / 20), b[0]))
    return boxes


def show_regions(name):
    z = zipfile.ZipFile(HD)
    imgs = load_all(z, name)
    mask = jp_mask(imgs)
    boxes = regions(mask)
    im = Image.fromarray(imgs['jp'].astype(np.uint8), 'RGBA').convert('RGB')
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(r'C:\Windows\Fonts\malgunbd.ttf', 22)
    for i, b in enumerate(boxes):
        d.rectangle(b, outline=(255, 0, 0), width=2)
        d.text((b[0], b[1] - 24), str(i), fill=(255, 255, 0), font=f, stroke_width=2, stroke_fill=(0, 0, 0))
    out = os.path.join(ROOT, 'build', 'report', 'guide_%s_regions.png' % name)
    im.resize((im.width * 2 // 3, im.height * 2 // 3), Image.LANCZOS).save(out)
    print(name, len(boxes), 'regions; langs', list(imgs), '->', out)
    for i, b in enumerate(boxes):
        print('  %2d %s %dx%d' % (i, b, b[2] - b[0], b[3] - b[1]))


# region index (detection order above) -> Korean label; tuples merge several regions into one label
LABELS = {
    'steampad': [(0, '컨트롤러 조작'), (1, '필드'), (2, '이동 / 선택'), ((3, 4), '대화 / 결정'), (5, '일시정지'),
                 (6, '달리기 / 취소'), (7, '선두 캐릭터 변경'), (8, '시나리오 아이템'), (9, '느리게 재생'), (10, '메뉴'),
                 (11, '빨리 감기'), (12, '전투'), (13, '결정'), (14, '인카운트 회피'), (15, '취소'), (16, '전투 강화'),
                 (17, '조작 캐릭터 변경'), (18, '자동 전투'), (19, '시점 변경'), (20, 'ESC 메뉴'),
                 (21, '조작은 메뉴 화면의 커스터마이즈에서 바꿀 수 있습니다.')],
    'steamkey': [(0, '키보드 조작'), (1, '느리게 재생'), (2, '이동 / 선택'), (3, '빨리 감기'), (4, '대화 / 결정'),
                 (5, '인카운트 회피'), (6, '달리기 / 취소'), (7, '전투 강화'),
                 (8, '시나리오 아이템 선택(필드)\n/ 조작 캐릭터 변경(전투)'), (9, '자동 전투'),
                 (10, '메뉴(필드)\n/ 시점 변경(전투)'), (11, 'ESC 메뉴'), (12, '일시정지'), (13, '선두 캐릭터 변경'),
                 (14, '조작은 ESC 메뉴의 키보드 키 바인딩에서 바꿀 수 있습니다.')],
}
RIGHT_ALIGNED = {('steampad', 21), ('steamkey', 14)}
FONT_PANEL = r'C:\Windows\Fonts\NanumSquareRoundB.ttf'   # dark text with a white glow on the light panels
FONT_MAP = r'C:\Windows\Fonts\NanumSquareRoundEB.ttf'    # white text with a black outline on the map
JP_INK_EM = 0.90      # Japanese ink height / font size (kanji fill ~90 % of the em)
KO_EM_SCALE = 0.95    # NanumSquareRound's Hangul body is large: a slightly smaller em than the Japanese one


def maxf(m, k):
    return np.asarray(Image.fromarray(m.astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(k))) > 0


def minf(m, k):
    return np.asarray(Image.fromarray(m.astype(np.uint8) * 255).filter(ImageFilter.MinFilter(k))) > 0


def shift(m, dy, dx):
    out = np.zeros_like(m)
    out[dy:, dx:] = m[:m.shape[0] - dy, :m.shape[1] - dx]
    return out


def ink(c, light):
    """label fill pixels: the dark text on the light panels, the white text on the map"""
    return c.max(-1) < 120 if light else c.min(-1) > 200


def label_area(m, light):
    """label fill -> the whole label: the white glow around panel text reaches ~9 px, the black outline + soft glow of
    the map text ~8 px (measured on French text past the end of the Japanese one)"""
    return maxf(m, 19) if light else maxf(m, 17)


def frame_lines(img, th=180, run=61):
    """the thin white frame lines (long straight bright runs) as (horizontal, vertical) masks: never copied into a label"""
    b = img.min(-1) > th
    # thin: not bright 5 px to both sides across the line (the light panels are bright areas, not lines)
    th_h = b & ~np.roll(b, 5, 0) & ~np.roll(b, -5, 0)
    th_v = b & ~np.roll(b, 5, 1) & ~np.roll(b, -5, 1)
    k = np.ones(run, np.float32) / run
    hor = np.apply_along_axis(lambda r: np.convolve(r, k, 'same'), 1, th_h.astype(np.float32)) > 0.9
    ver = np.apply_along_axis(lambda c: np.convolve(c, k, 'same'), 0, th_v.astype(np.float32)) > 0.9
    return maxf(hor & th_h, 7), maxf(ver & th_v, 7)


PATCH, SEARCH = 9, (10, 90)   # patch fill: patch size, source band (dy, dx) radius


def box_sum(a, k):
    h = k // 2
    p = np.pad(a, ((h + 1, h), (h + 1, h)))
    c = p.cumsum(0).cumsum(1)
    return c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]


def exemplar_fill(img, U, bad=None, patch=9, search=(10, 90)):
    """Fill U (bool) in img (h,w,3 float) Criminisi-style: take the front pixel whose patch is the most known, copy the
    unknown part of it from the best matching fully-known patch nearby (sum of squared differences over the known part).
    Sources come from a flat band (search = (dy, dx) radius) so lines above or below a label (the frame) are not copied
    into it. `bad` pixels are neither filled nor used. The filled pixels get a light blur against patch seams."""
    from numpy.lib.stride_tricks import sliding_window_view
    h = patch // 2
    H, W = U.shape
    bad = np.zeros_like(U) if bad is None else bad & ~U
    img = np.where((U | bad)[..., None], 0, img).astype(np.float32)
    U = U.copy()
    known = ~U & ~bad
    valid = minf(known, patch)
    valid[:h] = valid[H - h:] = False
    valid[:, :h] = valid[:, W - h:] = False
    if not valid.any():
        raise ValueError('no source patches')
    conf = known.astype(np.float32)
    todo = U.copy()
    while U.any():
        nb = np.zeros_like(U)
        nb[1:] |= known[:-1]
        nb[:-1] |= known[1:]
        nb[:, 1:] |= known[:, :-1]
        nb[:, :-1] |= known[:, 1:]
        ys, xs = np.nonzero(U & nb)
        if not len(ys):
            img[U] = img[known].mean(0)  # cut off from every known pixel: flat fill
            break
        pr = box_sum(conf, patch)[ys, xs]
        i = int(np.argmax(pr))
        y = min(max(int(ys[i]), h), H - 1 - h)
        x = min(max(int(xs[i]), h), W - 1 - h)
        T = img[y - h:y + h + 1, x - h:x + h + 1]
        M = known[y - h:y + h + 1, x - h:x + h + 1]
        ry, rx = search
        while True:
            y0, y1 = max(h, y - ry), min(H - 1 - h, y + ry)
            x0, x1 = max(h, x - rx), min(W - 1 - h, x + rx)
            v = valid[y0:y1 + 1, x0:x1 + 1]
            if v.any() or ry > 8 * search[0]:
                break
            ry, rx = ry * 2, rx * 2
        reg = img[y0 - h:y1 + h + 1, x0 - h:x1 + h + 1]
        win = sliding_window_view(reg, (patch, patch), axis=(0, 1))
        d = (((win - T.transpose(2, 0, 1)[None, None]) ** 2) * M[None, None, None]).sum(axis=(2, 3, 4))
        d = np.where(v, d, np.inf)
        sy, sx = np.unravel_index(int(np.argmin(d)), d.shape)
        S = img[sy + y0 - h:sy + y0 + h + 1, sx + x0 - h:sx + x0 + h + 1]
        fill = U[y - h:y + h + 1, x - h:x + h + 1].copy()
        img[y - h:y + h + 1, x - h:x + h + 1][fill] = S[fill]
        conf[y - h:y + h + 1, x - h:x + h + 1][fill] = pr[i] / (patch * patch)
        U[y - h:y + h + 1, x - h:x + h + 1][fill] = False
        known[y - h:y + h + 1, x - h:x + h + 1][fill] = True
    soft = np.asarray(Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.9)))
    img[todo] = soft[todo]
    return img


def row_extent(m):
    """first/last row of a fill mask, ignoring nearly empty rows"""
    prof = m.sum(1)
    rows = np.where(prof >= max(1, 0.05 * prof.max()))[0]
    return rows.min(), rows.max()


def hangul_size(font_path, ink_h):
    """the Japanese font size (from its ink height), scaled for NanumSquareRound"""
    return max(10, int(round(ink_h / JP_INK_EM * KO_EM_SCALE)))


def draw_label(base, text, font_path, size, x, cy, right, light):
    """draw one line with its ink left (or right) edge at x and the Hangul ink centred on cy"""
    f = ImageFont.truetype(font_path, size)
    l, t, r, b = f.getbbox(text, anchor='ls')
    ht, hb = f.getbbox('한', anchor='ls')[1::2]
    ox = (x - r) if right else (x - l)
    oy = cy - (ht + hb) / 2
    W, H = base.size
    full = (0, 0, W, H)
    layer = Image.new('L', (W, H), 0)
    ImageDraw.Draw(layer).text((ox, oy), text, font=f, anchor='ls', fill=255)
    if light:
        glow = layer.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(1.6))
        base.paste((255, 255, 255), full, glow.point(lambda v: int(v * 0.85)))
        base.paste((24, 24, 28), full, layer)
    else:
        sw = max(2, int(round(size * 0.075)))
        outline = Image.new('L', (W, H), 0)
        ImageDraw.Draw(outline).text((ox, oy), text, font=f, anchor='ls', fill=255, stroke_width=sw, stroke_fill=255)
        shadow = Image.new('L', (W, H), 0)
        shadow.paste(outline, (4, 4))
        shadow = shadow.filter(ImageFilter.GaussianBlur(3)).point(lambda v: int(v * 0.7))
        base.paste((0, 0, 0), full, shadow)
        base.paste((8, 8, 10), full, outline)
        base.paste((255, 255, 255), full, layer)


def build_one(z, name, draw=True):
    """Korean guide image + the original Japanese one.

    Per label: each language's label area (fill colour that differs from another language, grown by glow / outline /
    shadow) inside a zone around the Japanese label. A pixel the Japanese label covers takes the median of the
    languages that are clean there (the background is pixel-identical in all six); pixels every language covers get a
    patch fill. The Korean label is drawn where the Japanese ink was, Hangul ink as tall as the Japanese ink."""
    import warnings
    imgs = load_all(z, name)
    jp = imgs['jp'][..., :3]
    H, W = jp.shape[:2]
    boxes = regions(jp_mask(imgs))
    out = jp.astype(np.float32).copy()
    U_all = np.zeros((H, W), bool)
    n_bg = 0
    jobs = []
    for idx, ko in LABELS[name]:
        ids = idx if isinstance(idx, tuple) else (idx,)
        bx = [boxes[i] for i in ids]
        x1, y1, x2, y2 = (min(b[0] for b in bx), min(b[1] for b in bx), max(b[2] for b in bx), max(b[3] for b in bx))
        ring = np.concatenate([jp[max(0, y1 - 8):y1 - 2, x1:x2].reshape(-1, 3), jp[y2 + 2:y2 + 8, x1:x2].reshape(-1, 3)])
        light = ring.mean() > 150
        zx1, zy1, zx2, zy2 = max(0, x1 - 24), max(0, y1 - 24), min(W, x2 + 24), min(H, y2 + 24)
        crops = {l: imgs[l][zy1:zy2, zx1:zx2, :3].astype(np.float32) for l in imgs}
        areas, fills = {}, {}
        for l, c in crops.items():
            diff = np.zeros(c.shape[:2], bool)
            for k, dk in crops.items():
                if k != l:
                    diff |= np.abs(c - dk).max(-1) > 40
            fills[l] = ink(c, light) & diff
            areas[l] = label_area(fills[l], light)
        langs = list(crops)
        stack = np.stack([crops[l] for l in langs])
        clean = np.stack([~areas[l] for l in langs])
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            bg = np.nanmedian(np.where(clean[..., None], stack, np.nan), axis=0)
        known = clean.any(0)
        jc = crops['jp']
        F = areas['jp'] | (known & (np.abs(jc - np.nan_to_num(bg)).max(-1) > 6))
        F = maxf(F, 3)
        put = F & known
        out[zy1:zy2, zx1:zx2][put] = bg[put]
        n_bg += int(put.sum())
        U_all[zy1:zy2, zx1:zx2] |= F & ~known
        fy, fx = np.nonzero(fills['jp'])
        jobs.append(dict(idx=ids[0], lines=ko.split('\n'), light=light, fill=fills['jp'], zone=(zx1, zy1),
                         left=zx1 + fx.min(), right=zx1 + fx.max() + 1))
    # where every language has text: patch fill, one label at a time on a crop around it
    print('  %s: %d px from other languages, %d px patch-filled' % (name, n_bg, int(U_all.sum())))
    fh, fv = frame_lines(jp)
    m = PATCH // 2 + max(SEARCH) + 8
    for j in jobs:
        zx1, zy1 = j['zone']
        zh, zw = j['fill'].shape
        sub = U_all[zy1:zy1 + zh, zx1:zx1 + zw].copy()
        if not sub.any():
            continue
        cy1, cx1 = max(0, zy1 - m), max(0, zx1 - m)
        cy2, cx2 = min(H, zy1 + zh + m), min(W, zx1 + zw + m)
        Uc = np.zeros((cy2 - cy1, cx2 - cx1), bool)
        Uc[zy1 - cy1:zy1 - cy1 + zh, zx1 - cx1:zx1 - cx1 + zw] = sub
        # other labels' unfilled pixels and the frame lines in the crop are not sources
        other = (U_all[cy1:cy2, cx1:cx2] & ~Uc) | fh[cy1:cy2, cx1:cx2] | fv[cy1:cy2, cx1:cx2]
        filled = exemplar_fill(out[cy1:cy2, cx1:cx2], Uc, other, PATCH, SEARCH)
        out[cy1:cy2, cx1:cx2][Uc] = filled[Uc]
        U_all[zy1:zy1 + zh, zx1:zx1 + zw] &= ~sub
    if not draw:
        return Image.fromarray(jp.astype(np.uint8), 'RGB'), Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), 'RGB')
    # Korean labels
    panel_h = np.median([np.subtract(*row_extent(j['fill'])[::-1]) + 1 for j in jobs if j['light'] and len(j['lines']) == 1])
    im = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), 'RGB')
    for j in jobs:
        top, bot = row_extent(j['fill'])
        top += j['zone'][1]
        bot += j['zone'][1]
        n = len(j['lines'])
        if j['light']:
            ink_h = panel_h
            font = FONT_PANEL
        else:
            ink_h = (bot - top + 1) if n == 1 else panel_h
            font = FONT_MAP
        size = hangul_size(font, ink_h)
        pitch = (bot - top + 1 - ink_h) / (n - 1) if n > 1 else 0
        right = (name, j['idx']) in RIGHT_ALIGNED
        for k, line in enumerate(j['lines']):
            cy = top + ink_h / 2 + k * pitch
            draw_label(im, line, font, size, j['right'] if right else j['left'], cy, right, j['light'])
    return Image.fromarray(jp.astype(np.uint8), 'RGB'), im


def build():
    z = zipfile.ZipFile(HD)
    previews = []
    for name in LABELS:
        before, after = build_one(z, name)
        dst = os.path.join(ROOT, 'build', 'hd', 'userguide', name + '_jp.png')
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        after.save(dst)
        print('wrote', dst, after.size)
        previews.append((before, after))
    W = 2 * 810 + 20
    sheet = Image.new('RGB', (W, len(previews) * 618), (20, 20, 26))
    for k, (a, b) in enumerate(previews):
        sheet.paste(a.convert('RGB').resize((810, 608), Image.LANCZOS), (0, k * 618))
        sheet.paste(b.convert('RGB').resize((810, 608), Image.LANCZOS), (820, k * 618))
    p = os.path.join(ROOT, 'build', 'report', 'guide_preview.png')
    sheet.save(p)
    print('preview', p)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    os.makedirs(os.path.join(ROOT, 'build', 'report'), exist_ok=True)
    if sys.argv[1] == 'regions':
        show_regions(sys.argv[2])
    elif sys.argv[1] == 'build':
        build()
    elif sys.argv[1] == 'clean':   # the label-free background, for checking the fill
        z = zipfile.ZipFile(HD)
        for name in sys.argv[2:] or LABELS:
            p = os.path.join(ROOT, 'build', 'report', 'guide_%s_clean.png' % name)
            build_one(z, name, draw=False)[1].save(p)
            print('wrote', p)
