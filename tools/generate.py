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
    ('neon', 'Neon LCD', 'E9FFE0', '4DFF74', '090B09'),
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

DOT, RULE = (255, 255, 255, 22), (255, 255, 255, 46)

# geometry (450 x 450)
TIME_BOX = (8, 171, 434, 140)      # main time, biggest that fits between the two rules
TIME_SIZE = 138
RULE_TOP, RULE_BOT = 171, 298
BATT_BOX = (159, 34, 132, 30)      # top centre: number right-aligned to the middle, % just after
STEPS_BOX = (34, 304, 130, 38)
NOTIF_BOX = (150, 380, 150, 32)
INFO_BOX = (55, 345, 340, 34)
# Tap-to-choose complication slots (assign on the watch: Customise > Complications)
SLOTS = [  # x, y, w, h, default provider, type
    (24, 131, 132, 36, 'SUNRISE_SUNSET', 'SHORT_TEXT'),
    (166, 304, 124, 38, 'NEXT_EVENT', 'SHORT_TEXT'),
    (294, 304, 128, 38, 'HEART_RATE', 'SHORT_TEXT'),
]

strings = {'app_name': 'Field Sport', 'cfg_theme': 'Theme', 'cfg_aod': 'Always-on colour',
           'aod_grey': 'Deep grey', 'aod_darker': 'Darker grey', 'aod_red': 'Deep red',
           'cfg_zone': 'Second time zone', 'cfg_seconds': 'Seconds dot', 'cfg_top': 'Date style',
           'cfg_bottom': 'Info line', 'top_split': 'SAT 05', 'top_full': 'SAT 05 DEC', 'top_month': '05 DEC',
           'bottom_weather': 'Weather', 'bottom_vitals': 'Heart rate', 'bottom_none': 'Hidden',
           'slot_1': 'Left of city (e.g. sunset)', 'slot_2': 'Under time, middle (e.g. alarm)',
           'slot_3': 'Under time, right'}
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
         f'<Fill color="{DIAL_C}"/></Rectangle>{HIDE}</PartDraw>')
x.append(f'<PartImage x="0" y="0" width="450" height="450"><Image resource="bg_sport"/>{HIDE}</PartImage>')

# battery (top right)
bx, by, bw, bh = BATT_BOX
x.append('<Group name="battery" x="0" y="0" width="450" height="450">' + HIDE
         + text(bx, by, bw // 2 + 2, bh, '%d', ['[BATTERY_PERCENT]'], 'label_font', 26, TIME_C, 'END')
         + f'<PartImage x="{bx + bw // 2 + 5}" y="{by + (bh - 20) // 2}" width="20" height="20" tintColor="{ACC_C}"><Image resource="icon_percent"/></PartImage>'
         + '</Group>')

# date
x.append('<Group name="date" x="0" y="0" width="450" height="450">' + HIDE + '<ListConfiguration id="dateStyle">')
x.append('<ListOption id="0">'
         + text(30, 66, 190, 64, '%s', ['[DAY_OF_WEEK_S]'], 'thin_font', 60, ACC_C, 'END')
         + text(230, 66, 190, 64, '%s', ['[DAY_Z]'], 'time_font', 60, TIME_C, 'START') + '</ListOption>')
x.append('<ListOption id="1">'
         + text(14, 72, 206, 56, '%s', ['[DAY_OF_WEEK_S]'], 'thin_font', 50, ACC_C, 'END')
         + text(230, 72, 206, 56, '%s %s', ['[DAY_Z]', '[MONTH_S]'], 'time_font', 50, TIME_C, 'START') + '</ListOption>')
x.append('<ListOption id="2">'
         + text(30, 66, 190, 64, '%s', ['[DAY_Z]'], 'time_font', 60, TIME_C, 'END')
         + text(230, 66, 190, 64, '%s', ['[MONTH_S]'], 'thin_font', 60, ACC_C, 'START') + '</ListOption>')
x.append('</ListConfiguration></Group>')

# second zone: city name + time
x.append('<Group name="zone" x="0" y="0" width="450" height="450">' + HIDE + '<ListConfiguration id="zone">')
for i, (code, city, tz) in enumerate(ZONES):
    x.append(f'<ListOption id="{i}">'
             + text(152, 133, 148, 32, city, [], 'label_font', 22, ACC_C, 'CENTER')
             + clock(304, 131, 124, 36, 'hh:mm', 'label_font', 29, TIME_C, 'START', tz) + '</ListOption>')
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

# seconds: small red dot on a real second hand, so it ticks every second
x.append('<BooleanConfiguration id="showSeconds"><BooleanOption id="TRUE">'
         '<Group name="secDot" x="0" y="0" width="450" height="450">' + HIDE
         + '<AnalogClock x="0" y="0" width="450" height="450">'
         '<SecondHand resource="sec_dot" x="217" y="0" width="16" height="225" pivotX="0.5" pivotY="1.0"/>'
         '</AnalogClock></Group></BooleanOption><BooleanOption id="FALSE"></BooleanOption></BooleanConfiguration>')

# complication slots
for i, (sx, sy, sw, sh, prov, ptype) in enumerate(SLOTS):
    x.append(f'<ComplicationSlot x="{sx}" y="{sy}" width="{sw}" height="{sh}" slotId="{i}" displayName="slot_{i + 1}" '
             'supportedTypes="SHORT_TEXT RANGED_VALUE SMALL_IMAGE EMPTY" isCustomizable="TRUE">')
    x.append(f'<DefaultProviderPolicy defaultSystemProvider="{prov}" defaultSystemProviderType="{ptype}"/>')
    x.append(f'<BoundingBox x="0" y="0" width="{sw}" height="{sh}"/>')
    body = (f'<PartImage x="0" y="{(sh - 26) // 2}" width="26" height="26" tintColor="{ACC_C}">'
            '<Image resource="[COMPLICATION.MONOCHROMATIC_IMAGE]"/></PartImage>'
            + text(32, 0, sw - 32, sh, '%s', ['[COMPLICATION.TEXT]'], 'label_font', 28, TIME_C, 'START'))

    def wrap(inner):  # hide slot content on the always-on display
        return f'<Group name="c{i}" x="0" y="0" width="{sw}" height="{sh}">{HIDE}{inner}</Group>'
    for t in ('SHORT_TEXT', 'RANGED_VALUE'):
        x.append(f'<Complication type="{t}">{wrap(body)}</Complication>')
    x.append('<Complication type="SMALL_IMAGE">' + wrap(f'<PartImage x="{(sw - sh) // 2}" y="0" width="{sh}" height="{sh}">'
             '<Image resource="[COMPLICATION.SMALL_IMAGE]"/></PartImage>') + '</Complication>')
    x.append('</ComplicationSlot>')

# steps + notifications (built in, no setup needed)
sx_, sy_, sw_, sh_ = STEPS_BOX
nx, ny, nw, nh = NOTIF_BOX
x.append('<Group name="builtins" x="0" y="0" width="450" height="450">' + HIDE)
x.append(f'<PartImage x="{sx_}" y="{sy_ + (sh_ - 26) // 2}" width="26" height="26" tintColor="{ACC_C}">'
         '<Image resource="icon_steps"/></PartImage>')
x.append(text(sx_ + 32, sy_, sw_ - 32, sh_, '%d', ['[STEP_COUNT]'], 'label_font', 28, TIME_C, 'START'))
x.append(text(nx, ny, nw // 2 - 4, nh, '%d', ['[UNREAD_NOTIFICATION_COUNT]'], 'label_font', 26, TIME_C, 'END'))
x.append(text(nx + nw // 2 + 4, ny, nw // 2, nh, 'new', [], 'label_font', 26, ACC_C, 'START'))
x.append('</Group>')

# info line
ix, iy, iw, ih = INFO_BOX
x.append('<Group name="info" x="0" y="0" width="450" height="450">' + HIDE + '<ListConfiguration id="infoLine">')
x.append('<ListOption id="0">' + text(ix, iy, iw, ih, '%s  %d°', ['[WEATHER.CONDITION_NAME]', 'round([WEATHER.TEMPERATURE])'],
                                      'label_font', 27, TIME_C) + '</ListOption>')
x.append('<ListOption id="1">' + text(ix, iy, iw, ih, '♥ %d bpm', ['round([HEART_RATE])'], 'label_font', 27, TIME_C) + '</ListOption>')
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
        if RULE_TOP + 1 < yy < RULE_BOT - 1:  # keep the main-time band clean
            continue
        for xx in range(4, 450, 6):
            d.ellipse([P(xx) - 3, P(yy) - 3, P(xx) + 3, P(yy) + 3], fill=DOT)
    for yy in (RULE_TOP, RULE_BOT):
        half = math.sqrt(225 ** 2 - (yy - 225) ** 2) - 14
        d.line([P(225 - half), P(yy), P(225 + half), P(yy)], fill=RULE, width=P(2))
    d.line([P(70), P(343), P(380), P(343)], fill=(255, 255, 255, 26), width=P(2))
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
_sd = Image.new('RGBA', (16 * 4, 225 * 4), (0, 0, 0, 0))
ImageDraw.Draw(_sd).ellipse([4, 12, 60, 68], fill='#E3262C')  # dot centred 10px below the top edge
_sd.resize((16, 225), Image.LANCZOS).save(os.path.join(RES, 'drawable/sec_dot.png'))
ICON_STEPS.resize((48, 48), Image.LANCZOS).save(os.path.join(RES, 'drawable/icon_steps.png'))
ICON_PCT.resize((48, 48), Image.LANCZOS).save(os.path.join(RES, 'drawable/icon_percent.png'))


def tint(img, col):
    c = Image.new('RGBA', img.size, col); c.putalpha(img.getchannel('A')); return c


bg = background_clean()
bg.save(os.path.join(RES, 'drawable/bg_sport.png'))


def preview(tc='#B5B8BA', ac='#3E4144', dial='#0E0F10', sec=42):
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

    def icon(img, size, pos):
        nonlocal d
        im.alpha_composite(tint(img, ac).resize((size, size), Image.LANCZOS), pos)
        d = ImageDraw.Draw(im)

    bx, by, bw, bh = BATT_BOX
    t((bx, by, bw // 2 + 2, bh), '67', F_LAB, 26, tc, 'end'); icon(ICON_PCT, 20, (bx + bw // 2 + 5, by + (bh - 20) // 2))
    t((30, 66, 190, 64), 'SAT', F_THIN, 60, ac, 'end')
    t((230, 66, 190, 64), '05', F_TIME, 60, tc, 'start')
    sx, sy, sw, sh = SLOTS[0][:4]
    t((sx, sy, sw, sh), '☀ 15:53', F_LAB, 28, tc, 'start')
    t((152, 133, 148, 32), 'NEW YORK', F_LAB, 22, ac)
    t((304, 131, 124, 36), '02:56', F_LAB, 29, tc, 'start')
    # main time: emulate line-box centring (ascent .86, descent .14 of size)
    tx, ty, tw_, th_ = TIME_BOX
    fnt = ImageFont.truetype(F_SEG, TIME_SIZE)
    adv = d.textlength('88:88', font=fnt)
    gx = tx + (tw_ - adv) / 2
    gy = ty + (th_ - TIME_SIZE) / 2 + 0.86 * TIME_SIZE - fnt.getmetrics()[0]
    lay = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(lay).text((gx, gy), '88:88', font=fnt, fill=tc + '26')
    im.alpha_composite(lay); d = ImageDraw.Draw(im)
    d.text((gx, gy), '07:56', font=fnt, fill=tc)
    sx, sy, sw, sh = STEPS_BOX
    icon(ICON_STEPS, 26, (sx, sy + (sh - 26) // 2)); t((sx + 32, sy, sw - 32, sh), '6214', F_LAB, 28, tc, 'start')
    sx, sy, sw, sh = SLOTS[1][:4]
    d.rounded_rectangle([sx + 3, sy + 9, sx + 23, sy + 29], radius=4, outline=ac, width=2)
    t((sx + 32, sy, sw - 32, sh), '09:30', F_LAB, 28, tc, 'start')
    sx, sy, sw, sh = SLOTS[2][:4]
    t((sx, sy, 28, sh), '♥', F_LAB, 24, ac, 'start'); t((sx + 32, sy, sw - 32, sh), '72', F_LAB, 28, tc, 'start')
    t(INFO_BOX, 'Cloudy  9°', F_LAB, 27, tc)
    nx, ny, nw, nh = NOTIF_BOX
    t((nx, ny, nw // 2 - 4, nh), '2', F_LAB, 26, tc, 'end')
    t((nx + nw // 2 + 4, ny, nw // 2, nh), 'new', F_LAB, 26, ac, 'start')
    # red seconds dot
    a = math.radians(sec * 6); cx, cy = 225 + 215 * math.sin(a), 225 - 215 * math.cos(a)
    d.ellipse([cx - 7, cy - 7, cx + 7, cy + 7], fill='#E3262C')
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
