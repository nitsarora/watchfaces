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

TIME_C = '[CONFIGURATION.theme.0]'
GHOST_C = '[CONFIGURATION.theme.1]'
ACC_C = '[CONFIGURATION.theme.2]'
DIAL_C = '[CONFIGURATION.theme.3]'

RULE = (255, 255, 255, 46)
DOT_A, TICK_A, TICK5_A = 80, 120, 220   # alpha of the white art that is tinted with the time colour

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

strings = {'app_name': 'Field Sport', 'cfg_theme': 'Theme', 'cfg_aod': 'Always-on colour',
           'aod_grey': 'Deep grey', 'aod_darker': 'Darker grey', 'aod_red': 'Deep red',
           'cfg_zone': 'Second time zone', 'cfg_seconds': 'Seconds marker', 'cfg_top': 'Date style',
           'top_split': 'SAT 05', 'top_full': 'SAT 05 DEC', 'top_month': '05 DEC',
           'sec_dot': 'Red dot', 'sec_tick': 'Red tick', 'sec_off': 'Off',
           'slot_1': 'Left of city (e.g. sunset)', 'slot_2': 'Under time, middle (e.g. alarm)',
           'slot_3': 'Under time, right', 'slot_4': 'Wide line (e.g. weather)'}
for tid, lab, *_ in THEMES:
    strings['theme_' + tid] = lab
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
    x.append(f'<ColorOption id="{i}" displayName="theme_{tid}" colors="#FF{tc} #26{tc} #FF{ac} #FF{bgc}"/>')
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
x.append('<ColorConfiguration id="aodColor" displayName="cfg_aod" defaultValue="0">'
         '<ColorOption id="0" displayName="aod_grey" colors="#FF3A3C3E"/>'
         '<ColorOption id="1" displayName="aod_darker" colors="#FF2A2B2C"/>'
         '<ColorOption id="2" displayName="aod_red" colors="#FF3E0E11"/></ColorConfiguration>')
x.append('</UserConfigurations><Scene backgroundColor="#FF000000">')

x.append(f'<PartDraw x="0" y="0" width="450" height="450"><Rectangle x="0" y="0" width="450" height="450">'
         f'<Fill color="{DIAL_C}"/></Rectangle>{HIDE}</PartDraw>')
# rules (neutral), then dots + edge ticks tinted with the theme's time colour
x.append(f'<PartImage x="0" y="0" width="450" height="450"><Image resource="bg_sport"/>{HIDE}</PartImage>')
x.append(f'<PartImage x="0" y="0" width="450" height="450" tintColor="{TIME_C}"><Image resource="bg_dots"/>{HIDE}</PartImage>')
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

# always-on: dim, smaller time that moves to one of 25 positions, a new one each minute
AOD_X, AOD_Y, AOD_W, AOD_H = 95, 175, 260, 124
x.append(f'<Group name="aodClock" x="{AOD_X}" y="{AOD_Y}" width="{AOD_W}" height="{AOD_H}" alpha="0">'
         '<Variant mode="AMBIENT" target="alpha" value="255"/>'
         f'<Transform target="x" value="{escape(f"{AOD_X} + ([MINUTE] % 5 - 2) * 20")}"/>'
         f'<Transform target="y" value="{escape(f"{AOD_Y} + (floor([MINUTE] / 5) % 5 - 2) * 30")}"/>'
         + clock(0, 0, AOD_W, 80, 'hh:mm', 'segment_font', 76, '[CONFIGURATION.aodColor.0]', 'CENTER')
         + '<ListConfiguration id="zone">'
         + ''.join(f'<ListOption id="{i}">'
                   + text(14, 86, 104, 34, code, [], 'label_font', 27, '[CONFIGURATION.aodColor.0]', 'END')
                   + clock(128, 84, 124, 36, 'hh:mm', 'label_font', 30, '[CONFIGURATION.aodColor.0]', 'START', tz)
                   + '</ListOption>' for i, (code, _, tz) in enumerate(ZONES))
         + '</ListConfiguration></Group>')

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

x.append('</Scene></WatchFace>')

with open(os.path.join(RES, 'raw/watchface.xml'), 'w') as f:
    f.write('\n'.join(x) + '\n')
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


def dots_layer():
    im = Image.new('RGBA', (P(450), P(450)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for yy in range(4, 450, 6):
        if RULE_TOP + 1 < yy < RULE_BOT - 1:  # keep the main-time band clean
            continue
        for xx in range(4, 450, 6):
            if (xx - 225) ** 2 + (yy - 225) ** 2 > (TICK5_R_IN - 4) ** 2:  # stop inside the tick ring
                continue
            d.ellipse([P(xx) - 5, P(yy) - 5, P(xx) + 5, P(yy) + 5], fill=(255, 255, 255, DOT_A))
    return im.resize((450, 450), Image.LANCZOS)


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
DOTS.save(os.path.join(RES, 'drawable/bg_dots.png'))
TICKS.save(os.path.join(RES, 'drawable/bg_ticks.png'))


def preview(tc='#B5B8BA', ac='#3E4144', dial='#0E0F10', sec=42, sec_style='dot'):
    im = Image.new('RGBA', bg.size, dial)
    im.alpha_composite(bg)
    im.alpha_composite(tint(DOTS, tc))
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
