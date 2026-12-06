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

DOT, TRACK, TICK, LABEL = (255, 255, 255, 14), (255, 255, 255, 22), (255, 255, 255, 60), (255, 255, 255, 70)

# geometry
R_ARC = 206
# Built-in readouts (always shown, no setup needed): battery (top), steps (under time), notifications (bottom)
BATT_BOX = (290, 48, 72, 26)  # top-right, clear of Samsung's status icons at 12 o'clock
STEPS_BOX = (50, 300, 118, 32)
NOTIF_BOX = (165, 384, 120, 28)
# Tap-to-choose complication slots (assign in Customise > Complications)
SLOTS = [  # x, y, w, h, style, default provider, type
    (44, 144, 112, 28, 'left', 'SUNRISE_SUNSET', 'SHORT_TEXT'),
    (172, 300, 112, 32, 'left', 'NEXT_EVENT', 'SHORT_TEXT'),
]

strings = {'app_name': 'Field Sport', 'cfg_theme': 'Theme', 'cfg_aod': 'Always-on colour',
           'aod_grey': 'Deep grey', 'aod_darker': 'Darker grey', 'aod_red': 'Deep red',
           'cfg_zone': 'Second time zone', 'cfg_seconds': 'Seconds gauge', 'cfg_top': 'Date style',
           'cfg_bottom': 'Info line', 'top_split': 'SAT 05', 'top_full': 'SAT 05 DEC', 'top_month': '05 DEC',
           'bottom_weather': 'Weather', 'bottom_vitals': 'Heart rate + steps', 'bottom_none': 'Hidden',
           'slot_1': 'Left of city (e.g. sunset)', 'slot_2': 'Under time (e.g. alarm)'}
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


def arc_fill(start, sweep_expr, from_end):
    """Arc on the bezel. from_end: fill grows upward on right side (start moves)."""
    if from_end:  # right side: end fixed at 150, start = 150 - 120*f
        return (f'<Arc centerX="225" centerY="225" width="{2 * R_ARC}" height="{2 * R_ARC}" startAngle="150" endAngle="150">'
                f'<Stroke color="{ACC_C}" thickness="6" cap="ROUND"/>'
                f'<Transform target="startAngle" value="{escape(f"150 - 120 * ({sweep_expr})")}"/></Arc>')
    return (f'<Arc centerX="225" centerY="225" width="{2 * R_ARC}" height="{2 * R_ARC}" startAngle="210" endAngle="210">'
            f'<Stroke color="{ACC_C}" thickness="6" cap="ROUND"/>'
            f'<Transform target="endAngle" value="{escape(f"210 + 120 * ({sweep_expr})")}"/></Arc>')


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
x.append('<BooleanConfiguration id="showSeconds" displayName="cfg_seconds" defaultValue="TRUE"/>')
x.append('<ListConfiguration id="dateStyle" displayName="cfg_top" defaultValue="0">'
         '<ListOption id="0" displayName="top_split"/><ListOption id="1" displayName="top_full"/>'
         '<ListOption id="2" displayName="top_month"/></ListConfiguration>')
x.append('<ListConfiguration id="infoLine" displayName="cfg_bottom" defaultValue="0">'
         '<ListOption id="0" displayName="bottom_weather"/><ListOption id="1" displayName="bottom_vitals"/>'
         '<ListOption id="2" displayName="bottom_none"/></ListConfiguration>')
x.append('<ColorConfiguration id="aodColor" displayName="cfg_aod" defaultValue="0">'
         '<ColorOption id="0" displayName="aod_grey" colors="#FF3A3C3E"/>'
         '<ColorOption id="1" displayName="aod_darker" colors="#FF2A2B2C"/>'
         '<ColorOption id="2" displayName="aod_red" colors="#FF3E0E11"/></ColorConfiguration>')
x.append('</UserConfigurations><Scene backgroundColor="#FF000000">')

x.append(f'<PartDraw x="0" y="0" width="450" height="450"><Rectangle x="0" y="0" width="450" height="450">'
         f'<Fill color="{DIAL_C}"/></Rectangle><Variant mode="AMBIENT" target="alpha" value="0"/></PartDraw>')
x.append('<PartImage x="0" y="0" width="450" height="450"><Image resource="bg_sport"/>'
         '<Variant mode="AMBIENT" target="alpha" value="0"/></PartImage>')

# bezel gauges: left = step goal, right = watch battery
x.append('<PartDraw x="0" y="0" width="450" height="450">' + HIDE)
x.append(arc_fill(0, 'clamp([STEP_COUNT] / max(6000, [STEP_GOAL]), 0, 1)', False))
x.append(arc_fill(0, 'clamp([BATTERY_PERCENT] / 100, 0, 1)', True))
x.append('</PartDraw>')

# date
x.append('<Group name="date" x="0" y="0" width="450" height="450">' + HIDE)
x.append('<ListConfiguration id="dateStyle">')
x.append('<ListOption id="0">'
         + text(90, 78, 132, 56, '%s', ['[DAY_OF_WEEK_S]'], 'thin_font', 52, ACC_C, 'END')
         + text(230, 78, 130, 56, '%s', ['[DAY_Z]'], 'time_font', 52, TIME_C, 'START') + '</ListOption>')
x.append('<ListOption id="1">'
         + text(60, 82, 165, 50, '%s', ['[DAY_OF_WEEK_S]'], 'thin_font', 42, ACC_C, 'END')
         + text(233, 82, 160, 50, '%s %s', ['[DAY_Z]', '[MONTH_S]'], 'time_font', 42, TIME_C, 'START') + '</ListOption>')
x.append('<ListOption id="2">'
         + text(90, 78, 132, 56, '%s', ['[DAY_Z]'], 'time_font', 52, TIME_C, 'END')
         + text(230, 78, 130, 56, '%s', ['[MONTH_S]'], 'thin_font', 52, ACC_C, 'START') + '</ListOption>')
x.append('</ListConfiguration></Group>')

# day-progress bar on the upper rule
x.append(f'<PartDraw x="0" y="0" width="450" height="450">{HIDE}'
         f'<Rectangle x="214" y="135" width="150" height="5"><Fill color="{ACC_C}"/>'
         f'<Transform target="width" value="{escape("150 * ([HOUR_0_23] * 60 + [MINUTE]) / 1440")}"/></Rectangle></PartDraw>')

# second zone: city name + time
x.append('<Group name="zone" x="0" y="0" width="450" height="450">' + HIDE + '<ListConfiguration id="zone">')
for i, (code, city, tz) in enumerate(ZONES):
    x.append(f'<ListOption id="{i}">'
             + text(158, 145, 150, 26, city, [], 'label_font', 20, ACC_C, 'CENTER')
             + clock(310, 144, 96, 28, 'hh:mm', 'label_font', 22, TIME_C, 'START', tz) + '</ListOption>')
x.append('</ListConfiguration></Group>')

# main time + am/pm
x.append(text(40, 182, 370, 106, '88:88', [], 'segment_font', 110, GHOST_C, 'CENTER', HIDE))
x.append('<Group name="mainClock" x="0" y="0" width="450" height="450">' + HIDE
         + clock(40, 182, 370, 106, 'hh:mm', 'segment_font', 110, TIME_C, 'CENTER') + '</Group>')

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
x.append(text(296, 326, 34, 22, '%s', ['[AMPM_STRING]'], 'label_font', 17, ACC_C, 'START', HIDE))

# seconds ruler (ticks in background, moving marker + number)
x.append('<BooleanConfiguration id="showSeconds"><BooleanOption id="TRUE">'
         f'<Group name="secs" x="0" y="0" width="450" height="450">{HIDE}'
         f'<PartDraw x="0" y="0" width="450" height="450"><Rectangle x="292" y="306" width="3" height="18">'
         f'<Fill color="{TIME_C}"/><Transform target="x" value="{escape("292 + [SECOND] * 104 / 59")}"/></Rectangle></PartDraw>'
         + clock(292, 326, 108, 22, 'ss', 'label_font', 18, TIME_C, 'CENTER')
         + '</Group></BooleanOption><BooleanOption id="FALSE"></BooleanOption></BooleanConfiguration>')

# complication slots
for i, (sx, sy, sw, sh, style, prov, ptype) in enumerate(SLOTS):
    x.append(f'<ComplicationSlot x="{sx}" y="{sy}" width="{sw}" height="{sh}" slotId="{i}" displayName="slot_{i + 1}" '
             'supportedTypes="SHORT_TEXT RANGED_VALUE SMALL_IMAGE EMPTY" isCustomizable="TRUE">')
    x.append(f'<DefaultProviderPolicy defaultSystemProvider="{prov}" defaultSystemProviderType="{ptype}"/>')
    x.append(f'<BoundingBox x="0" y="0" width="{sw}" height="{sh}"/>')
    ts = 24 if sh >= 32 else 22
    if style == 'left':
        body = (f'<PartImage x="0" y="{(sh - 24) // 2}" width="24" height="24" tintColor="{ACC_C}">'
                '<Image resource="[COMPLICATION.MONOCHROMATIC_IMAGE]"/></PartImage>'
                + text(30, 0, sw - 30, sh, '%s', ['[COMPLICATION.TEXT]'], 'label_font', ts, TIME_C, 'START'))
    else:
        body = text(0, 0, sw, sh, '%s', ['[COMPLICATION.TEXT]'], 'label_font', ts, TIME_C, 'CENTER')
    def wrap(inner):  # hide slot content on the always-on display
        return f'<Group name="c{i}" x="0" y="0" width="{sw}" height="{sh}">{HIDE}{inner}</Group>'
    for t in ('SHORT_TEXT', 'RANGED_VALUE'):
        x.append(f'<Complication type="{t}">{wrap(body)}</Complication>')
    x.append('<Complication type="SMALL_IMAGE">' + wrap(f'<PartImage x="{(sw - sh) // 2}" y="0" width="{sh}" height="{sh}">'
             '<Image resource="[COMPLICATION.SMALL_IMAGE]"/></PartImage>') + '</Complication>')
    x.append('</ComplicationSlot>')

# built-in readouts
bx, by, bw, bh = BATT_BOX
sx_, sy_, sw_, sh_ = STEPS_BOX
nx, ny, nw, nh = NOTIF_BOX
x.append('<Group name="builtins" x="0" y="0" width="450" height="450">' + HIDE)
x.append(text(bx, by, bw // 2 + 8, bh, '%d', ['[BATTERY_PERCENT]'], 'label_font', 22, TIME_C, 'END'))
x.append(f'<PartImage x="{bx + bw // 2 + 10}" y="{by + (bh - 18) // 2}" width="18" height="18" tintColor="{ACC_C}">'
         '<Image resource="icon_percent"/></PartImage>')
x.append(f'<PartImage x="{sx_}" y="{sy_ + (sh_ - 24) // 2}" width="24" height="24" tintColor="{ACC_C}">'
         '<Image resource="icon_steps"/></PartImage>')
x.append(text(sx_ + 30, sy_, sw_ - 30, sh_, '%d', ['[STEP_COUNT]'], 'label_font', 24, TIME_C, 'START'))
x.append(text(nx - 20, ny, nw // 2 + 14, nh, '%d', ['[UNREAD_NOTIFICATION_COUNT]'], 'label_font', 22, TIME_C, 'END'))
x.append(text(nx + nw // 2, ny, nw // 2 + 20, nh, 'new', [], 'label_font', 22, ACC_C, 'START'))
x.append('</Group>')

# info line
x.append('<Group name="info" x="0" y="0" width="450" height="450">' + HIDE + '<ListConfiguration id="infoLine">')
x.append('<ListOption id="0">' + text(80, 350, 290, 30, '%s  %d°', ['[WEATHER.CONDITION_NAME]', 'round([WEATHER.TEMPERATURE])'],
                                      'label_font', 23, TIME_C) + '</ListOption>')
x.append('<ListOption id="1">' + text(80, 350, 290, 30, '♥ %d bpm', ['round([HEART_RATE])'],
                                      'label_font', 23, TIME_C) + '</ListOption>')
x.append('<ListOption id="2"></ListOption>')
x.append('</ListConfiguration></Group>')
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


def background_clean():
    im = Image.new('RGBA', (P(450), P(450)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for yy in range(4, 450, 6):
        for xx in range(4, 450, 6):
            d.ellipse([P(xx) - 3, P(yy) - 3, P(xx) + 3, P(yy) + 3], fill=DOT)
    for a0, a1 in ((30, 150), (210, 330)):
        d.arc([P(225 - R_ARC) - P(3), P(225 - R_ARC) - P(3), P(225 + R_ARC) + P(3), P(225 + R_ARC) + P(3)],
              a0 - 90, a1 - 90, fill=TRACK, width=P(6))
        for k in range(13):
            ang = a0 + k * 10
            r2 = R_ARC + (17 if k % 3 == 0 else 12)
            d.line([polar(R_ARC + 5, ang), polar(r2, ang)], fill=TICK, width=P(2 if k % 3 else 3))
    fc = ImageFont.truetype(F_LAB, P(12))
    curved_text(im, 'BATTERY', R_ARC - 16, 90, fc, LABEL)
    curved_text(im, 'STEPS', R_ARC - 16, 270, fc, LABEL)
    f = ImageFont.truetype(F_LAB, P(12))
    for ang, s in ((212, '0'), (328, '★')):
        cx, cy = polar(R_ARC - 16, ang)
        tw = d.textlength(s, font=f)
        d.text((cx - tw / 2, cy - P(9)), s, font=f, fill=LABEL)
    # rules
    d.line([P(70), P(137), P(380), P(137)], fill=TRACK, width=P(2))
    d.ellipse([P(203), P(131), P(215), P(143)], fill=(255, 255, 255, 110))
    d.line([P(60), P(296), P(390), P(296)], fill=TRACK, width=P(2))
    d.line([P(80), P(344), P(370), P(344)], fill=TRACK, width=P(2))
    # seconds ruler ticks
    for k in range(13):
        xx = 292 + k * 104 / 12
        h = 12 if k % 3 == 0 else 7
        d.line([P(xx) + P(1), P(324) - P(h), P(xx) + P(1), P(324)], fill=TICK, width=P(2))
    d.line([P(292), P(324), P(398), P(324)], fill=TICK, width=P(2))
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
ICON_STEPS.resize((48, 48), Image.LANCZOS).save(os.path.join(RES, 'drawable/icon_steps.png'))
ICON_PCT.resize((48, 48), Image.LANCZOS).save(os.path.join(RES, 'drawable/icon_percent.png'))


def tint(img, col):
    c = Image.new('RGBA', img.size, col); c.putalpha(img.getchannel('A')); return c


bg = background_clean()
bg.save(os.path.join(RES, 'drawable/bg_sport.png'))


def preview(tc='#B5B8BA', ac='#3E4144', dial='#0E0F10'):
    im = Image.new('RGBA', bg.size, dial)
    im.alpha_composite(bg)
    d = ImageDraw.Draw(im)

    def t(box, s, font, size, col, align='center'):
        fnt = ImageFont.truetype(font, size)
        x0, y0, w, h = box
        l, tp, r, b = d.textbbox((0, 0), s, font=fnt)
        tw = r - l
        yy = y0 + (h - (b - tp)) / 2 - tp
        xx = {'center': x0 + (w - tw) / 2 - l, 'start': x0 - l, 'end': x0 + w - tw - l}[align]
        d.text((xx, yy), s, font=fnt, fill=col)

    def arc(a0, a1):
        big = im.resize((P(450), P(450)), Image.LANCZOS)
        bd = ImageDraw.Draw(big)
        bd.arc([P(225 - R_ARC) - P(3), P(225 - R_ARC) - P(3), P(225 + R_ARC) + P(3), P(225 + R_ARC) + P(3)],
               a0 - 90, a1 - 90, fill=ac, width=P(6))
        return big.resize((450, 450), Image.LANCZOS)

    im = arc(150 - 120 * 0.67, 150)
    im = arc(210, 210 + 120 * 0.62)
    d = ImageDraw.Draw(im)
    t((90, 78, 132, 56), 'SAT', F_THIN, 52, ac, 'end')
    t((230, 78, 130, 56), '05', F_TIME, 52, tc, 'start')
    d.rectangle([214, 135, 214 + int(150 * 0.32), 139], fill=ac)
    bx, by, bw, bh = BATT_BOX
    t((bx, by, bw // 2 + 8, bh), '67', F_LAB, 22, tc, 'end')
    im.alpha_composite(tint(ICON_PCT, ac).resize((18, 18), Image.LANCZOS), (bx + bw // 2 + 10, by + (bh - 18) // 2)); d = ImageDraw.Draw(im)
    t((44, 144, 112, 28), '☀ 15:53', F_LAB, 22, tc, 'start')
    t((158, 145, 150, 26), 'NEW YORK', F_LAB, 20, ac)
    t((310, 144, 96, 28), '02:56', F_LAB, 22, tc, 'start')
    lay = Image.new('RGBA', im.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
    fnt = ImageFont.truetype(F_SEG, 110); l, tp, r, b = d.textbbox((0, 0), '88:88', font=fnt)
    gx, gy = 40 + (370 - (r - l)) / 2 - l, 182 + (106 - (b - tp)) / 2 - tp
    ld.text((gx, gy), '88:88', font=fnt, fill=tc + '24'); im.alpha_composite(lay); d = ImageDraw.Draw(im)
    d.text((gx, gy), '07:56', font=fnt, fill=tc)
    t((296, 326, 34, 22), 'AM', F_LAB, 17, ac, 'start')
    d.rectangle([292 + int(42 * 104 / 59), 306, 294 + int(42 * 104 / 59), 324], fill=tc)
    t((292, 326, 108, 22), '42', F_LAB, 18, tc)
    sx, sy, sw, sh = STEPS_BOX
    im.alpha_composite(tint(ICON_STEPS, ac).resize((24, 24), Image.LANCZOS), (sx, sy + (sh - 24) // 2)); d = ImageDraw.Draw(im)
    t((sx + 30, sy, sw - 30, sh), '6214', F_LAB, 24, tc, 'start')
    sx, sy, sw, sh = SLOTS[1][:4]
    d.rounded_rectangle([sx + 2, sy + (sh - 20) // 2, sx + 20, sy + (sh + 16) // 2], radius=4, outline=ac, width=2)
    t((sx + 30, sy, sw - 30, sh), '09:30', F_LAB, 24, tc, 'start')
    t((80, 350, 290, 30), 'Cloudy  9°', F_LAB, 23, tc)
    nx, ny, nw, nh = NOTIF_BOX
    t((nx - 20, ny, nw // 2 + 14, nh), '2', F_LAB, 22, tc, 'end')
    t((nx + nw // 2, ny, nw // 2 + 20, nh), 'new', F_LAB, 22, ac, 'start')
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
COLS = 3
sheet = Image.new('RGBA', (COLS * 470 + 20, ((len(THEMES) + COLS - 1) // COLS) * 520 + 20), (32, 32, 32, 255))
sd = ImageDraw.Draw(sheet)
for i, (tid, lab, *_r) in enumerate(THEMES):
    ox, oy = 20 + (i % COLS) * 470, 20 + (i // COLS) * 520
    sheet.alpha_composite(preview(*th(i)), (ox, oy))
    tw = sd.textlength(lab, font=fl)
    sd.text((ox + 225 - tw / 2, oy + 465), lab, font=fl, fill='#EEEEEE')
sheet.save(os.path.join(ROOT, 'docs/colour_options_preview.png'))
print('ok')
