"""Option icons for the Always-on style setting (the approved designs, brightened for the editor).
Run: python3 tools/aod_icons.py <project root>"""
import math
from PIL import Image, ImageDraw, ImageFont
S = 4; C = 225 * S
import os, sys
ROOT = sys.argv[1] if len(sys.argv) > 1 else '.'
R = os.path.join(ROOT, 'watchface/src/main/res/font/') + '/'
def pol(r, ang): a = math.radians(ang); return (C + r * S * math.sin(a), C - r * S * math.cos(a))
def base():
    im = Image.new('RGBA', (450 * S, 450 * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse([0, 0, 450 * S - 1, 450 * S - 1], fill='#000000', outline='#1a1a1a', width=2 * S); return im, d
def done(im): return im.resize((450, 450), Image.LANCZOS)
def dot(d, xy, r, col): x, y = xy; d.ellipse([x - r * S, y - r * S, x + r * S, y + r * S], fill=col)
def rounded(d, ang, length, width, tail, col):
    p0, p1 = pol(-tail, ang), pol(length, ang); d.line([p0, p1], fill=col, width=round(width * S))
    dot(d, p0, width / 2, col); dot(d, p1, width / 2, col)
def bar(d, ang, length, width, tail, col, taper=0):
    a = math.radians(ang); ux, uy = math.sin(a), -math.cos(a); px, py = -uy, ux
    w0, w1 = width / 2 * S, (width - taper) / 2 * S
    x0, y0 = C - ux * tail * S, C - uy * tail * S; x1, y1 = C + ux * length * S, C + uy * length * S
    d.polygon([(x0 + px * w0, y0 + py * w0), (x1 + px * w1, y1 + py * w1), (x1 - px * w1, y1 - py * w1), (x0 - px * w0, y0 - py * w0)], fill=col)
def markers(d, col, kind='bars'):
    for k in range(12):
        big = k % 3 == 0
        if kind == 'bars': bar(d, k * 30, 206, 9 if big else 7, -(172 if big else 182), col)
        elif kind == 'dots': dot(d, pol(192, k * 30), 7 if big else 4.5, col)
H, M = 10, 9
ha, ma = (H % 12) * 30 + M * 0.5, M * 6

def s_fine(hc, mc):            # 1 fine rounded
    im, d = base(); markers(d, mc)
    rounded(d, ha, 112, 12, 18, hc); rounded(d, ma, 172, 9, 22, hc); dot(d, (C, C), 8, hc); dot(d, (C, C), 3, '#000'); return done(im)
def s_swiss_fine(hc, mc):      # 2 fine Swiss (square, slimmer)
    im, d = base(); markers(d, mc)
    bar(d, ha, 118, 15, 30, hc, 2); bar(d, ma, 184, 11, 30, hc, 3); dot(d, (C, C), 4, '#000'); return done(im)
def s_swiss_bold(hc, mc):      # 3 bold Swiss
    im, d = base(); markers(d, mc)
    bar(d, ha, 118, 22, 34, hc, 3); bar(d, ma, 184, 17, 34, hc, 4); dot(d, (C, C), 6, '#000'); return done(im)
def s_pill(hc, mc, minute='#55585B'):   # 4 pill hour hand + thin minute hand
    im, d = base(); markers(d, mc, 'dots')
    rounded(d, ha, 100, 30, 0, hc); d.line([pol(0, ma), pol(196, ma)], fill=minute, width=5 * S)
    dot(d, (C, C), 6, minute); return done(im)
SHAPES = ['circle', 'hex', 'bar', 'square', 'tri', 'diamond'] * 2
def shape(d, kind, xy, col, sz=11):
    x, y = xy; s = sz * S
    if kind == 'circle': d.ellipse([x - s, y - s, x + s, y + s], fill=col)
    elif kind == 'hex': d.polygon([(x + s * math.cos(math.radians(60 * k)), y + s * math.sin(math.radians(60 * k))) for k in range(6)], fill=col)
    elif kind == 'square': d.rounded_rectangle([x - s * .85, y - s * .85, x + s * .85, y + s * .85], radius=s * .3, fill=col)
    elif kind == 'tri': d.polygon([(x, y - s), (x + s, y + s * .8), (x - s, y + s * .8)], fill=col)
    elif kind == 'diamond': d.polygon([(x, y - s), (x + s, y), (x, y + s), (x - s, y)], fill=col)
    elif kind == 'bar': d.line([(x - s * .4, y + s), (x + s * .4, y - s)], fill=col, width=round(s * .55))
def s_shapes(hc, palette, minute='#55585B', disc='#140606'):   # 5 pill + shape markers + soft centre disc
    im, d = base()
    r = 92 * S; d.ellipse([C - r, C - r, C + r, C + r], fill=disc)
    for k in range(12): shape(d, SHAPES[(k * 5) % 12], pol(190, k * 30), palette[k % len(palette)])
    col = hc if isinstance(hc, str) else '#%02X%02X%02X' % hc
    rounded(d, ha, 100, 30, 0, col); d.line([pol(0, ma), pol(196, ma)], fill=minute, width=5 * S)
    dot(d, pol(196, ma), 9, palette[2]); dot(d, (C, C), 6, minute); return done(im)


SEGF = lambda sz: ImageFont.truetype(R + 'segment_font.ttf', sz * S)
LABF = lambda sz: ImageFont.truetype(R + 'label_font.otf', sz * S)


def ctext(d, cx, cy, t, font, col):
    l, tp, r_, b = d.textbbox((0, 0), t, font=font); d.text((cx - (r_ - l) / 2 - l, cy - (b - tp) / 2 - tp), t, font=font, fill=col)


def digital_big(col, zone=False, size=112):
    im, d = base()
    ctext(d, 225 * S, (200 if zone else 225) * S, '10:09', SEGF(size), col)
    if zone:
        ctext(d, 225 * S, 286 * S, 'NYC 05:09', LABF(38), col)
    return done(im)


SH = ['#5A5C5E', '#4C3466', '#2E5A3A', '#6A2A2A', '#2C4466', '#6A5A2A']
KINDS = ['circle', 'hex', 'bar', 'square', 'tri', 'diamond'] * 2


def shapes_markers(d):
    for k in range(12):
        shape(d, KINDS[(k * 5) % 12], pol(190, k * 30), SH[k % len(SH)])


G_H, G_M, G_D = '#5C5F62', '#2C2E30', '#3A3C3E'
def compose2(markers, hands, hour, minute, dig=None, zone=False, pos='below', mark=G_M):
    im, d = base()
    if markers == 'bars':
        for k in range(12):
            big = k % 3 == 0; bar(d, k * 30, 206, 9 if big else 7, -(172 if big else 182), mark)
    elif markers == 'dots':
        for k in range(12): dot(d, pol(192, k * 30), 7 if k % 3 == 0 else 4.5, mark)
    else:
        shapes_markers(d)
    if dig:
        y = 300 if pos == 'below' else 140
        ctext(d, 225 * S, y * S, '10:09', SEGF(54), dig)
        if zone: ctext(d, 225 * S, (y + 44) * S, 'NYC 05:09', LABF(24), dig)
    if hands == 'fine':
        rounded(d, ha, 112, 12, 18, hour); rounded(d, ma, 172, 9, 22, minute); dot(d, (C, C), 8, minute); dot(d, (C, C), 3, '#000')
    elif hands == 'swissfine':
        bar(d, ha, 118, 15, 30, hour, 2); bar(d, ma, 184, 11, 30, minute, 3); dot(d, (C, C), 4, '#000')
    elif hands == 'swissbold':
        bar(d, ha, 118, 22, 34, hour, 3); bar(d, ma, 184, 17, 34, minute, 4); dot(d, (C, C), 6, '#000')
    else:
        rounded(d, ha, 100, 30, 0, hour); d.line([pol(0, ma), pol(196, ma)], fill=minute, width=5 * S)
        if markers == 'shapes': dot(d, pol(196, ma), 9, '#2E5A3A')
        dot(d, (C, C), 6, minute)
    return done(im)


RED = '#7A1A1F'
AMB, ICE, TEAL, CORAL, GRN, GRY = '#7A5A26', '#4E6E86', '#2F6E68', '#7A3A30', '#4F6A44', '#5C5F62'
ICONS = {
    'digital': digital_big(G_D), 'digital_zone': digital_big(G_D, True),
    'red': digital_big(RED), 'red_zone': digital_big(RED, True),
    'fine': compose2('bars', 'fine', AMB, GRY), 'swissfine': compose2('bars', 'swissfine', ICE, GRY),
    'swissbold': compose2('bars', 'swissbold', RED, GRY), 'pill': compose2('dots', 'pill', CORAL, '#6A6D70'),
    'pill_dig': compose2('dots', 'pill', TEAL, '#6A6D70', dig=G_D, pos='above'),
    'pill_dig_zone': compose2('dots', 'pill', AMB, '#6A6D70', dig=G_D, zone=True),
    'bold_dig': compose2('bars', 'swissbold', RED, GRY, dig=G_D),
    'fine_dig_zone': compose2('bars', 'fine', ICE, GRY, dig=G_D, zone=True),
    'shapes': compose2('shapes', 'pill', CORAL, '#6A6D70'),
    'shapes_dig': compose2('shapes', 'pill', GRN, '#6A6D70', dig=G_D),
    'shapes_bold': compose2('shapes', 'swissbold', TEAL, GRY),
}


def thirds(parts):
    im = parts[0].copy()
    for k in (1, 2):
        m = Image.new('L', im.size, 0); ImageDraw.Draw(m).pieslice([0, 0, im.width - 1, im.height - 1], -90 + k * 120, 30 + k * 120, fill=255)
        im.paste(parts[k], mask=m)
    return im


ICONS['digital_cycle'] = thirds([digital_big(c, True) for c in ('#3A3C3E', '#3E0E11', '#2F3A2B')])
ICONS['bold_cycle'] = thirds([compose2('bars', 'swissbold', c, GRY) for c in ('#5C5F62', '#6A1A1F', '#4E5E48')])


def gold_icon():
    GOLD, GOLD_DIG, MARK, MIN_MARK = '#B8A983', '#9A8D6C', '#5E563F', '#4E4735'
    under, d2 = base()
    for k in range(60):
        if k % 5:
            bar(d2, k * 6, 206, 3, -196, MIN_MARK)
    under = done(under)
    top = compose2('bars', 'swissbold', GOLD, GOLD, dig=GOLD_DIG, zone=True, mark=MARK)
    px = top.load()
    for yy in range(top.height):
        for xx in range(top.width):
            r_, g_, b_, a_ = px[xx, yy]
            if a_ and r_ < 6 and g_ < 6 and b_ < 6:
                px[xx, yy] = (0, 0, 0, 0)
    under.alpha_composite(top)
    return under


ICONS['gold'] = gold_icon()
from PIL import ImageEnhance
for name, im in ICONS.items():
    ic = ImageEnhance.Brightness(im).enhance(2.2).resize((160, 160), Image.LANCZOS)
    ic.save(os.path.join(ROOT, f'watchface/src/main/res/drawable/ico_aodst_{name}.png'))
print('icons', len(ICONS))
