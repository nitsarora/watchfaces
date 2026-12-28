"""Artwork for the 3D luminous always-on designs (raised numerals/markers, embossed hands, separate
hand shadows, domed hub) plus menu icons. Run: python3 tools/lume3d_art.py <project root>"""
import math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
from scipy.ndimage import distance_transform_edt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lume_art as LA  # noqa: E402

ROOT = sys.argv[1] if len(sys.argv) > 1 else '.'
DRAW = os.path.join(ROOT, 'watchface/src/main/res/drawable')
S, C = LA.S, LA.C
W = 450 * S
DIAL_GREY = '#141615'
SHADOW_DX, SHADOW_DY = 11, 15          # hand shadow offset on the dial (px at 450)
HANDS = {'hour': (120, 13, 24), 'min': (182, 10, 28)}
LUME3D_DESIGNS = [(f'lume3d_{c.split("_")[1]}', lab.replace('Luminous', 'Luminous 3D'), b, d) for c, lab, b, d in LA.LUME_DESIGNS]


def _u8(a):
    return Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8))


def emboss(mask, rgb, depth=3.0, spec=0.6, floor=0.22, plateau=3.2, soft=0.6, spec_exp=10, light=(-0.7, -0.7)):
    dist = distance_transform_edt(mask > 0.5).astype(np.float32)
    h = np.clip(dist / (plateau * S), 0, 1)
    h = np.asarray(_u8(h).filter(ImageFilter.GaussianBlur(soft * S)), dtype=np.float32) / 255
    gy, gx = np.gradient(h); k = depth * S
    nx, ny, nz = -gx * k, -gy * k, np.ones_like(h)
    n = np.sqrt(nx * nx + ny * ny + nz * nz); nx, ny, nz = nx / n, ny / n, nz / n
    lx, ly, lz = light[0], light[1], 0.9; ln = math.sqrt(lx * lx + ly * ly + lz * lz); lx, ly, lz = lx / ln, ly / ln, lz / ln
    diff = np.clip(nx * lx + ny * ly + nz * lz, 0, 1)
    shade = floor + (1.2 - floor) * diff
    hx, hy, hz = lx, ly, lz + 1; hn = math.sqrt(hx * hx + hy * hy + hz * hz)
    sp = np.clip((nx * hx + ny * hy + nz * hz) / hn, 0, 1) ** spec_exp * spec
    base = np.array(rgb, dtype=np.float32)[None, None, :] / 255
    col = np.clip(base * shade[..., None] + sp[..., None], 0, 1)
    return Image.fromarray(np.dstack([col * 255, mask * 255]).astype(np.uint8), 'RGBA')


def shadow(mask, dx, dy, blur, alpha=1.0):
    a = _u8(mask * alpha).filter(ImageFilter.GaussianBlur(blur * S))
    sh = Image.new('RGBA', (W, W), (0, 0, 0, 255)); sh.putalpha(a)
    im = Image.new('RGBA', (W, W), (0, 0, 0, 0)); im.alpha_composite(sh, (dx * S, dy * S)); return im


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def small(im):
    return im.resize((450, 450), Image.LANCZOS)


def dial_mask():
    im = Image.new('RGBA', (W, W), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for k in range(12):
        if k in (0, 3, 6, 9):
            continue
        p0, p1 = LA.pol(150, k * 30), LA.pol(202, k * 30); w = 9 * S
        d.line([p0, p1], fill=(255, 255, 255, 255), width=w)
        for (x, y) in (p0, p1):
            d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=(255, 255, 255, 255))
    fnt = ImageFont.truetype(LA.VARELA, 92 * S)
    for k, t, r in ((0, '12', 162), (3, '3', 166), (6, '6', 162), (9, '9', 162)):
        cx, cy = LA.pol(r, k * 30)
        l, tp, r_, b = d.textbbox((0, 0), t, font=fnt, stroke_width=S)
        d.text((cx - (r_ - l) / 2 - l, cy - (b - tp) / 2 - tp), t, font=fnt, fill=(255, 255, 255, 255), stroke_width=S, stroke_fill=(255, 255, 255, 255))
    return np.asarray(im.getchannel('A'), dtype=np.float32) / 255


def hand_masks(length, width, tail):
    """Frame and inlay masks for a hand pointing to 12 (the original sword shape)."""
    def P(t, w_): return (C + w_ * S, C - t * S)
    w = width / 2
    frame = [P(-tail, -w - 3), P(length - 18, -w - 3), P(length + 6, 0), P(length - 18, w + 3), P(-tail, w + 3)]
    inlay = [P(-tail + 26, -w), P(length - 22, -w), P(length - 22, w), P(-tail + 26, w)]
    out = []
    for poly in (frame, inlay):
        m = Image.new('L', (W, W), 0); ImageDraw.Draw(m).polygon(poly, fill=255); out.append(np.asarray(m, dtype=np.float32) / 255)
    return out


def dial_art(dim):
    m = dial_mask(); im = shadow(m, 9, 13, 4, 0.95); im.alpha_composite(emboss(m, rgb(dim))); return small(im)


def hand_art(name, bright):
    fm, imk = hand_masks(*HANDS[name])
    im = emboss(fm, (70, 75, 73), depth=3.0, spec=0.7, floor=0.25, plateau=2.0)
    im.alpha_composite(emboss(imk, rgb(bright), depth=3.0, spec=0.6, floor=0.3, plateau=2.2))
    return small(im)


def hand_shadow(name):
    fm, _ = hand_masks(*HANDS[name]); return small(shadow(fm, 0, 0, 4, 1.0))   # offset is applied on the watch


def hub_art():
    im = Image.new('RGBA', (W, W), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for i in range(16, 0, -1):
        t = i / 16; g = int(40 + (1 - t) * 110); r = (4 + 11 * t) * S; off = (1 - t) * 3 * S
        d.ellipse([C - r - off, C - r - off, C + r - off, C + r - off], fill=(g, g + 3, g + 2, 255))
    r = 4 * S; d.ellipse([C - r, C - r, C + r, C + r], fill=(10, 10, 10, 255))
    return small(im)


def icon(dial, hands, shadows, hub, dim):
    im = Image.new('RGBA', (450, 450), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse([0, 0, 449, 449], fill=DIAL_GREY, outline='#3A3A3A', width=6)
    im.alpha_composite(dial); d = ImageDraw.Draw(im)
    def ct(cy, t, f):
        l, tp, r_, b = d.textbbox((0, 0), t, font=f); d.text((225 - (r_ - l) / 2 - l, cy - (b - tp) / 2 - tp), t, font=f, fill='#' + dim)
    ct(130, 'FRI', ImageFont.truetype(LA.LAB, 20)); ct(156, '25DEC2026', ImageFont.truetype(LA.LAB, 23))
    ct(300, '10:09', ImageFont.truetype(LA.SEG, 46)); ct(336, 'NYC 05:09', ImageFont.truetype(LA.LAB, 22))
    for name, ang in (('hour', 10 * 30 + 9 * 0.5), ('min', 9 * 6)):
        im.alpha_composite(shadows[name].rotate(-ang, resample=Image.BICUBIC, center=(225, 225)), (SHADOW_DX, SHADOW_DY))
        im.alpha_composite(hands[name].rotate(-ang, resample=Image.BICUBIC, center=(225, 225)))
    im.alpha_composite(hub)
    return ImageEnhance.Brightness(im).enhance(1.4).resize((160, 160), Image.LANCZOS)


if __name__ == '__main__':
    shadows = {n: hand_shadow(n) for n in HANDS}
    for n, im in shadows.items():
        im.save(os.path.join(DRAW, f'aod_l3_{n}_shadow.png'))
    hub = hub_art(); hub.save(os.path.join(DRAW, 'aod_l3_hub.png'))
    for did, _, bright, dim in LUME3D_DESIGNS:
        key = did.split('_')[1]
        dial = dial_art(dim); dial.save(os.path.join(DRAW, f'aod_l3_dial_{key}.png'))
        hands = {n: hand_art(n, bright) for n in HANDS}
        for n, im in hands.items():
            im.save(os.path.join(DRAW, f'aod_l3_{n}_{key}.png'))
        icon(dial, hands, shadows, hub, dim).save(os.path.join(DRAW, f'ico_aodst_{did}.png'))
        print('made', did)
