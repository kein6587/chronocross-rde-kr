# -*- coding: utf-8 -*-
"""Korean status-effect labels (field + menu): same coloured disc, Korean text with the original's outline.

  python -I tools/img_status.py [font.ttf] [weight]   -> build/hd/<path>.png + build/report/img_status_preview.png
"""
import io, os, sys, zipfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HD = r'C:\Program Files (x86)\Steam\steamapps\common\CHRONO CROSS  THE RADICAL DREAMERS EDITION\data\hd.dat'
OUT = os.path.join(ROOT, 'build', 'hd')
ITEMS = [  # hospi0's terms (tools/g02build.py)
    ('map/etc/system-poison.png', '독'), ('map/etc/system-burn.png', '화상'),
    ('map/etc/system-cold.png', '감기'), ('map/etc/system-sprain.png', '염좌'),
    ('menu/shapes/menu-main-091.png', '독'), ('menu/shapes/menu-main-094.png', '화상'),
    ('menu/shapes/menu-main-093.png', '감기'), ('menu/shapes/menu-main-092.png', '염좌'),
]


def analyse(im):
    a = np.asarray(im.convert('RGBA')).astype(np.int32)
    rgb, al = a[..., :3], a[..., 3]
    mx, mn = rgb.max(-1), rgb.min(-1)
    sat = (mx - mn) / np.maximum(mx, 1)
    disc = (al > 200) & (sat > 0.45) & (mx > 80)
    white = (al > 200) & (mn > 215)
    ys, xs = np.where(disc)
    colour = tuple(int(v) for v in np.median(rgb[disc], 0))
    cx, cy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
    r = max(xs.max() - xs.min(), ys.max() - ys.min()) / 2
    wy, wx = np.where(white)
    text_box = (wx.min(), wy.min(), wx.max() + 1, wy.max() + 1)
    ink = (al > 128)
    iy, ix = np.where(ink)
    outline = int(round((text_box[1] - iy.min() + ix.max() + 1 - text_box[2]) / 2))  # dark rim beyond the white
    return dict(colour=colour, cx=cx, cy=cy, r=r, text_box=text_box, outline=max(2, outline), size=im.size)


def make(info, text, font_path, weight, fixed_width):
    W0, H = info['size']
    th = info['text_box'][3] - info['text_box'][1]
    # font size so the Korean glyph height matches the Japanese white glyph height
    size = th
    for _ in range(4):
        f = ImageFont.truetype(font_path, size)
        try:
            f.set_variation_by_axes([weight])
        except Exception:
            pass
        bb = f.getbbox(text, anchor='ls')
        h = bb[3] - bb[1]
        size = max(8, int(round(size * th / max(h, 1))))
    f = ImageFont.truetype(font_path, size)
    try:
        f.set_variation_by_axes([weight])
    except Exception:
        pass
    o = info['outline']
    bb = f.getbbox(text, anchor='ls', stroke_width=o)
    tw = bb[2] - bb[0]
    W = W0 if fixed_width else max(int(2 * info['r']) + 8, tw + 6)
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx = W / 2 if not fixed_width else info['cx']
    r = info['r']
    d.ellipse((cx - r, info['cy'] - r, cx + r, info['cy'] + r), fill=info['colour'] + (255,))
    # baseline: keep the Japanese text box's vertical centre
    jcy = (info['text_box'][1] + info['text_box'][3]) / 2
    bb0 = f.getbbox(text, anchor='ms')
    y = jcy - (bb0[1] + bb0[3]) / 2
    d.text((cx, y), text, font=f, anchor='ms', fill=(255, 255, 255, 255), stroke_width=o, stroke_fill=(20, 20, 20, 255))
    return im


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    font_path = sys.argv[1] if len(sys.argv) > 1 else r'C:\Windows\Fonts\NotoSansKR-VF.ttf'
    weight = int(sys.argv[2]) if len(sys.argv) > 2 else 900
    z = zipfile.ZipFile(HD)
    pairs = []
    for path, ko in ITEMS:
        jp = Image.open(io.BytesIO(z.read(path))).convert('RGBA')
        info = analyse(jp)
        ko_im = make(info, ko, font_path, weight, fixed_width=path.startswith('menu/'))
        dst = os.path.join(OUT, *path.split('/'))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        ko_im.save(dst)
        print('%-34s %dx%d -> %dx%d  disc %s r%.0f outline %d' % (path, *jp.size, *ko_im.size, info['colour'], info['r'], info['outline']))
        pairs.append((jp, ko_im))
    # preview: JP | KO on dark grey
    W = max(a.width + b.width for a, b in pairs) + 60
    H = sum(max(a.height, b.height) + 12 for a, b in pairs) + 12
    sheet = Image.new('RGBA', (W, H), (45, 45, 55, 255))
    y = 12
    for a, b in pairs:
        sheet.alpha_composite(a, (12, y))
        sheet.alpha_composite(b, (a.width + 40, y))
        y += max(a.height, b.height) + 12
    sheet = sheet.resize((sheet.width * 2, sheet.height * 2), Image.LANCZOS)
    p = os.path.join(ROOT, 'build', 'report', 'img_status_preview.png')
    os.makedirs(os.path.dirname(p), exist_ok=True)
    sheet.convert('RGB').save(p)
    print('preview', p)


if __name__ == '__main__':
    main()
