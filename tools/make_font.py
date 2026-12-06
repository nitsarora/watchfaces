"""Build an original bold 7-segment font with mitred (sharp, diagonal-cut) corners."""
import sys
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen

out = sys.argv[1]
UPM = 1000
ADV = 660
X0, X1, Y0, Y1 = 50, 610, 0, 800
T = 150   # segment thickness
G = 11    # gap between segments
YM = (Y0 + Y1) / 2
H = T / 2

# top segment: trapezoid with 45-degree mitred ends
A = [(X0 + G, Y1), (X1 - G, Y1), (X1 - T - G, Y1 - T), (X0 + T + G, Y1 - T)]
# upper-right segment: mitred top, angled bottom that nests against the middle segment's point
B = [(X1, Y1 - G), (X1, YM + G), (X1 - H, YM + H + G), (X1 - T, YM + H + G), (X1 - T, Y1 - T - G)]
# middle segment: pointed ends
MID = [(X0 + G, YM), (X0 + H + G, YM + H), (X1 - H - G, YM + H), (X1 - G, YM), (X1 - H - G, YM - H), (X0 + H + G, YM - H)]


def mx(pts):
    return [(X0 + X1 - x, y) for x, y in pts]


def my(pts):
    return [(x, Y0 + Y1 - y) for x, y in pts]


SEG = {'a': A, 'b': B, 'c': my(B), 'd': my(A), 'e': mx(my(B)), 'f': mx(B), 'g': MID}
DIG = {'0': 'abcdef', '2': 'abged', '3': 'abgcd', '4': 'fgbc', '5': 'afgcd',
       '6': 'afgedc', '7': 'abc', '8': 'abcdefg', '9': 'abcdfg'}


def area(pts):
    return sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1]
               for i in range(len(pts))) / 2


def draw(contours):
    pen = TTGlyphPen(None)
    for pts in contours:
        pts = [(round(x), round(y)) for x, y in pts]
        if area(pts) > 0:
            pts = pts[::-1]
        pen.moveTo(pts[0])
        for p in pts[1:]:
            pen.lineTo(p)
        pen.closePath()
    return pen.glyph()


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x0, y1), (x1, y1), (x1, y0)]


glyphs, adv, cmap = {}, {}, {}


def add(name, contours, width, ch=None):
    glyphs[name] = draw(contours)
    adv[name] = width
    if ch is not None:
        cmap[ord(ch)] = name


add('.notdef', [rect(100, 0, 560, 800)], ADV)
add('space', [], ADV, ' ')
for d, segs in DIG.items():
    add('d' + d, [SEG[s] for s in segs], ADV, d)
# "1": two straight, square-ended bars on the right (no cut corners)
add('d1', [rect(X1 - T, YM + G / 2, X1, Y1), rect(X1 - T, Y0, X1, YM - G / 2)], ADV, '1')
add('colon', [rect(90, 170, 230, 310), rect(90, 490, 230, 630)], 320, ':')
add('minus', [MID], ADV, '-')
add('period', [rect(60, 0, 200, 140)], 260, '.')

order = ['.notdef', 'space'] + ['d' + d for d in '0123456789'] + ['colon', 'minus', 'period']
fb = FontBuilder(UPM, isTTF=True)
fb.setupGlyphOrder(order)
fb.setupCharacterMap(cmap)
fb.setupGlyf(glyphs)
fb.setupHorizontalMetrics({n: (adv[n], getattr(glyphs[n], 'xMin', 0) if glyphs[n].numberOfContours else 0) for n in order})
fb.setupHorizontalHeader(ascent=860, descent=-140)
fb.setupNameTable({'familyName': 'Field Segment', 'styleName': 'Bold'})
fb.setupOS2(sTypoAscender=860, sTypoDescender=-140, usWinAscent=860, usWinDescent=140)
fb.setupPost()
fb.save(out)
print('saved', out)
