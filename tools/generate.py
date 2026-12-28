"""Generate watchface.xml, strings.xml, background art and previews for the Field Sport face."""
import sys, os, math
from xml.sax.saxutils import escape
from PIL import Image, ImageDraw, ImageFont

ROOT = sys.argv[1]
RES = os.path.join(ROOT, 'watchface/src/main/res')
F_TIME = os.path.join(RES, 'font/time_font.otf')
F_THIN = os.path.join(RES, 'font/thin_font.otf')
F_LAB = os.path.join(RES, 'font/label_font.otf')
F_SEG = os.path.join(RES, 'font/segment_font.ttf')

THEMES = [  # id, label, digits, bars/labels, dial
    ('stealth', 'Stealth', 'B5B8BA', '3E4144', '0E0F10'),
    ('ash', 'Ash', 'D9D9D9', '7A7D80', '161718'),
    ('deepred', 'Deep red', 'A3161C', '45474A', '0B0B0C'),
    ('redline', 'Red line', 'A8ABAD', '8E1A20', '0B0B0C'),
    ('gunmetal', 'Gunmetal + Maroon', '84878A', '6B1217', '0D0D0E'),
    ('smoke', 'Smoke + Wine', '5E6164', '4A0D10', '09090A'),
    ('neon', 'Neon LCD', 'CFE2C6', '4DFF74', '0A0B0A'),
    ('pale', 'Pale LCD', 'CFE2C6', '8E978B', '0A0B0A'),
    ('amber', 'Amber LCD', 'E8A84A', '8A6A3A', '0B0A08'),
    ('ice', 'Ice blue', 'BFE3F7', '4E7E9C', '090B0D'),
    ('olive', 'Military olive', 'C9CDB2', '7D8A5A', '0D0E0B'),
    ('sand', 'Desert sand', 'E3D3B0', '9C7F55', '0E0C09'),
    ('whitered', 'White + signal red', 'E6E6E6', 'C8282E', '0A0A0A'),
    ('cyan', 'Cyan LCD', 'A8ECE8', '3A8F8A', '080B0B'),
    ('orange', 'Grey + tactical orange', 'D6D6D6', 'E0701E', '0A0A0A'),
    ('nightvision', 'Night vision', '8FCB8A', '3E6B3B', '070907'),
]
ZONES = [('NYC', 'NEW YORK', 'America/New_York'), ('LAX', 'LOS ANGELES', 'America/Los_Angeles'),
         ('CHI', 'CHICAGO', 'America/Chicago'), ('LON', 'LONDON', 'Europe/London'),
         ('PAR', 'PARIS', 'Europe/Paris'), ('IST', 'ISTANBUL', 'Europe/Istanbul'),
         ('DXB', 'DUBAI', 'Asia/Dubai'), ('DEL', 'DELHI', 'Asia/Kolkata'),
         ('SIN', 'SINGAPORE', 'Asia/Singapore'), ('HKG', 'HONG KONG', 'Asia/Hong_Kong'),
         ('TYO', 'TOKYO', 'Asia/Tokyo'), ('SYD', 'SYDNEY', 'Australia/Sydney'), ('UTC', 'UTC', 'UTC')]

import colorsys


def _hx(c):
    c = c.lstrip('#'); return tuple(int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))


def _tohex(rgb):
    return ''.join(f'{round(max(0, min(1, v)) * 255):02X}' for v in rgb)


def _lum(rgb):
    f = lambda v: v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    r, g_, b = map(f, rgb); return 0.2126 * r + 0.7152 * g_ + 0.0722 * b


def toward(tc, base, target):
    """Opaque colour: base blended toward a brightened tc until it reaches the target luminance."""
    h, s_, v = colorsys.rgb_to_hsv(*_hx(tc)); lifted = colorsys.hsv_to_rgb(h, s_, max(v, 0.95))
    d = _hx(base); lo, hi = 0.0, 1.0
    for _ in range(30):
        a = (lo + hi) / 2; c = tuple(d[i] + (lifted[i] - d[i]) * a for i in range(3))
        lo, hi = (a, hi) if _lum(c) < target else (lo, a)
    return _tohex(c)


def theme_colours(tc, ac, bgc):
    # WFF allows at most 5 colours per ColorOption
    return [f'#FF{tc}', f'#26{tc}', f'#FF{ac}', f'#FF{bgc}',
            '#FF' + toward(tc, bgc, 0.030)]     # 4 background pattern (solid uses it through a fainter image)


TIME_C = '[CONFIGURATION.theme.0]'
GHOST_C = '[CONFIGURATION.theme.1]'
ACC_C = '[CONFIGURATION.theme.2]'
DIAL_C = '[CONFIGURATION.theme.3]'

RULE = (255, 255, 255, 46)
TICK_A, TICK5_A = 120, 220   # alpha of the white tick art that is tinted with the time colour

# geometry (450 x 450)
TIME_BOX = (8, 171, 434, 140)      # main time, biggest that fits between the two rules
TIME_SIZE = 138
RULE_TOP, RULE_BOT, RULE_INFO = 171, 298, 345
BATT_BOX = (150, 24, 150, 34)      # top centre
BATT_SIZE = 30
STEPS_BOX = (48, 301, 126, 42)
NOTIF_BOX = (130, 384, 190, 36)
NOTIF_SIZE = 30
INFO_BOX = (50, 346, 350, 38)
INFO_SIZE = 33
DATA_SIZE, ICON = 31, 28           # steps + data slots under the time
ZONE_SIZE, CITY_SIZE = 34, 24
DATE_SIZE = {0: 66, 1: 44, 2: 66}  # per date style (kept inside the tick ring)
DATE_Y = {0: 56, 1: 66, 2: 56}
DATE_GAP = 16
# Tap-to-choose complication slots (assign on the watch: Customise > Complications)
SLOTS = [  # x, y, w, h, default provider, type, style
    (44, 127, 118, 42, 'SUNRISE_SUNSET', 'SHORT_TEXT', 'icon'),
    (178, 301, 124, 42, 'NEXT_EVENT', 'SHORT_TEXT', 'icon'),
    (308, 301, 104, 42, 'HEART_RATE', 'SHORT_TEXT', 'icon'),
    (50, 346, 350, 38, 'NEXT_EVENT', 'LONG_TEXT', 'wide'),   # line under the data row (e.g. weather)
]

BG_STYLES = ['dots', 'solid', 'hex', 'carbon']
# Always-on designs: style and colours together (one menu; each option has a picture icon).
# id, label, kind, markers, hands, small digital, zone, hour hand per minute of a 3-minute cycle,
# minute hand, markers, digits
_GY, _GM, _GD, _GP = '5C5F62', '2C2E30', '3A3C3E', '6A6D70'
_RED, _AMB, _ICE, _TEAL, _CORAL, _GRN = '7A1A1F', '7A5A26', '4E6E86', '2F6E68', '7A3A30', '4F6A44'
AOD_STYLES = [
    ('digital', 'Digital', 'big', None, None, False, False, (_GD,) * 3, _GY, _GM, _GD),
    ('digital_zone', 'Digital + 2nd zone', 'big', None, None, False, True, (_GD,) * 3, _GY, _GM, _GD),
    ('red', 'Red digital', 'big', None, None, False, False, (_RED,) * 3, _GY, _GM, _RED),
    ('red_zone', 'Red digital + 2nd zone', 'big', None, None, False, True, (_RED,) * 3, _GY, _GM, _RED),
    ('fine', 'Fine rounded, amber', 'analog', 'bars', 'fine', False, False, (_AMB,) * 3, _GY, _GM, _GD),
    ('swissfine', 'Fine Swiss, ice blue', 'analog', 'bars', 'swissfine', False, False, (_ICE,) * 3, _GY, _GM, _GD),
    ('swissbold', 'Bold Swiss, red', 'analog', 'bars', 'swissbold', False, False, (_RED,) * 3, _GY, _GM, _GD),
    ('pill', 'Pill, coral', 'analog', 'dots', 'pill', False, False, (_CORAL,) * 3, _GP, _GM, _GD),
    ('pill_dig', 'Pill + digital, teal', 'analog', 'dots', 'pill', True, False, (_TEAL,) * 3, _GP, _GM, _GD),
    ('pill_dig_zone', 'Pill + digital + zone, amber', 'analog', 'dots', 'pill', True, True, (_AMB,) * 3, _GP, _GM, _GD),
    ('bold_dig', 'Bold Swiss + digital, red', 'analog', 'bars', 'swissbold', True, False, (_RED,) * 3, _GY, _GM, _GD),
    ('fine_dig_zone', 'Fine + digital + zone, ice blue', 'analog', 'bars', 'fine', True, True, (_ICE,) * 3, _GY, _GM, _GD),
    ('shapes', 'Shapes, coral', 'analog', 'shapes', 'pill', False, False, (_CORAL,) * 3, _GP, _GM, _GD),
    ('shapes_dig', 'Shapes + digital, green', 'analog', 'shapes', 'pill', True, False, (_GRN,) * 3, _GP, _GM, _GD),
    ('shapes_bold', 'Shapes + Bold Swiss, teal', 'analog', 'shapes', 'swissbold', False, False, (_TEAL,) * 3, _GY, _GM, _GD),
    ('digital_cycle', 'Digital + zone, colour changes each minute', 'big', None, None, False, True,
     ('3A3C3E', '3E0E11', '2F3A2B'), _GY, _GM, _GD),
    ('bold_cycle', 'Bold Swiss, colour changes each minute', 'analog', 'bars', 'swissbold', False, False,
     ('5C5F62', '6A1A1F', '4E5E48'), _GY, _GM, _GD),
    ('gold', 'Gold Bold Swiss + digital + zone', 'analog', 'bars_min', 'swissbold', True, True,
     ('B8A983',) * 3, 'B8A983', '5E563F', '9A8D6C'),
]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lume_art import LUME_DESIGNS  # noqa: E402  (art for these comes from tools/lume_art.py)
for _id, _lab, _bright, _dim in LUME_DESIGNS:
    AOD_STYLES.append((_id, _lab, 'lume', None, None, True, True, (_bright,) * 3, _bright, _dim, _dim))
from lume3d_art import LUME3D_DESIGNS, SHADOW_DX, SHADOW_DY, DIAL_GREY  # noqa: E402  (art: tools/lume3d_art.py)
for _id, _lab, _bright, _dim in LUME3D_DESIGNS:
    AOD_STYLES.append((_id, _lab, 'lume3d', None, None, True, True, (_bright,) * 3, _bright, _dim, _dim))
strings = {'app_name': 'Field Sport', 'cfg_theme': 'Theme', 'cfg_aod': 'Always-on colour',
           'cfg_bg': 'Background', 'cfg_aod_style': 'Always-on design', 'cfg_aod_preview': 'Preview always-on on screen',
           'aodprev_off': 'Off', 'aodprev_on': 'On (turn off when done)',
           'bg_dots': 'Dots', 'bg_solid': 'Solid dim', 'bg_hex': 'Honeycomb', 'bg_carbon': 'Carbon weave',
           
           'cfg_zone': 'Second time zone', 'cfg_seconds': 'Seconds marker', 'cfg_top': 'Date style',
           'top_split': 'SAT 05', 'top_full': 'SAT 05 DEC', 'top_month': '05 DEC',
           'sec_dot': 'Red dot', 'sec_tick': 'Red tick', 'sec_off': 'Off',
           'slot_1': 'Left of city (e.g. sunset)', 'slot_2': 'Under time, middle (e.g. alarm)',
           'slot_3': 'Under time, right', 'slot_4': 'Wide line (e.g. weather)'}
for tid, lab, *_ in THEMES:
    strings['theme_' + tid] = lab
for sid, lab, *_ in AOD_STYLES:
    strings['aodst_' + sid] = lab

for code, lab, _ in ZONES:
    strings['zone_' + code.lower()] = lab.title() if code != 'UTC' else 'UTC'


def text(x, y, w, h, template, params, family, size, color, align='CENTER', extra=''):
    p = ''.join(f'<Parameter expression="{escape(e)}"/>' for e in params)
    return (f'<PartText x="{x}" y="{y}" width="{w}" height="{h}">{extra}'
            f'<Text align="{align}" ellipsis="TRUE"><Font family="{family}" size="{size}" color="{color}">'
            f'<Template>{escape(template)}{p}</Template></Font></Text></PartText>')


def clock(x, y, w, h, fmt, family, size, color, align, tz=None):
    loc = f'<Localization timeZone="{tz}"/>' if tz else ''
    return (f'<DigitalClock x="{x}" y="{y}" width="{w}" height="{h}">{loc}'
            f'<TimeText x="0" y="0" width="{w}" height="{h}" format="{fmt}" hourFormat="SYNC_TO_DEVICE" align="{align}">'
            f'<Font family="{family}" size="{size}" color="{color}"/></TimeText></DigitalClock>')


HIDE = '<Variant mode="AMBIENT" target="alpha" value="0"/>'


x = ['<?xml version="1.0" encoding="utf-8"?>',
     '<!-- Field Sport: original rugged sport watch face (Watch Face Format v2) -->',
     '<WatchFace width="450" height="450" clipShape="CIRCLE">',
     '<Metadata key="CLOCK_TYPE" value="DIGITAL"/><Metadata key="PREVIEW_TIME" value="10:08:32"/>',
     '<UserConfigurations>']
x.append('<ColorConfiguration id="theme" displayName="cfg_theme" defaultValue="0">')
for i, (tid, _, tc, ac, bgc) in enumerate(THEMES):
    x.append(f'<ColorOption id="{i}" displayName="theme_{tid}" colors="{" ".join(theme_colours(tc, ac, bgc))}"/>')
x.append('</ColorConfiguration>')
x.append('<ListConfiguration id="zone" displayName="cfg_zone" defaultValue="0">')
for i, (code, _, _) in enumerate(ZONES):
    x.append(f'<ListOption id="{i}" displayName="zone_{code.lower()}"/>')
x.append('</ListConfiguration>')
x.append('<ListConfiguration id="secStyle" displayName="cfg_seconds" defaultValue="0">'
         '<ListOption id="0" displayName="sec_dot"/><ListOption id="1" displayName="sec_tick"/>'
         '<ListOption id="2" displayName="sec_off"/></ListConfiguration>')
x.append('<ListConfiguration id="dateStyle" displayName="cfg_top" defaultValue="0">'
         '<ListOption id="0" displayName="top_split"/><ListOption id="1" displayName="top_full"/>'
         '<ListOption id="2" displayName="top_month"/></ListConfiguration>')
x.append('<ListConfiguration id="bgStyle" displayName="cfg_bg" defaultValue="0">'
         + ''.join(f'<ListOption id="{i}" displayName="bg_{n}" icon="ico_bg_{n}"/>' for i, n in enumerate(BG_STYLES)) + '</ListConfiguration>')
x.append('<ListConfiguration id="aodPreview" displayName="cfg_aod_preview" defaultValue="0">'
         '<ListOption id="0" displayName="aodprev_off"/><ListOption id="1" displayName="aodprev_on"/></ListConfiguration>')
x.append('<ListConfiguration id="aodStyle" displayName="cfg_aod_style" defaultValue="0">'
         + ''.join(f'<ListOption id="{i}" displayName="aodst_{st[0]}" icon="ico_aodst_{st[0]}"/>' for i, st in enumerate(AOD_STYLES)) + '</ListConfiguration>')

x.append('</UserConfigurations><Scene backgroundColor="#FF000000">')

x.append(f'<PartDraw x="0" y="0" width="450" height="450"><Rectangle x="0" y="0" width="450" height="450">'
         f'<Fill color="{DIAL_C}"/></Rectangle>{HIDE}</PartDraw>')
# rules (neutral), then dots + edge ticks tinted with the theme's time colour
x.append(f'<PartImage x="0" y="0" width="450" height="450"><Image resource="bg_sport"/>{HIDE}</PartImage>')
x.append('<Group name="pattern" x="0" y="0" width="450" height="450">' + HIDE + '<ListConfiguration id="bgStyle">'
         + ''.join(f'<ListOption id="{i}"><PartImage x="0" y="0" width="450" height="450" '
                   f'tintColor="[CONFIGURATION.theme.4]"><Image resource="bg_{n}"/></PartImage></ListOption>'
                   for i, n in enumerate(BG_STYLES))
         + '</ListConfiguration></Group>')
x.append(f'<PartImage x="0" y="0" width="450" height="450" tintColor="{TIME_C}"><Image resource="bg_ticks"/>{HIDE}</PartImage>')

# battery (top centre)
bx, by, bw, bh = BATT_BOX
x.append('<Group name="battery" x="0" y="0" width="450" height="450">' + HIDE
         + text(bx, by, bw // 2 + 4, bh, '%d', ['[BATTERY_PERCENT]'], 'label_font', BATT_SIZE, TIME_C, 'END')
         + f'<PartImage x="{bx + bw // 2 + 7}" y="{by + (bh - 22) // 2 + 1}" width="22" height="22" tintColor="{ACC_C}"><Image resource="icon_percent"/></PartImage>'
         + '</Group>')


# date: two fonts, split point chosen so the pair sits centred for typical day/month widths
def _w(font, size, samples):
    f = ImageFont.truetype(font, size)
    return sum(f.getlength(t) for t in samples) / len(samples)


_DAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
_MONS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']


def date_pair(opt, left_t, left_p, left_f, left_c, right_t, right_p, right_f, right_c, wl, wr):
    size = DATE_SIZE[opt]
    total = wl + DATE_GAP + wr
    split = round(225 - total / 2 + wl + DATE_GAP / 2)
    h = size + 8
    y = DATE_Y[opt]
    return (text(0, y, split - DATE_GAP // 2, h, left_t, left_p, left_f, size, left_c, 'END')
            + text(split + DATE_GAP // 2, y, 450 - split - DATE_GAP // 2, h, right_t, right_p, right_f, size, right_c, 'START'))


F_THIN_P = os.path.join(RES, 'font/thin_font.otf')
F_TIME_P = os.path.join(RES, 'font/time_font.otf')
DATE_SPLITS = {
    0: (_w(F_THIN_P, DATE_SIZE[0], _DAYS), _w(F_TIME_P, DATE_SIZE[0], ['07'])),
    1: (_w(F_THIN_P, DATE_SIZE[1], _DAYS), _w(F_TIME_P, DATE_SIZE[1], ['07 ' + m for m in _MONS])),
    2: (_w(F_TIME_P, DATE_SIZE[2], ['07']), _w(F_THIN_P, DATE_SIZE[2], _MONS)),
}
x.append('<Group name="date" x="0" y="0" width="450" height="450">' + HIDE + '<ListConfiguration id="dateStyle">')
x.append('<ListOption id="0">' + date_pair(0, '%s', ['[DAY_OF_WEEK_S]'], 'thin_font', ACC_C, '%s', ['[DAY_Z]'], 'time_font', TIME_C, *DATE_SPLITS[0]) + '</ListOption>')
x.append('<ListOption id="1">' + date_pair(1, '%s', ['[DAY_OF_WEEK_S]'], 'thin_font', ACC_C, '%s %s', ['[DAY_Z]', '[MONTH_S]'], 'time_font', TIME_C, *DATE_SPLITS[1]) + '</ListOption>')
x.append('<ListOption id="2">' + date_pair(2, '%s', ['[DAY_Z]'], 'time_font', TIME_C, '%s', ['[MONTH_S]'], 'thin_font', ACC_C, *DATE_SPLITS[2]) + '</ListOption>')
x.append('</ListConfiguration></Group>')

# second zone: city name + time
x.append('<Group name="zone" x="0" y="0" width="450" height="450">' + HIDE + '<ListConfiguration id="zone">')
for i, (code, city, tz) in enumerate(ZONES):
    x.append(f'<ListOption id="{i}">'
             + text(150, 131, 154, 34, city, [], 'label_font', CITY_SIZE, ACC_C, 'CENTER')
             + clock(306, 127, 128, 42, 'hh:mm', 'label_font', ZONE_SIZE, TIME_C, 'START', tz) + '</ListOption>')
x.append('</ListConfiguration></Group>')

# main time (with faint unlit segments)
tx, ty, tw_, th_ = TIME_BOX
x.append(text(tx, ty, tw_, th_, '88:88', [], 'segment_font', TIME_SIZE, GHOST_C, 'CENTER', HIDE))
x.append('<Group name="mainClock" x="0" y="0" width="450" height="450">' + HIDE
         + clock(tx, ty, tw_, th_, 'hh:mm', 'segment_font', TIME_SIZE, TIME_C, 'CENTER') + '</Group>')

# always-on display (ambient only): one ListConfiguration of complete designs; nothing is nested inside it.
def H(c):
    return '#FF' + c
HOUR_ANGLE = '[HOUR_0_11] * 30 + [MINUTE] * 0.5'
MIN_ANGLE = '[MINUTE] * 6'


def only_when(cond):
    """Show this group only when cond is true: otherwise it is moved off-screen. (Alpha is left alone so it
    can't fight the always-on show/hide.)"""
    return f'<Transform target="x" value="{escape(f"({cond}) ? 0 : 1000")}"/>'


def grp(name, inner, extra=''):
    return f'<Group name="{name}" x="0" y="0" width="450" height="450">{extra}{inner}</Group>'


def rotating(angle, shapes):
    return ('<Group name="h" x="0" y="0" width="450" height="450" pivotX="0.5" pivotY="0.5">'
            f'<Transform target="angle" value="{escape(angle)}"/>'
            f'<PartDraw x="0" y="0" width="450" height="450">{shapes}</PartDraw></Group>')


def line(x0, y0, x1, y1, w, col):
    return (f'<Line startX="{x0}" startY="{y0}" endX="{x1}" endY="{y1}">'
            f'<Stroke color="{col}" thickness="{w}" cap="ROUND"/></Line>')


def rect(xc, top, w, h, col):
    return f'<Rectangle x="{xc - w // 2}" y="{top}" width="{w}" height="{h}"><Fill color="{col}"/></Rectangle>'


def circ(xc, yc, r, col):
    return f'<Ellipse x="{xc - r}" y="{yc - r}" width="{2 * r}" height="{2 * r}"><Fill color="{col}"/></Ellipse>'


def zone_line(cx_code_end, y, size, col, code_w=110, time_w=130):
    """Second-zone code + time; the zone is picked with a Condition (a ListConfiguration can't be nested here)."""
    cases = []
    for zi, (code, _, tz) in enumerate(ZONES):
        cases.append((f'[CONFIGURATION.zone] == "{zi}"',
                      text(cx_code_end - code_w, y, code_w, size + 10, code, [], 'label_font', size, col, 'END')
                      + clock(cx_code_end + 10, y - 1, time_w, size + 12, 'hh:mm', 'label_font', size, col, 'START', tz)))
    return condition(cases)


_COND_N = 0


def condition(cases):
    global _COND_N
    _COND_N += 1
    pre = f'c{_COND_N}_'  # expression names unique across the whole file
    exprs = ''.join(f'<Expression name="{pre}{i}"><![CDATA[{e}]]></Expression>' for i, (e, _) in enumerate(cases))
    comps = ''.join(f'<Compare expression="{pre}{i}">{body}</Compare>' for i, (_, body) in enumerate(cases))
    return f'<Condition><Expressions>{exprs}</Expressions>{comps}</Condition>'


# big digital: moves a little each minute
BIG_W, BIG_SIZE = 340, 112
BIG_X = (450 - BIG_W) // 2


def big_digital(col, zone):
    y0 = 150 if zone else 169
    inner = clock(0, 0, BIG_W, BIG_SIZE, 'hh:mm', 'segment_font', BIG_SIZE, col, 'CENTER')
    if zone:
        inner += zone_line(BIG_W // 2 - 4, 118, 38, col)
    return (f'<Group name="big" x="{BIG_X}" y="{y0}" width="{BIG_W}" height="170">'
            f'<Transform target="x" value="{escape(f"{BIG_X} + ([MINUTE] % 5 - 2) * 14")}"/>'
            f'<Transform target="y" value="{escape(f"{y0} + (floor([MINUTE] / 5) % 5 - 2) * 18")}"/>'
            + inner + '</Group>')


def small_digital(col, zone):
    """Small digital readout that swaps between below and above the centre every minute."""
    out = ''
    for k, yc in enumerate((300, 140)):
        inner = clock(145, yc - 30, 160, 60, 'hh:mm', 'segment_font', 54, col, 'CENTER')
        if zone:
            inner += zone_line(220, yc + 30, 22, col, code_w=90, time_w=100)
        out += grp(f'sd{k}', inner, only_when(f"[MINUTE] % 2 == {k}"))
    return out


MINUTE_MARK = '#FF4E4735'


def markers(kind, mark_c):
    if kind == 'bars_min':  # hour bars plus a thin mark for every minute
        img = (f'<PartImage x="0" y="0" width="450" height="450" tintColor="{MINUTE_MARK}"><Image resource="aod_minutes"/></PartImage>'
               f'<PartImage x="0" y="0" width="450" height="450" tintColor="{mark_c}"><Image resource="aod_bars"/></PartImage>')
    elif kind == 'shapes':
        img = '<PartImage x="0" y="0" width="450" height="450"><Image resource="aod_shapes"/></PartImage>'
    else:
        img = (f'<PartImage x="0" y="0" width="450" height="450" tintColor="{mark_c}">'
               f'<Image resource="aod_{kind}"/></PartImage>')
    return grp('m', img, only_when("[MINUTE] % 2 == 0"))  # markers on alternate minutes


def hands(kind, hour, MIN_C, shapes_tip):
    c = 225
    if kind == 'fine':
        return (rotating(HOUR_ANGLE, line(c, c + 18, c, c - 112, 12, hour))
                + rotating(MIN_ANGLE, line(c, c + 22, c, c - 172, 9, MIN_C))
                + f'<PartDraw x="0" y="0" width="450" height="450">{circ(c, c, 8, MIN_C)}{circ(c, c, 3, "#FF000000")}</PartDraw>')
    if kind in ('swissfine', 'swissbold'):
        hw, mw, tail = (16, 12, 30) if kind == 'swissfine' else (22, 18, 34)
        return (rotating(HOUR_ANGLE, rect(c, c - 118, hw, 118 + tail, hour))
                + rotating(MIN_ANGLE, rect(c, c - 184, mw, 184 + tail, MIN_C))
                + f'<PartDraw x="0" y="0" width="450" height="450">{circ(c, c, 5, "#FF000000")}</PartDraw>')
    tip = circ(c, c - 196, 9, '#FF2E5A3A') if shapes_tip else ''
    return (rotating(HOUR_ANGLE, line(c, c, c, c - 100, 30, hour))
            + rotating(MIN_ANGLE, line(c, c, c, c - 196, 5, MIN_C) + tip)
            + f'<PartDraw x="0" y="0" width="450" height="450">{circ(c, c, 6, MIN_C)}</PartDraw>')


def per_minute(make, colours):
    """One copy per minute of a 3-minute colour cycle; a single copy when the colours don't change."""
    if len(set(colours)) == 1:
        return make(H(colours[0]))
    return ''.join(grp(f'cy{k}', make(H(c)), only_when(f"[MINUTE] % 3 == {k}")) for k, c in enumerate(colours))


_DAYS3 = ['SUN', 'MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT']        # DAY_OF_WEEK: 1 = Sunday
_MONS3 = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC']


def lume_date(day_y, date_y, col):
    day = condition([(f'[DAY_OF_WEEK] == {i + 1}', text(150, day_y - 15, 150, 30, d3, [], 'label_font', 20, col, 'CENTER'))
                     for i, d3 in enumerate(_DAYS3)])
    date = condition([(f'[MONTH] == {i + 1}', text(80, date_y - 17, 290, 34, f'%s{m3}%s', ['[DAY_Z]', '[YEAR]'],
                                                   'label_font', 23, col, 'CENTER'))
                      for i, m3 in enumerate(_MONS3)])
    return day + date


def lume_zone(yc, col, size=22):
    """Second-zone line centred as a whole (code + time), using measured widths."""
    lf = ImageFont.truetype(F_LAB, size); tw = lf.getlength('05:09'); gap = 7
    cases = []
    for zi, (code, _, tz) in enumerate(ZONES):
        cw = lf.getlength(code); left = 225 - (cw + gap + tw) / 2; split = round(left + cw)
        cases.append((f'[CONFIGURATION.zone] == "{zi}"',
                      text(split - 120, yc - 16, 120, 32, code, [], 'label_font', size, col, 'END')
                      + clock(split + gap, yc - 17, 120, 34, 'hh:mm', 'label_font', size, col, 'START', tz)))
    return condition(cases)


def lume_digital(yc, col):
    return clock(125, yc - 30, 200, 60, 'hh:mm', 'segment_font', 46, col, 'CENTER') + lume_zone(yc + 36, col)


def rot_img(angle, inner):
    return ('<Group name="hi" x="0" y="0" width="450" height="450" pivotX="0.5" pivotY="0.5">'
            f'<Transform target="angle" value="{escape(angle)}"/>{inner}</Group>')


def lume(bright, dim):
    b, dm = H(bright), H(dim)
    img = lambda res, tint_c=None: (f'<PartImage x="0" y="0" width="450" height="450"'
                                    + (f' tintColor="{tint_c}"' if tint_c else '') + f'><Image resource="{res}"/></PartImage>')
    out = grp('dial', img('aod_lume_dial', dm), only_when('[MINUTE] % 2 == 0'))   # numerals + markers on alternate minutes
    # date and digital time trade places every minute
    out += grp('layA', lume_date(130, 156, dm) + lume_digital(300, dm), only_when('[MINUTE] % 2 == 0'))
    out += grp('layB', lume_digital(150, dm) + lume_date(300, 326, dm), only_when('[MINUTE] % 2 == 1'))
    out += rot_img(HOUR_ANGLE, img('aod_lume_hour_outline') + img('aod_lume_hour_fill', b))
    out += rot_img(MIN_ANGLE, img('aod_lume_min_outline') + img('aod_lume_min_fill', b))
    out += f'<PartDraw x="0" y="0" width="450" height="450">{circ(225, 225, 14, "#FF2A2D2C")}{circ(225, 225, 5, "#FF000000")}</PartDraw>'
    return out


def lume3d(key, dim):
    dm = H(dim)
    img = lambda res: f'<PartImage x="0" y="0" width="450" height="450"><Image resource="{res}"/></PartImage>'
    out = f'<PartDraw x="0" y="0" width="450" height="450">{circ(225, 225, 225, "#FF" + DIAL_GREY.lstrip("#"))}</PartDraw>'
    out += grp('dial', img(f'aod_l3_dial_{key}'), only_when('[MINUTE] % 2 == 0'))   # raised numerals + markers, alternate minutes
    out += grp('layA', lume_date(130, 156, dm) + lume_digital(300, dm), only_when('[MINUTE] % 2 == 0'))
    out += grp('layB', lume_digital(150, dm) + lume_date(300, 326, dm), only_when('[MINUTE] % 2 == 1'))
    # hand shadows rotate about a point offset down-right, so they always fall the same way
    for name, ang in (('hour', HOUR_ANGLE), ('min', MIN_ANGLE)):
        out += (f'<Group name="hs" x="{SHADOW_DX}" y="{SHADOW_DY}" width="450" height="450" pivotX="0.5" pivotY="0.5">'
                f'<Transform target="angle" value="{escape(ang)}"/>{img(f"aod_l3_{name}_shadow")}</Group>')
    out += rot_img(HOUR_ANGLE, img(f'aod_l3_hour_{key}')) + rot_img(MIN_ANGLE, img(f'aod_l3_min_{key}'))
    return out + img('aod_l3_hub')


def draw_style(st):
    sid, _, kind, mk, hk, dig, zone, hours, minute, mark, digc = st
    if kind == 'lume3d':
        return lume3d(sid.split('_')[1], mark)
    if kind == 'lume':
        return lume(hours[0], mark)
    if kind == 'big':
        return per_minute(lambda col: big_digital(col, zone), hours)
    body = markers(mk, H(mark))
    if dig:
        body += small_digital(H(digc), zone)
    return body + per_minute(lambda col: hands(hk, col, H(minute), mk == 'shapes'), hours)


def _per_piece(fragment, ambient_only):
    """Put the show/hide on every group and drawing in the fragment. ambient_only=True: hidden while the
    watch is awake, shown when it dims. False: the opposite (used for the on-screen preview)."""
    import xml.etree.ElementTree as ET
    root = ET.fromstring(f'<R>{fragment}</R>')
    for el in root.iter():
        if el.tag in ('Group', 'PartDraw', 'PartImage', 'PartText', 'DigitalClock'):
            if ambient_only:
                el.set('alpha', '0')
            v = ET.Element('Variant', {'mode': 'AMBIENT', 'target': 'alpha', 'value': '255' if ambient_only else '0'})
            el.insert(0, v)
    return ''.join(ET.tostring(c, encoding='unicode') for c in root)


def aod_list():
    return ('<ListConfiguration id="aodStyle">'
            + ''.join(f'<ListOption id="{i}">{grp("s", draw_style(st))}</ListOption>' for i, st in enumerate(AOD_STYLES))
            + '</ListConfiguration>')


x.append(_per_piece('<Group name="aod" x="0" y="0" width="450" height="450">' + aod_list() + '</Group>', True))
AOD_PREVIEW = _per_piece('<Group name="aodPreview" x="0" y="0" width="450" height="450">'
                         '<PartDraw x="0" y="0" width="450" height="450"><Rectangle x="0" y="0" width="450" height="450">'
                         '<Fill color="#FF000000"/></Rectangle></PartDraw>' + aod_list() + '</Group>', False)

# seconds: red dot or red tick on a real second hand, so it moves every second
def sec_hand(res):
    return ('<Group name="sec" x="0" y="0" width="450" height="450">' + HIDE
            + '<AnalogClock x="0" y="0" width="450" height="450">'
            f'<SecondHand resource="{res}" x="219" y="0" width="12" height="225" pivotX="0.5" pivotY="1.0"/>'
            '</AnalogClock></Group>')


x.append('<ListConfiguration id="secStyle">'
         f'<ListOption id="0">{sec_hand("sec_dot")}</ListOption>'
         f'<ListOption id="1">{sec_hand("sec_tick")}</ListOption>'
         '<ListOption id="2"></ListOption></ListConfiguration>')

# complication slots
for i, (sx, sy, sw, sh, prov, ptype, style) in enumerate(SLOTS):
    types = 'SHORT_TEXT LONG_TEXT RANGED_VALUE SMALL_IMAGE EMPTY' if style == 'wide' else 'SHORT_TEXT RANGED_VALUE SMALL_IMAGE EMPTY'
    x.append(f'<ComplicationSlot x="{sx}" y="{sy}" width="{sw}" height="{sh}" slotId="{i}" displayName="slot_{i + 1}" '
             f'supportedTypes="{types}" isCustomizable="TRUE">')
    x.append(f'<DefaultProviderPolicy defaultSystemProvider="{prov}" defaultSystemProviderType="{ptype}"/>')
    x.append(f'<BoundingBox x="0" y="0" width="{sw}" height="{sh}"/>')
    body = (f'<PartImage x="0" y="{(sh - ICON) // 2}" width="{ICON}" height="{ICON}" tintColor="{ACC_C}">'
            '<Image resource="[COMPLICATION.MONOCHROMATIC_IMAGE]"/></PartImage>'
            + text(ICON + 6, 0, sw - ICON - 6, sh, '%s', ['[COMPLICATION.TEXT]'], 'label_font', DATA_SIZE, TIME_C, 'START'))

    def wrap(inner):  # hide slot content on the always-on display
        return f'<Group name="c{i}" x="0" y="0" width="{sw}" height="{sh}">{HIDE}{inner}</Group>'
    if style == 'wide':  # centred text, no icon
        short = text(0, 0, sw, sh, '%s %s', ['[COMPLICATION.TITLE]', '[COMPLICATION.TEXT]'], 'label_font', INFO_SIZE, TIME_C, 'CENTER')
        x.append(f'<Complication type="LONG_TEXT">{wrap(text(0, 0, sw, sh, "%s", ["[COMPLICATION.TEXT]"], "label_font", INFO_SIZE, TIME_C, "CENTER"))}</Complication>')
        for t in ('SHORT_TEXT', 'RANGED_VALUE'):
            x.append(f'<Complication type="{t}">{wrap(short)}</Complication>')
    else:
        for t in ('SHORT_TEXT', 'RANGED_VALUE'):
            x.append(f'<Complication type="{t}">{wrap(body)}</Complication>')
    x.append('<Complication type="SMALL_IMAGE">' + wrap(f'<PartImage x="{(sw - sh) // 2}" y="0" width="{sh}" height="{sh}">'
             '<Image resource="[COMPLICATION.SMALL_IMAGE]"/></PartImage>') + '</Complication>')
    x.append('</ComplicationSlot>')

# steps + notifications (built in, no setup needed)
sx_, sy_, sw_, sh_ = STEPS_BOX
nx, ny, nw, nh = NOTIF_BOX
x.append('<Group name="builtins" x="0" y="0" width="450" height="450">' + HIDE)
x.append(f'<PartImage x="{sx_}" y="{sy_ + (sh_ - ICON) // 2}" width="{ICON}" height="{ICON}" tintColor="{ACC_C}">'
         '<Image resource="icon_steps"/></PartImage>')
x.append(text(sx_ + ICON + 6, sy_, sw_ - ICON - 6, sh_, '%d', ['[STEP_COUNT]'], 'label_font', DATA_SIZE, TIME_C, 'START'))
x.append(text(nx, ny, nw, nh, '%d new', ['[UNREAD_NOTIFICATION_COUNT]'], 'label_font', NOTIF_SIZE, TIME_C, 'CENTER'))
x.append('</Group>')

# "Preview always-on on screen": shows the chosen always-on design on the normal screen, so it
# can be seen live while choosing in Customise (the editor never shows the dimmed screen itself)
x.append(condition([('[CONFIGURATION.aodPreview] == "1"', AOD_PREVIEW)]))
x.append('</Scene></WatchFace>')

def _one_child_options(xml_text):
    """WFF: each scene ListOption/BooleanOption holds exactly one element; wrap the rest in a Group."""
    import xml.etree.ElementTree as ET
    root = ET.fromstring(xml_text)
    n = 0
    for opt in root.find('Scene').iter():
        if opt.tag not in ('ListOption', 'BooleanOption') or len(opt) == 1:
            continue
        kids = list(opt)
        g = ET.Element('Group', {'name': f'opt{n}', 'x': '0', 'y': '0', 'width': '450', 'height': '450'}); n += 1
        for k in kids:
            opt.remove(k); g.append(k)
        opt.append(g)
    return '<?xml version="1.0" encoding="utf-8"?>\n' + ET.tostring(root, encoding='unicode')


with open(os.path.join(RES, 'raw/watchface.xml'), 'w') as f:
    f.write(_one_child_options('\n'.join(x)) + '\n')
with open(os.path.join(RES, 'values/strings.xml'), 'w') as f:
    f.write('<?xml version="1.0" encoding="utf-8"?>\n<resources>\n')
    for k, v in strings.items():
        f.write(f'    <string name="{k}">{escape(v)}</string>\n')
    f.write('</resources>\n')

# ---------------- art ----------------
S = 4


def P(v):
    return v * S


def polar(r, ang):
    a = math.radians(ang)
    return (P(225) + P(r) * math.sin(a), P(225) - P(r) * math.cos(a))


def curved_text(img, s, radius, center_ang, font, fill, inward_bottom=False):
    """Draw text along a circle. Top half reads clockwise; bottom half reads counter-clockwise."""
    d = ImageDraw.Draw(img)
    widths = [d.textlength(c, font=font) for c in s]
    total = sum(widths) + (len(s) - 1) * P(2)
    circ_deg = 360 / (2 * math.pi * P(radius))
    sign = -1 if inward_bottom else 1
    ang = center_ang - sign * total / 2 * circ_deg
    for c, w in zip(s, widths):
        mid = ang + sign * (w / 2) * circ_deg
        tile = Image.new('RGBA', (int(w) + P(8), font.size + P(8)), (0, 0, 0, 0))
        ImageDraw.Draw(tile).text((P(4), P(2)), c, font=font, fill=fill)
        rot = -mid if not inward_bottom else 180 - mid
        tile = tile.rotate(rot, resample=Image.BICUBIC, expand=True)
        cx, cy = polar(radius, mid)
        img.alpha_composite(tile, (int(cx - tile.width / 2), int(cy - tile.height / 2)))
        ang += sign * (w + P(2)) * circ_deg


TICK_R_OUT, TICK_R_IN, TICK5_R_IN = 223, 214, 206


def background_clean():
    """Neutral rules only (the dots and ticks are separate, tinted layers)."""
    im = Image.new('RGBA', (P(450), P(450)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for yy in (RULE_TOP, RULE_BOT):
        half = math.sqrt(225 ** 2 - (yy - 225) ** 2) - 14
        d.line([P(225 - half), P(yy), P(225 + half), P(yy)], fill=RULE, width=P(2))
    d.line([P(70), P(RULE_INFO), P(380), P(RULE_INFO)], fill=(255, 255, 255, 26), width=P(2))
    return im.resize((450, 450), Image.LANCZOS)


def _in_pattern(xx, yy):
    if RULE_TOP + 1 < yy < RULE_BOT - 1:  # keep the main-time band clean
        return False
    return (xx - 225) ** 2 + (yy - 225) ** 2 <= (TICK5_R_IN - 4) ** 2  # stop inside the tick ring


def _poly_ok(pts, margin=3):
    for px, py in pts:
        if RULE_TOP - margin < py < RULE_BOT + margin:
            return False
        if (px - 225) ** 2 + (py - 225) ** 2 > (TICK5_R_IN - 6) ** 2:
            return False
    return True


def _canvas():
    im = Image.new('RGBA', (P(450), P(450)), (0, 0, 0, 0)); return im, ImageDraw.Draw(im)


def _done(im):
    return im.resize((450, 450), Image.LANCZOS)


# Pattern art is white at full strength; the theme's pattern colour sets how bright it looks.
def dots_layer():
    im, d = _canvas()
    for yy in range(4, 450, 6):
        for xx in range(4, 450, 6):
            if _in_pattern(xx, yy):
                d.ellipse([P(xx) - 5, P(yy) - 5, P(xx) + 5, P(yy) + 5], fill=(255, 255, 255, 255))
    return _done(im)


def solid_layer():
    im, d = _canvas(); r = TICK5_R_IN - 2
    d.ellipse([P(225 - r), P(225 - r), P(225 + r), P(225 + r)], fill=(255, 255, 255, 96))
    d.rectangle([0, P(RULE_TOP + 1), P(450), P(RULE_BOT - 1)], fill=(0, 0, 0, 0))
    return _done(im)


def hex_layer(size=5.5):
    im, d = _canvas(); w = math.sqrt(3) * size; h = 1.5 * size; row = 0; y = -size
    while y < 460:
        x_ = -w + (w / 2 if row % 2 else 0)
        while x_ < 460:
            pts = [(x_ + size * math.cos(math.radians(60 * k + 30)), y + size * math.sin(math.radians(60 * k + 30))) for k in range(6)]
            if _poly_ok(pts):
                d.polygon([(P(px), P(py)) for px, py in pts], outline=(255, 255, 255, 255), width=4)
            x_ += w
        y += h; row += 1
    return _done(im)


def carbon_layer():
    im, d = _canvas(); st = 8
    for yy in range(0, 450, st):
        for xx in range(0, 450, st):
            if not _in_pattern(xx + st / 2, yy + st / 2):
                continue
            if ((xx // st) + (yy // st)) % 2:
                d.line([P(xx), P(yy + st), P(xx + st), P(yy)], fill=(255, 255, 255, 220), width=P(2))
            else:
                d.line([P(xx), P(yy), P(xx + st), P(yy + st)], fill=(255, 255, 255, 130), width=P(2))
    return _done(im)


def _bar(d, ang, r_in, r_out, width, col):
    a = math.radians(ang); ux, uy = math.sin(a), -math.cos(a); px, py = -uy, ux; w = width / 2 * S
    p0 = (P(225) + ux * P(r_in), P(225) + uy * P(r_in)); p1 = (P(225) + ux * P(r_out), P(225) + uy * P(r_out))
    d.polygon([(p0[0] + px * w, p0[1] + py * w), (p1[0] + px * w, p1[1] + py * w),
               (p1[0] - px * w, p1[1] - py * w), (p0[0] - px * w, p0[1] - py * w)], fill=col)


def aod_bars():
    im, d = _canvas()
    for k in range(12):
        big_ = k % 3 == 0
        _bar(d, k * 30, 172 if big_ else 182, 206, 9 if big_ else 7, (255, 255, 255, 255))
    return _done(im)


def aod_minutes():
    im, d = _canvas()
    for k in range(60):
        if k % 5:
            _bar(d, k * 6, 196, 206, 3, (255, 255, 255, 255))
    return _done(im)


def aod_dots():
    im, d = _canvas()
    for k in range(12):
        r = (7 if k % 3 == 0 else 4.5) * S; cx, cy = polar(192, k * 30)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 255, 255, 255))
    return _done(im)


AOD_SHAPE_COLS = ['#5A5C5E', '#4C3466', '#2E5A3A', '#6A2A2A', '#2C4466', '#6A5A2A']


def aod_shapes():
    im, d = _canvas(); kinds = ['circle', 'hex', 'bar', 'square', 'tri', 'diamond'] * 2
    for k in range(12):
        kind = kinds[(k * 5) % 12]; col = AOD_SHAPE_COLS[k % len(AOD_SHAPE_COLS)]
        x_, y_ = polar(190, k * 30); sz = 11 * S
        if kind == 'circle':
            d.ellipse([x_ - sz, y_ - sz, x_ + sz, y_ + sz], fill=col)
        elif kind == 'hex':
            d.polygon([(x_ + sz * math.cos(math.radians(60 * j)), y_ + sz * math.sin(math.radians(60 * j))) for j in range(6)], fill=col)
        elif kind == 'square':
            d.rounded_rectangle([x_ - sz * .85, y_ - sz * .85, x_ + sz * .85, y_ + sz * .85], radius=sz * .3, fill=col)
        elif kind == 'tri':
            d.polygon([(x_, y_ - sz), (x_ + sz, y_ + sz * .8), (x_ - sz, y_ + sz * .8)], fill=col)
        elif kind == 'diamond':
            d.polygon([(x_, y_ - sz), (x_ + sz, y_), (x_, y_ + sz), (x_ - sz, y_)], fill=col)
        else:
            d.line([(x_ - sz * .4, y_ + sz), (x_ + sz * .4, y_ - sz)], fill=col, width=round(sz * .55))
    return _done(im)


def ticks_layer():
    im = Image.new('RGBA', (P(450), P(450)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for k in range(60):
        major = k % 5 == 0
        r_in = TICK5_R_IN if major else TICK_R_IN
        d.line([polar(r_in, k * 6), polar(TICK_R_OUT, k * 6)],
               fill=(255, 255, 255, TICK5_A if major else TICK_A), width=P(3 if major else 2))
    return im.resize((450, 450), Image.LANCZOS)


def make_icons():
    big = 96
    st = Image.new('RGBA', (big, big), (0, 0, 0, 0)); d = ImageDraw.Draw(st)
    for ox, oy in ((14, 8), (50, 30)):  # two footprints
        d.ellipse([ox, oy, ox + 30, oy + 42], fill='white')
        d.ellipse([ox + 4, oy + 46, ox + 26, oy + 62], fill='white')
    pc = Image.new('RGBA', (big, big), (0, 0, 0, 0)); d = ImageDraw.Draw(pc)
    fnt = ImageFont.truetype(F_LAB, 92); l, tp, r, b = d.textbbox((0, 0), '%', font=fnt)
    d.text(((big - (r - l)) / 2 - l, (big - (b - tp)) / 2 - tp), '%', font=fnt, fill='white')
    return st, pc


ICON_STEPS, ICON_PCT = make_icons()
_sd = Image.new('RGBA', (12 * 4, 225 * 4), (0, 0, 0, 0))
ImageDraw.Draw(_sd).ellipse([8, 20, 40, 52], fill='#E3262C')  # 8px dot centred 9px below the top edge
_sd.resize((12, 225), Image.LANCZOS).save(os.path.join(RES, 'drawable/sec_dot.png'))
_st = Image.new('RGBA', (12 * 4, 225 * 4), (0, 0, 0, 0))
ImageDraw.Draw(_st).rectangle([18, 8, 30, 76], fill='#E3262C')  # 3px x 17px tick over the tick ring
_st.resize((12, 225), Image.LANCZOS).save(os.path.join(RES, 'drawable/sec_tick.png'))
ICON_STEPS.resize((48, 48), Image.LANCZOS).save(os.path.join(RES, 'drawable/icon_steps.png'))
ICON_PCT.resize((48, 48), Image.LANCZOS).save(os.path.join(RES, 'drawable/icon_percent.png'))


def tint(img, col):
    c = Image.new('RGBA', img.size, col); c.putalpha(img.getchannel('A')); return c


bg = background_clean()
bg.save(os.path.join(RES, 'drawable/bg_sport.png'))
DOTS, TICKS = dots_layer(), ticks_layer()
TICKS.save(os.path.join(RES, 'drawable/bg_ticks.png'))
PATTERNS = {'dots': DOTS, 'solid': solid_layer(), 'hex': hex_layer(), 'carbon': carbon_layer()}
for _n, _im in PATTERNS.items():
    _im.save(os.path.join(RES, f'drawable/bg_{_n}.png'))
aod_bars().save(os.path.join(RES, 'drawable/aod_bars.png'))
aod_dots().save(os.path.join(RES, 'drawable/aod_dots.png'))
aod_minutes().save(os.path.join(RES, 'drawable/aod_minutes.png'))
aod_shapes().save(os.path.join(RES, 'drawable/aod_shapes.png'))


# ---- option icons: the editor shows these while you scroll the choices (the always-on display
# itself is only visible when the watch dims, so it can't be previewed live) ----
ICO = 160


def _ico_canvas():
    im = Image.new('RGBA', (P(450), P(450)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse([0, 0, P(450) - 1, P(450) - 1], fill='#000000', outline='#3A3A3A', width=P(6))
    return im, d


def _ico_done(im):
    return im.resize((ICO, ICO), Image.LANCZOS)


def _pt(r, ang):
    return polar(r, ang)


def _round_line(d, ang, length, width, tail, col):
    p0, p1 = _pt(-tail, ang), _pt(length, ang); w = P(width)
    d.line([p0, p1], fill=col, width=round(w))
    for x_, y_ in (p0, p1):
        d.ellipse([x_ - w / 2, y_ - w / 2, x_ + w / 2, y_ + w / 2], fill=col)


def aod_style_icon(style, hand='#9A9EA2', mark='#55595C'):
    im, d = _ico_canvas()
    ha, ma = 10 * 30 + 9 * 0.5, 9 * 6
    if style == 'digital':
        f = ImageFont.truetype(F_SEG, P(118)); t_ = '10:09'
        tw = d.textlength(t_, font=f); asc, desc = f.getmetrics()
        d.text((P(225) - tw / 2, P(225) - (asc + desc) / 2 - P(10)), t_, font=f, fill=hand)
        return _ico_done(im)
    if style == 'shapes':
        r = P(92); d.ellipse([P(225) - r, P(225) - r, P(225) + r, P(225) + r], fill='#201C1C')
        im.alpha_composite(aod_shapes_big()); d = ImageDraw.Draw(im)
    elif style == 'pill':
        for k in range(12):
            r = P(10 if k % 3 == 0 else 7); cx, cy = _pt(192, k * 30)
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=mark)
    else:
        for k in range(12):
            big_ = k % 3 == 0
            _bar(d, k * 30, 168 if big_ else 180, 206, 14 if big_ else 10, mark)
    if style == 'fine':
        _round_line(d, ha, 112, 16, 18, hand); _round_line(d, ma, 172, 12, 22, hand)
    elif style in ('swissfine', 'swissbold'):
        hw, mw = (20, 15) if style == 'swissfine' else (30, 23)
        _bar(d, ha, -34, 118, hw, hand); _bar(d, ma, -34, 184, mw, hand)
    else:
        _round_line(d, ha, 100, 36, 0, hand); d.line([_pt(0, ma), _pt(196, ma)], fill='#8A8D90', width=P(8))
        if style == 'shapes':
            cx, cy = _pt(196, ma); r = P(12); d.ellipse([cx - r, cy - r, cx + r, cy + r], fill='#4F9A63')
    r = P(8); d.ellipse([P(225) - r, P(225) - r, P(225) + r, P(225) + r], fill='#000000')
    return _ico_done(im)


def aod_shapes_big():
    # brighter copy of the shape markers for the icon (the real ones are dimmed for always-on)
    src = aod_shapes().resize((P(450), P(450)), Image.LANCZOS)
    px = src.load()
    w_, h_ = src.size
    out = Image.new('RGBA', src.size, (0, 0, 0, 0)); po = out.load()
    for yy in range(0, h_):
        for xx in range(0, w_):
            r_, g_, b_, a_ = px[xx, yy]
            if a_:
                po[xx, yy] = (min(255, r_ * 2), min(255, g_ * 2), min(255, b_ * 2), a_)
    return out


def aod_colour_icon(name):
    im, d = _ico_canvas(); r = P(150); box = [P(225) - r, P(225) - r, P(225) + r, P(225) + r]
    show = {'grey': '#8A8D90', 'darker': '#5A5C5E', 'red': '#B0262E'}
    if name == 'cycle':
        for k, col in enumerate(('#8A8D90', '#B0262E', '#9FB38F')):
            d.pieslice(box, -90 + k * 120, 30 + k * 120, fill=col)
    elif name == 'theme':
        for k, col in enumerate(('#CFE2C6', '#E8A84A', '#BFE3F7', '#A3161C')):
            d.pieslice(box, -90 + k * 90, k * 90, fill=col)
        r2 = P(70); d.ellipse([P(225) - r2, P(225) - r2, P(225) + r2, P(225) + r2], fill='#000000')
    else:
        d.ellipse(box, fill=show[name])
    return _ico_done(im)


def bg_icon(name):
    im = Image.new('RGBA', (450, 450), '#0E0F10')
    col = '#7A7E82' if name != 'solid' else '#2A2C2E'
    im.alpha_composite(tint(PATTERNS[name], col))
    mask = Image.new('L', im.size, 0); ImageDraw.Draw(mask).ellipse([0, 0, 449, 449], fill=255)
    out = Image.new('RGBA', im.size, (0, 0, 0, 0)); out.paste(im, mask=mask)
    # zoom into a fully patterned area above the time band, shown as a round swatch
    sw = out.crop((160, 30, 290, 160)).resize((ICO, ICO), Image.LANCZOS)
    m2 = Image.new('L', sw.size, 0); ImageDraw.Draw(m2).ellipse([0, 0, ICO - 1, ICO - 1], fill=255)
    res = Image.new('RGBA', sw.size, (0, 0, 0, 0)); res.paste(sw, mask=m2)
    ImageDraw.Draw(res).ellipse([1, 1, ICO - 2, ICO - 2], outline='#3A3A3A', width=2)
    return res


# Always-on style icons are made by tools/aod_icons.py



def preview(tc='#B5B8BA', ac='#3E4144', dial='#0E0F10', sec=42, sec_style='dot', bgs='dots'):
    im = Image.new('RGBA', bg.size, dial)
    im.alpha_composite(bg)
    patc = '#' + toward(tc.lstrip('#'), dial.lstrip('#'), 0.030)
    im.alpha_composite(tint(PATTERNS[bgs], patc))
    im.alpha_composite(tint(TICKS, tc))
    d = ImageDraw.Draw(im)

    def t(box, s_, font, size, col, align='center'):
        # emulate WFF: line box (ascent .86 + descent .14 of size... approximated by font metrics) centred in box
        fnt = ImageFont.truetype(font, size)
        x0, y0, w, h = box
        asc, desc = fnt.getmetrics()
        tw = d.textlength(s_, font=fnt)
        yy = y0 + (h - (asc + desc)) / 2
        xx = {'center': x0 + (w - tw) / 2, 'start': x0, 'end': x0 + w - tw}[align]
        d.text((xx, yy), s_, font=fnt, fill=col)

    def icon(img, size, pos):
        nonlocal d
        im.alpha_composite(tint(img, ac).resize((size, size), Image.LANCZOS), pos)
        d = ImageDraw.Draw(im)

    bx, by, bw, bh = BATT_BOX
    t((bx, by, bw // 2 + 4, bh), '67', F_LAB, BATT_SIZE, tc, 'end'); icon(ICON_PCT, 22, (bx + bw // 2 + 7, by + (bh - 22) // 2 + 1))
    wl, wr = DATE_SPLITS[0]
    size = DATE_SIZE[0]; split = round(225 - (wl + DATE_GAP + wr) / 2 + wl + DATE_GAP / 2)
    t((0, DATE_Y[0], split - DATE_GAP // 2, size + 8), 'Sat', F_THIN, size, ac, 'end')
    t((split + DATE_GAP // 2, DATE_Y[0], 450, size + 8), '05', F_TIME, size, tc, 'start')
    sx, sy, sw, sh = SLOTS[0][:4]
    t((sx, sy, ICON, sh), '☀', F_LAB, 26, ac, 'start'); t((sx + ICON + 6, sy, sw, sh), '15:53', F_LAB, DATA_SIZE, tc, 'start')
    t((150, 131, 154, 34), 'NEW YORK', F_LAB, CITY_SIZE, ac)
    t((306, 127, 128, 42), '02:56', F_LAB, ZONE_SIZE, tc, 'start')
    tx, ty, tw_, th_ = TIME_BOX
    fnt = ImageFont.truetype(F_SEG, TIME_SIZE)
    adv = d.textlength('88:88', font=fnt)
    gx = tx + (tw_ - adv) / 2
    gy = ty + (th_ - TIME_SIZE) / 2 + 0.86 * TIME_SIZE - fnt.getmetrics()[0]
    lay = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(lay).text((gx, gy), '88:88', font=fnt, fill=tc + '26')
    im.alpha_composite(lay); d = ImageDraw.Draw(im)
    d.text((gx, gy), '07:56', font=fnt, fill=tc)
    sx, sy, sw, sh = STEPS_BOX
    icon(ICON_STEPS, ICON, (sx, sy + (sh - ICON) // 2)); t((sx + ICON + 6, sy, sw, sh), '6214', F_LAB, DATA_SIZE, tc, 'start')
    sx, sy, sw, sh = SLOTS[1][:4]
    d.rounded_rectangle([sx + 3, sy + 8, sx + 27, sy + 34], radius=4, outline=ac, width=3)
    t((sx + ICON + 6, sy, sw, sh), '09:30', F_LAB, DATA_SIZE, tc, 'start')
    sx, sy, sw, sh = SLOTS[2][:4]
    t((sx, sy, ICON, sh), '♥', F_LAB, 28, ac, 'start'); t((sx + ICON + 6, sy, sw, sh), '72', F_LAB, DATA_SIZE, tc, 'start')
    t(SLOTS[3][:4], 'Cloudy 9°', F_LAB, INFO_SIZE, tc)
    t(NOTIF_BOX, '2 new', F_LAB, NOTIF_SIZE, tc)
    a = math.radians(sec * 6); cx, cy = 225 + 216 * math.sin(a), 225 - 216 * math.cos(a)
    if sec_style == 'dot':
        d.ellipse([cx - 4, cy - 4, cx + 4, cy + 4], fill='#E3262C')
    else:
        d.line([(225 + 206 * math.sin(a), 225 - 206 * math.cos(a)), (225 + 223 * math.sin(a), 225 - 223 * math.cos(a))], fill='#E3262C', width=3)
    mask = Image.new('L', im.size, 0)
    ImageDraw.Draw(mask).ellipse([0, 0, 449, 449], fill=255)
    out = Image.new('RGBA', im.size, (0, 0, 0, 0))
    out.paste(im, mask=mask)
    return out


def th(i):
    _, _, tc, ac, bgc = THEMES[i]
    return '#' + tc, '#' + ac, '#' + bgc


preview(*th(0)).save(os.path.join(RES, 'drawable/preview.png'))
os.makedirs(os.path.join(ROOT, 'docs'), exist_ok=True)
preview(*th(0)).save(os.path.join(ROOT, 'docs/preview.png'))
fl = ImageFont.truetype(F_LAB, 30)
COLS = 4
sheet = Image.new('RGBA', (COLS * 470 + 20, ((len(THEMES) + COLS - 1) // COLS) * 520 + 20), (32, 32, 32, 255))
sd = ImageDraw.Draw(sheet)
for i, (tid, lab, *_r) in enumerate(THEMES):
    ox, oy = 20 + (i % COLS) * 470, 20 + (i // COLS) * 520
    sheet.alpha_composite(preview(*th(i)), (ox, oy))
    tw = sd.textlength(lab, font=fl)
    sd.text((ox + 225 - tw / 2, oy + 465), lab, font=fl, fill='#EEEEEE')
sheet.save(os.path.join(ROOT, 'docs/colour_options_preview.png'))
print('ok')

# seconds styles side by side (Pale LCD)
_pi = next(i for i, t_ in enumerate(THEMES) if t_[0] == 'pale')
_ss = Image.new('RGBA', (2 * 470 + 20, 540), (32, 32, 32, 255)); _sd2 = ImageDraw.Draw(_ss)
for k, (st_, lab) in enumerate((('dot', 'Seconds: red dot'), ('tick', 'Seconds: red tick'))):
    _ss.alpha_composite(preview(*th(_pi), sec=10, sec_style=st_), (20 + k * 470, 20))
    tw = _sd2.textlength(lab, font=fl); _sd2.text((20 + k * 470 + 225 - tw / 2, 485), lab, font=fl, fill='#EEEEEE')
_ss.save(os.path.join(ROOT, 'docs/seconds_styles.png'))

for _n in BG_STYLES:
    bg_icon(_n).save(os.path.join(RES, f'drawable/ico_bg_{_n}.png'))
_strip = Image.new('RGBA', ((len(AOD_STYLES) + len(BG_STYLES)) * (ICO + 10) + 10, ICO + 20), (32, 32, 32, 255))
for _k, _n in enumerate([f'ico_aodst_{st[0]}' for st in AOD_STYLES] + [f'ico_bg_{n}' for n in BG_STYLES]):
    _strip.alpha_composite(Image.open(os.path.join(RES, f'drawable/{_n}.png')).convert('RGBA'), (10 + _k * (ICO + 10), 10))
_strip.save(os.path.join(ROOT, 'docs/option_icons.png'))
