"""Artwork for the luminous always-on designs: dial (numerals + markers), sword hands, and menu icons.
White art is tinted on the watch with each design's colour. Run: python3 tools/lume_art.py <project root>
Numeral font: Varela Round (SIL Open Font Licence), tools/fonts/VarelaRound-Regular.ttf"""
import math, os, sys
from PIL import Image, ImageDraw, ImageFont, ImageEnhance

ROOT = sys.argv[1] if len(sys.argv) > 1 else '.'
RES = os.path.join(ROOT, 'watchface/src/main/res')
DRAW = os.path.join(RES, 'drawable')
S = 4; C = 225 * S
VARELA = os.path.join(ROOT, 'tools/fonts/VarelaRound-Regular.ttf')
SEG = os.path.join(RES, 'font/segment_font.ttf')
LAB = os.path.join(RES, 'font/label_font.otf')
OUTLINE = (42, 45, 44, 255)
WHITE = (255, 255, 255, 255)

LUME_DESIGNS = [  # id, label, bright (hands), dim (numerals, markers, text)
    ('lume_green', 'Luminous, classic green', '5FB585', '3E7A58'),
    ('lume_cream', 'Luminous, vintage cream', 'D6C79A', '8E8466'),
    ('lume_white', 'Luminous, soft white', 'D8DCD6', '8E918C'),
    ('lume_lime', 'Luminous, lime', 'A6D85A', '6C8E3A'),
]


def pol(r, ang):
    a = math.radians(ang); return (C + r * S * math.sin(a), C - r * S * math.cos(a))


def canvas():
    im = Image.new('RGBA', (450 * S, 450 * S), (0, 0, 0, 0)); return im, ImageDraw.Draw(im)


def done(im):
    return im.resize((450, 450), Image.LANCZOS)


def dial():
    im, d = canvas()
    for k in range(12):
        if k in (0, 3, 6, 9):
            continue
        p0, p1 = pol(150, k * 30), pol(202, k * 30); w = 8 * S
        d.line([p0, p1], fill=WHITE, width=w)
        for (x, y) in (p0, p1):
            d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=WHITE)
    fnt = ImageFont.truetype(VARELA, 92 * S)
    for k, t, r in ((0, '12', 162), (3, '3', 166), (6, '6', 162), (9, '9', 162)):
        cx, cy = pol(r, k * 30)
        l, tp, r_, b = d.textbbox((0, 0), t, font=fnt, stroke_width=S)
        d.text((cx - (r_ - l) / 2 - l, cy - (b - tp) / 2 - tp), t, font=fnt, fill=WHITE, stroke_width=S, stroke_fill=WHITE)
    return done(im)


def sword(length, width, tail, part):
    """A hand pointing to 12. part='outline' (dark border + arrow tip) or 'fill' (lume inlay)."""
    im, d = canvas(); w = width / 2
    def P2(t, ww): return (C + ww * S, C - t * S)
    if part == 'outline':
        d.polygon([P2(-tail, -w - 3), P2(length - 18, -w - 3), P2(length + 6, 0), P2(length - 18, w + 3), P2(-tail, w + 3)], fill=OUTLINE)
    else:
        d.polygon([P2(-tail + 26, -w), P2(length - 22, -w), P2(length - 22, w), P2(-tail + 26, w)], fill=WHITE)
    return done(im)


HANDS = {'hour': (120, 13, 24), 'min': (182, 10, 28)}


def tint(img, hexcol):
    c = Image.new('RGBA', img.size, '#' + hexcol); c.putalpha(img.getchannel('A')); return c


def icon(bright, dim, dial_im, hands):
    im = Image.new('RGBA', (450, 450), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse([0, 0, 449, 449], fill='#000000', outline='#3A3A3A', width=6)
    im.alpha_composite(tint(dial_im, dim)); d = ImageDraw.Draw(im)
    def ct(cy, t, f, col):
        l, tp, r_, b = d.textbbox((0, 0), t, font=f); d.text((225 - (r_ - l) / 2 - l, cy - (b - tp) / 2 - tp), t, font=f, fill='#' + col)
    ct(130, 'FRI', ImageFont.truetype(LAB, 20), dim); ct(156, '25DEC2026', ImageFont.truetype(LAB, 23), dim)
    ct(300, '10:09', ImageFont.truetype(SEG, 46), dim); ct(336, 'NYC 05:09', ImageFont.truetype(LAB, 22), dim)
    for name, ang in (('hour', 10 * 30 + 9 * 0.5), ('min', 9 * 6)):
        o, f = hands[name]
        im.alpha_composite(o.rotate(-ang, resample=Image.BICUBIC, center=(225, 225)))
        im.alpha_composite(tint(f, bright).rotate(-ang, resample=Image.BICUBIC, center=(225, 225)))
    d = ImageDraw.Draw(im); d.ellipse([211, 211, 239, 239], fill=(42, 45, 44)); d.ellipse([220, 220, 230, 230], fill='#000')
    return ImageEnhance.Brightness(im).enhance(1.6).resize((160, 160), Image.LANCZOS)


if __name__ == '__main__':
    dial_im = dial(); dial_im.save(os.path.join(DRAW, 'aod_lume_dial.png'))
    hands = {}
    for name, (ln, wd, tl) in HANDS.items():
        o, f = sword(ln, wd, tl, 'outline'), sword(ln, wd, tl, 'fill')
        o.save(os.path.join(DRAW, f'aod_lume_{name}_outline.png')); f.save(os.path.join(DRAW, f'aod_lume_{name}_fill.png'))
        hands[name] = (o, f)
    for did, _, bright, dim in LUME_DESIGNS:
        icon(bright, dim, dial_im, hands).save(os.path.join(DRAW, f'ico_aodst_{did}.png'))
    print('lume art ok')
