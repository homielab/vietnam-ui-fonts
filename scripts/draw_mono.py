"""Draw Vietnam UI Mono from Vietnam UI Sans into sources/VietnamUIMono*.glyphs.

uv run scripts/draw_mono.py

The .glyphs files are the output: change the drawing here, not there. Letters come from the
outlines of the Sans, whose three masters match point by point. Horizontal and vertical positions
are read at two different weights, so a letter can be squeezed into the cell and still have the
stems and the bars asked for here. What a cell needs differently (i, j, l, 1, punctuation, box
drawing) is drawn below.
"""

import copy
import itertools
import math
import unicodedata
from collections import Counter
from pathlib import Path

import glyphsLib
from glyphsLib.classes import (
    GSAnchor,
    GSComponent,
    GSFeature,
    GSFeaturePrefix,
    GSGlyph,
    GSLayer,
    GSNode,
    GSPath,
    Point,
)

SOURCES = TARGET = Path(__file__).resolve().parent.parent / "sources"
WEIGHTS = [100, 400, 800]
CELL = 600
MIDDLE = CELL / 2
UP, DOWN = 1020, -300  # the line
CAP, XH, ASC = 730, 550, 750
AXIS = 330  # the height operators, dashes, arrows and shapes are centred on
SLANT = math.tan(math.radians(12))
ROUND = 0.5523

# Stems (vertical) and bars (horizontal) of each master.
STEM, BAR = [34, 90, 157], [31, 80, 122]
CAP_STEM, CAP_BAR = [36, 94, 162], [33, 83, 125]
SIGN = [34, 82, 144]  # operators, arrows, brackets
DENSE = [33, 73, 114]  # letters with three stems
# The same measures in the masters of the Sans.
LOWER = ([34, 95, 190], [34, 83, 152])
UPPER = ([35, 98, 192], [34, 86, 160])
SYMBOL = ([34, 80, 147], [34, 80, 147])

sans = glyphsLib.GSFont(str(SOURCES / "VietnamUISans.glyphs"))
NAME = {chr(int(code, 16)): glyph.name for glyph in sans.glyphs for code in glyph.unicodes or []}


# --- Outlines: a contour is a list of (x, y, type, smooth), the start point last. ---


def poly(*points):
    return [(x, y, "line", False) for x, y in points]


def rect(x0, y0, x1, y1):
    return poly((x1, y0), (x1, y1), (x0, y1), (x0, y0))


def ellipse(cx, cy, rx, ry):
    a, b = rx * ROUND, ry * ROUND
    off, on = "offcurve", "curve"
    return [
        (cx + a, cy - ry, off, False), (cx + rx, cy - b, off, False), (cx + rx, cy, on, True),
        (cx + rx, cy + b, off, False), (cx + a, cy + ry, off, False), (cx, cy + ry, on, True),
        (cx - a, cy + ry, off, False), (cx - rx, cy + b, off, False), (cx - rx, cy, on, True),
        (cx - rx, cy - b, off, False), (cx - a, cy - ry, off, False), (cx, cy - ry, on, True),
    ]  # fmt: skip


def reverse(contour):
    turned = []
    backwards = contour[::-1]
    for i in range(1, len(contour) + 1):
        x, y, kind, smooth = backwards[i % len(contour)]
        if kind != "offcurve":
            kind = "curve" if turned and turned[-1][2] == "offcurve" else "line"
        turned.append((x, y, kind, smooth))
    return turned


def stroke(points, width):
    """A line of even width with mitred corners and flat ends."""
    half = width / 2
    ways = []
    for (x0, y0), (x1, y1) in itertools.pairwise(points):
        length = math.hypot(x1 - x0, y1 - y0)
        ways.append(((x1 - x0) / length, (y1 - y0) / length))
    left, right = [], []
    for i, (x, y) in enumerate(points):
        a, b = ways[max(i - 1, 0)], ways[min(i, len(ways) - 1)]
        nx, ny = -a[1] - b[1], a[0] + b[0]
        k = half / (nx * -a[1] + ny * a[0])
        left.append((x + nx * k, y + ny * k))
        right.append((x - nx * k, y - ny * k))
    return poly(*right, *left[::-1])


def ribbon(path, stem, bar):
    """A stroke along lines and curves. `path` is [(x, y), (x, y) or (x1, y1, x2, y2, x, y), ...].

    It is `stem` wide where it runs up and `bar` where it runs across, like the letters.
    """

    def side(point, way, sign):
        length = math.hypot(*way) or 1
        nx, ny = -way[1] / length, way[0] / length
        half = math.hypot(nx * stem, ny * bar) / 2 * sign
        return point[0] + nx * half, point[1] + ny * half

    steps, start = [], path[0]
    for step in path[1:]:
        steps.append((start, *zip(step[::2], step[1::2])))
        start = step[-2:]
    sides = []
    for sign in (-1, 1):
        points = []
        for step in steps:
            first = (step[1][0] - step[0][0], step[1][1] - step[0][1])
            last = (step[-1][0] - step[-2][0], step[-1][1] - step[-2][1])
            a, b = side(step[0], first, sign), side(step[-1], last, sign)
            if len(step) == 2:
                points.append((a, None, None, b))
                continue
            k = math.dist(a, b) / (math.dist(step[0], step[-1]) or 1)
            one = (a[0] + first[0] * k, a[1] + first[1] * k)
            two = (b[0] - last[0] * k, b[1] - last[1] * k)
            points.append((a, one, two, b))
        sides.append(points)
    right, left = sides
    contour = [(*right[0][0], "line", False)]
    for a, one, two, b in right:
        contour.append((*a, "line", False))
        if one:
            contour += [(*one, "offcurve", False), (*two, "offcurve", False)]
        contour.append((*b, "curve" if one else "line", False))
    contour.append((*left[-1][3], "line", False))
    for a, one, two, b in reversed(left):
        contour.append((*b, "line", False))
        if one:
            contour += [(*two, "offcurve", False), (*one, "offcurve", False)]
        contour.append((*a, "curve" if one else "line", False))
    return contour[1:] + contour[:1]


class Outline(list):
    """Contour under construction, for shapes with quarter-round corners."""

    def to(self, x, y):
        self.append((x, y, "line", False))
        return self

    def turn(self, x, y, first):
        """Quarter of an ellipse to x, y, leaving along the axis `first`."""
        x0, y0 = self[-1][:2]
        if first == "x":
            one = (x0 + (x - x0) * ROUND, y0)
            two = (x, y - (y - y0) * ROUND)
        else:
            one = (x0, y0 + (y - y0) * ROUND)
            two = (x - (x - x0) * ROUND, y)
        self += [(*one, "offcurve", False), (*two, "offcurve", False), (x, y, "curve", False)]
        return self

    def close(self):
        """The last point is the first one again."""
        first = self.pop(0)
        if self[-1][:2] != first[:2]:
            self.append(first)
        return list(self)


def move(contours, dx=0.0, dy=0.0):
    return [[(x + dx, y + dy, kind, s) for x, y, kind, s in c] for c in contours]


def scale(contours, kx, ky, cx=MIDDLE, cy=AXIS):
    return [
        [(cx + (x - cx) * kx, cy + (y - cy) * ky, kind, s) for x, y, kind, s in c] for c in contours
    ]


def heights(contours, change):
    return [[(x, change(y), kind, s) for x, y, kind, s in c] for c in contours]


def area(contour):
    """Positive for a contour that adds ink, negative for a counter."""
    points = [p[:2] for p in contour]
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(points, points[1:] + points[:1])) / 2


def box(contours):
    points = [p for c in contours for p in c if p[2] != "offcurve"]
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    return min(xs), min(ys), max(xs), max(ys)


# --- Reading the Sans ---

_masters = {}


def masters(name):
    if name not in _masters:
        glyph = sans.glyphs[name]
        _masters[name] = [
            [
                [(n.position.x, n.position.y, n.type, bool(n.smooth)) for n in p.nodes]
                for p in glyph.layers[m.id].paths
            ]
            for m in sans.masters
        ]
    return _masters[name]


def between(values, t):
    a, b, u = (values[0], values[1], t) if t <= 1 else (values[1], values[2], t - 1)
    return a + (b - a) * u


def position(values, wanted):
    """Where on the scale thin 0, regular 1, black 2 `values` reach `wanted`."""
    low, middle, high = values
    if wanted <= middle:
        return (wanted - low) / (middle - low)
    return 1 + (wanted - middle) / (high - middle)


def sample(name, tx, ty):
    thin, regular, black = masters(name)
    return [
        [
            (
                between((p[0], q[0], r[0]), tx),
                between((p[1], q[1], r[1]), ty),
                p[2],
                p[3] and q[3] and r[3],
            )
            for p, q, r in zip(a, b, c)
        ]
        for a, b, c in zip(thin, regular, black)
    ]


def fit(name, ink, stem, bar, source=LOWER, center=MIDDLE, ky=1.0):
    """The glyph squeezed to `ink` units wide, with these stems and bars."""
    k = 1.0
    ty = position(source[1], bar / ky)
    for _ in range(12):
        contours = sample(name, min(position(source[0], stem / k), 2.5), ty)
        left, _, right, _ = box(contours)
        k = ink / (right - left)
    return scale(move(contours, center - (left + right) / 2), k, ky, center, 0)


def sign(name, ink, weight, middle=AXIS, source=SYMBOL):
    """A symbol scaled as a whole to `ink` units wide, with this line weight."""
    k = 1.0
    for _ in range(12):
        t = min(position(source[0], weight / k), 2.3)
        contours = sample(name, t, t)
        left, bottom, right, top = box(contours)
        k = ink / (right - left)
    if middle is None:
        middle = (bottom + top) / 2
    centered = move(contours, MIDDLE - (left + right) / 2, middle - (bottom + top) / 2)
    return scale(centered, k, k, MIDDLE, middle)


def natural(name, i, center=MIDDLE):
    """The glyph as it is in the Sans at the weight of master `i`, centred."""
    t = position(LOWER[0], STEM[i])
    contours = sample(name, t, t)
    left, _, right, _ = box(contours)
    return move(contours, center - (left + right) / 2)


# --- Letters: name -> function(master) -> contours ---

GLYPHS = {}  # name: (unicodes, [contours per master], slanted, {anchor: (x, y)})


def add(name, unicodes, draw, slanted=True, anchors=None, width=CELL):
    assert name not in GLYPHS, name
    codes = [unicodes] if isinstance(unicodes, str) else unicodes or []
    drawn = [draw(i) for i in range(3)]
    shapes = {tuple(tuple(p[2] for p in c) for c in contours) for contours in drawn}
    assert len(shapes) == 1, f"{name}: the masters do not match"
    if drawn[1] and area(max(drawn[1], key=lambda c: abs(area(c)))) < 0:
        drawn = [[reverse(c) for c in contours] for contours in drawn]
    GLYPHS[name] = (codes, drawn, slanted, anchors or {}, width)


SMALLER = XH / 530  # small letters are taller here than in the Sans


def small(name, ink, stem, bar, center=MIDDLE):
    return heights(fit(name, ink, stem, bar, LOWER, center, SMALLER), ascender)


def ascender(y):
    if y < 0:  # shorter tails, so g p q y are not darker than the rest
        return y * 0.84
    return y if y <= XH else XH + (y - XH) * (ASC - XH) / (760 * SMALLER - XH)


def lower(name, ink, center=MIDDLE, stems=STEM, bars=BAR, grow=(-12, 0, 14)):
    return lambda i: small(name, ink + grow[i], stems[i], bars[i], center)


def deep_y(i):
    """The tail of y goes further down than those of g and p: v and y differ by nothing else."""
    contours = fit("y", 490 + (-12, 0, 14)[i], STEM[i], BAR[i], LOWER, MIDDLE, SMALLER)
    return heights(contours, lambda y: y * 1.06 if y < 0 else y)


def upper(name, ink, center=MIDDLE, stems=CAP_STEM, bars=CAP_BAR, grow=(-12, 0, 14)):
    return lambda i: fit(name, ink + grow[i], stems[i], bars[i], UPPER, center, CAP / 740)


DOT = [40, 67, 94]
POINT = [48, 82, 118]


def stem_i(i, x=326, top=XH):
    s, b = STEM[i] * 1.03, BAR[i] * 1.03
    return [
        rect(x - s / 2, 0, x + s / 2, top),
        rect(112, top - b, x, top),
        rect(88, 0, 532, b),
    ]


def dot(i, x=326, y=712):
    return [ellipse(x, y, DOT[i], DOT[i])]


def stem_l(i, top=ASC):
    """A bent foot: the letter that must not look like I or 1."""
    s, b, x = STEM[i] * 1.04, BAR[i] * 1.04, 250
    left, right, r = x - s / 2, x + s / 2, 178
    foot = Outline().to(right, top).to(left, top).to(left, r).turn(left + r, 0, "y")
    foot.to(552, 0).to(552, b).to(left + r, b).turn(right, r, "x")
    return [foot.close(), rect(44, top - b, x, top)]


def stem_j(i):
    s, b, x = STEM[i], BAR[i], 408
    left, right, r = x - s / 2, x + s / 2, 170
    low = -186
    hook = Outline().to(right, XH).to(left, XH).to(left, low + r)
    hook.turn(right - r, low + b, "y").to(100, low + b).to(100, low).to(right - r, low)
    hook.turn(right, low + r, "x")
    return [hook.close(), rect(112, XH - b, x, XH)]


def capital_i(i):
    s, b = CAP_STEM[i], CAP_BAR[i]
    return [
        rect(300 - s / 2, 0, 300 + s / 2, CAP),
        rect(118, CAP - b, 482, CAP),
        rect(118, 0, 482, b),
    ]


def figure_one(i):
    s, b, x = CAP_STEM[i], CAP_BAR[i], 306
    flag = [(x, CAP), (x - s / 2, CAP), (92, 598 - b * 0.35), (92, 598 - b * 1.6)]
    flag += [(x - s / 2, CAP - b * 1.35), (x, CAP - b * 1.35)]
    return [
        rect(x - s / 2, 0, x + s / 2, CAP),
        poly(*flag),
        rect(84, 0, 540, b),
    ]


def slash_in(contours, i, reach=0.42):
    """The stroke that tells zero from O, from side to side of its counter."""
    left, bottom, right, top = box(contours[1:2])
    w, h = right - left, top - bottom
    line = [
        (300 - w * reach, CAP / 2 - h * reach),
        (300 + w * reach, CAP / 2 + h * reach),
    ]
    return [*contours, stroke(line, [28, 48, 48][i])]


LOWERCASE = {
    "b": (446, 308), "c": (436, 304), "d": (446, 292), "e": (460, 300), "g": (438, 294),
    "h": (424, 300), "k": (456, 316), "n": (424, 300), "o": (468, 300), "p": (446, 308),
    "q": (446, 292), "s": (418, 300), "u": (424, 300), "v": (490, 300), "x": (490, 300),
    "y": (490, 300), "z": (420, 300), "f": (482, 322), "r": (416, 322), "t": (464, 300),
}  # fmt: skip
UPPERCASE = {
    "A": (530, 300), "B": (440, 312), "C": (460, 302), "D": (456, 306), "E": (412, 308),
    "F": (396, 318), "G": (462, 298), "H": (450, 300), "J": (456, 278), "K": (470, 318),
    "L": (396, 322), "N": (456, 300), "O": (472, 300), "P": (430, 316), "Q": (490, 306),
    "R": (454, 316), "S": (450, 300), "T": (488, 300), "U": (440, 300), "V": (526, 300),
    "X": (522, 300), "Y": (524, 300), "Z": (446, 300),
}  # fmt: skip
FIGURES = {
    "two": (442, 300), "four": (490, 296), "five": (426, 300),
    "eight": (444, 300),
}  # fmt: skip

# Letters with much ink get slightly thinner strokes and open ones slightly thicker, so a page of
# code has one shade of grey.
TINT = (
    dict.fromkeys("bdpqk", 0.96)
    | {"g": 0.915}
    | dict.fromkeys("ftcsz", 1.05)
    | {"r": 1.05}
    | dict.fromkeys("vx", 1.03)
)
TINT |= dict.fromkeys("BQRN", 0.955) | dict.fromkeys("FLTY", 1.045) | {"J": 1.055}


def tinted(values, char):
    # More in the light weights, where a stroke counts for more of the letter.
    shade = TINT.get(char, 1) - 1
    return [round(v * (1 + shade * k), 1) for v, k in zip(values, (1.35, 1.0, 0.75))]


LETTERS = {}  # character: (draw, centre of its accents)
for char, (ink, center) in LOWERCASE.items():
    stems, bars = tinted(STEM, char), tinted(BAR, char)
    LETTERS[char] = (lower(NAME[char], ink, center, stems, bars), center)
for char, (ink, center) in UPPERCASE.items():
    stems, bars = tinted(CAP_STEM, char), tinted(CAP_BAR, char)
    LETTERS[char] = (upper(NAME[char], ink, center, stems, bars), center)
# Their crossing strokes look darker than a stem of the same width.
LETTERS["X"] = (upper("X", 522, 300, [34, 80, 146]), 300)


def capital_q(i):
    """The tail leaves the line of letters, which O never does."""
    ring_of = upper("O", 472)(i)
    s = CAP_STEM[i]
    tail_of = stroke([(300, 190), (520, -164)], s)
    return [*ring_of, tail_of]


LETTERS["Q"] = (capital_q, 300)
LETTERS["y"] = (deep_y, 300)
LETTERS |= {
    "a": (lower("a.ss01", 424, 296), 296),
    "m": (lower("m", 510, 300, DENSE, BAR, (0, 0, 14)), 300),
    "w": (lower("w", 572, 300, [32, 72, 110], BAR, (-10, 0, 12)), 300),
    "M": (upper("M", 464, 300, [34, 79, 118], CAP_BAR, (-10, 0, 24)), 300),
    "W": (upper("W", 580, 300, [32, 70, 104], CAP_BAR, (-10, 0, 8)), 300),
    "I": (capital_i, 300),
    "i": (lambda i: stem_i(i) + dot(i), 326),
    "ı": (stem_i, 326),
    "j": (lambda i: stem_j(i) + dot(i, 408), 408),
    "ȷ": (stem_j, 408),
    "l": (stem_l, 250),
    "đ": (lower("dcroat", 484, 312), 292),
    "Đ": (upper("Dcroat", 508, 282), 300),
    "Ð": (upper("Eth", 508, 282), 300),
    "ð": (lambda i: fit("eth", 456 + (-12, 0, 14)[i], STEM[i], BAR[i], LOWER, 300, 0.9), 300),
    "ħ": (lower("hbar", 474, 276), 300),
    "Ħ": (upper("Hbar", 540, 300), 300),
    "ł": (lambda i: stem_l(i) + slash_through(262, 400, 150, i), 262),
    "Ł": (upper("Lslash", 456, 300), 300),
    "ø": (lower("oslash", 474), 300),
    "Ø": (upper("Oslash", 478), 300),
    "þ": (lower("thorn", 446, 308), 300),
    "Þ": (upper("Thorn", 430, 316), 300),
    "ß": (lower("germandbls", 446, 308), 300),
    "ẞ": (upper("Germandbls", 446, 308), 300),
    "ŧ": (lower("tbar", 404, 296), 296),
    "Ŧ": (upper("Tbar", 488), 300),
    "æ": (lower("ae", 552, 300, [32, 60, 86], [31, 66, 88], (0, 0, 12)), 300),
    "œ": (lower("oe", 556, 300, [32, 58, 82], [31, 66, 88], (0, 0, 12)), 300),
    "Æ": (upper("AE", 556, 296, [32, 66, 98], [32, 70, 100], (0, 0, 12)), 330),
    "Œ": (upper("OE", 546, 300, [32, 66, 98], [32, 70, 100], (0, 0, 12)), 330),
    "ơ": (lower("ohorn", 516, 318), 280),
    "ư": (lower("uhorn", 516, 326), 290),
    "Ơ": (upper("Ohorn", 530, 312), 278),
    "Ư": (upper("Uhorn", 534, 326), 288),
}


def slash_through(x, y, reach, i):
    return [stroke([(x - reach, y - reach * 0.55), (x + reach, y + reach * 0.55)], BAR[i])]


# --- Accents ---

ABOVE = {
    "\u0300": "gravecomb", "\u0301": "acutecomb", "\u0302": "circumflexcomb",
    "\u0303": "tildecomb", "\u0304": "macroncomb", "\u0306": "brevecomb",
    "\u0307": "dotaccentcomb", "\u0308": "dieresiscomb", "\u0309": "hookabovecomb",
    "\u030a": "ringcomb", "\u030b": "hungarumlautcomb", "\u030c": "caroncomb",
    "\u0312": "commaturnedabovecomb",
}  # fmt: skip
BELOW = {
    "\u0323": "dotbelowcomb", "\u0326": "commaaccentcomb", "\u0327": "cedillacomb",
    "\u0328": "ogonekcomb",
}  # fmt: skip
HORN = "\u031b"


def anchor_x(name, i):
    """The Sans hangs acute and grave off their foot; half of that keeps them over the letter."""
    t = position(LOWER[0], STEM[i])
    glyph = sans.glyphs[name]
    xs = [
        next(a.position.x for a in glyph.layers[m.id].anchors if a.name == "_top")
        for m in sans.masters
    ]
    return between(xs, t)


# Tones are what Vietnamese readers tell words apart by, so they are larger than in the Sans.
TONES = {
    "\u0300": (1.16, 1.14),
    "\u0301": (1.16, 1.14),
    "\u0303": (1.12, 1.18),
    "\u0309": (1.24, 1.14),
}
TOP_OF_SMALL = 1006
# A tone beside the circumflex, or in the bowl of the breve: how far the tone moves aside, how far
# the lower accent gives way, and how much of the height of that accent the two share. The
# circumflex stays over the letter: readers see one that moves more than about 20 as misplaced.
NESTED = {
    ("\u0302", "\u0300"): (-160, 12, 0.22),
    ("\u0302", "\u0301"): (160, -12, 0.22),
    ("\u0302", "\u0309"): (145, -12, 0.12),
    ("\u0302", "\u0303"): (0, 0, None),
    ("\u0306", "\u0300"): (-10, 0, -0.2),
    ("\u0306", "\u0301"): (10, 0, -0.2),
    ("\u0306", "\u0309"): (4, 0, 0.0),
    ("\u0306", "\u0303"): (0, 0, None),
}


def accent(mark, i, center, wide=1.0):
    """One mark at the height it has over a small letter."""
    t = position(LOWER[0], STEM[i])
    contours = move(sample(ABOVE[mark], t, t), 0, XH - 530)
    left, bottom, right, _ = box(contours)
    middle = (left + right) / 2
    x = middle if wide != 1.0 else (anchor_x(ABOVE[mark], i) + middle) / 2
    kx, ky = TONES.get(mark, (1, 1))
    k = min(kx * wide, 440 / (right - left))
    return scale(move(contours, center - x), k, ky, center, bottom)


def stacked(first, tone, i, center, base):
    """A tone with a circumflex or a breve, sharing the room up to the top of the line."""
    small = base <= XH
    floor = base + ([64, 58, 50][i] if small else [32, 31, 31][i])
    ceiling = TOP_OF_SMALL if small else UP - 8
    aside, give, shared = NESTED[first, tone]
    if give:  # heavy strokes need more room between them
        aside += math.copysign([0, 4, 22][i], aside)
    lower = accent(first, i, center + give, [0.86, 0.85, 0.78][i] if give else 0.96)
    _, bottom, _, top = box(lower)
    height = ([104, 118, 136] if small else [80, 92, 108])[i]
    if shared is None:  # below a tilde, only the shape tells ẫ from ẵ
        height *= 1.24
    lower = heights(lower, lambda y: floor + (y - bottom) * height / (top - bottom))
    upper = accent(tone, i, center + aside, [0.9, 0.88, 0.76][i] if give else 0.96)
    _, bottom, _, top = box(upper)
    # Side by side they share some height; one above the other they keep a gap.
    foot = floor + height * (1 - shared) if shared is not None else floor + height + [24, 26, 24][i]
    k = min(1, (ceiling - foot) / (top - bottom))
    return lower + heights(upper, lambda y: foot + (y - bottom) * k)


def above(marks, i, center, base, widest=440):
    """Marks above a letter whose top is at `base`, kept inside the line."""
    if tuple(marks) in NESTED:
        return stacked(*marks, i, center, base)
    if len(marks) > 1:  # ǖ ǘ: a mark over a dieresis
        first, second = (above([m], i, center, XH) for m in marks)
        lift = box(first)[3] + [22, 24, 26][i] - box(second)[1]
        contours = first + move(second, 0, lift)
    else:
        contours = accent(marks[0], i, center)
        left, _, right, _ = box(contours)
        contours = scale(contours, min(1, widest / (right - left)), 1, center)
    _, bottom, _, top = box(contours)
    if base > XH:
        gap = [30, 28, 26][i]
        k = min(1, (UP - 8 - base - gap) / (top - bottom))
        return heights(contours, lambda y: base + gap + (y - bottom) * k)
    k = min(1, (TOP_OF_SMALL - bottom) / (top - bottom))
    return heights(contours, lambda y: bottom + (y - bottom) * k)


# Where the ogonek of a letter grows from: its right edge.
OGONEK = {"a": 520, "e": 420, "i": 400, "u": 526, "A": 566, "E": 500, "I": 390, "U": 420}


# The tail of y and the foot of t push the mark below them to the right.
ASIDE = {
    ("y", "\u0323"): (96, 104, 124),
    ("t", "\u0327"): (44, 44, 44),
    ("t", "\u0326"): (30, 30, 30),
}


def below(mark, i, center, letter=""):
    center += ASIDE.get((letter, mark), (0, 0, 0))[i]
    contours = natural(BELOW[mark], i, center)
    if mark == "\u0328":
        right = OGONEK.get(letter, center + 80)
        contours = move(contours, right - box(contours)[2], [30, 26, 24][i])
    if mark == "\u0327":
        contours = move(contours, 0, [10, 8, 6][i])
    return contours


def caron_apostrophe(i, x):
    """The caron of d, t, l and L is written like an apostrophe."""
    contours = fit("quoteright", [70, 98, 124][i], STEM[i], STEM[i], LOWER)
    left, _, _, top = box(contours)
    return move(contours, x - left, ASC + 10 - top)


NARROW = {
    "ď": (lambda i: small("d", 384, STEM[i], BAR[i], 226), [470, 462, 456]),
    "ť": (lambda i: small("t", 372, STEM[i], BAR[i], 240), [436, 442, 452]),
    "ľ": (stem_l, [390, 384, 378]),
    "Ľ": (LETTERS["L"][0], [380, 372, 366]),
}


def compose(char):
    """An accented letter from its parts, named as in the Sans."""
    full = unicodedata.normalize("NFD", char)
    letter, marks = full[0], list(full[1:])
    if HORN in marks:
        marks.remove(HORN)
        letter = unicodedata.normalize("NFC", letter + HORN)
    if char in "ģĢķĶļĻņŅŗŖ":  # Latvian writes these cedillas as commas
        marks = ["\u0312" if char == "ģ" else "\u0326"]
    return letter, marks


def accented(char, letters=LETTERS):
    if char in NARROW:
        draw, x = NARROW[char]
        return lambda i: draw(i) + caron_apostrophe(i, x[i])
    letter, marks = compose(char)
    tops, lows = [m for m in marks if m in ABOVE], [m for m in marks if m in BELOW]
    if tops:
        letter = {"i": "ı", "j": "ȷ"}.get(letter, letter)
    draw, center = letters[letter]
    base = CAP if letter.isupper() else ASC if letter in "lhkbd" else XH

    def contours(i):
        done = list(draw(i))
        for mark in lows:
            done += below(mark, i, center, letter)
        if tops:
            done += above(
                tops,
                i,
                center,
                base,
                {**dict.fromkeys("ƠƯ", 300), **dict.fromkeys("ơư", 330)}.get(letter, 440),
            )
        return done

    return contours


for char, (draw, center) in LETTERS.items():
    top = CAP if char.isupper() else XH
    add(NAME[char], f"{ord(char):04X}", draw, anchors={"top": (center, top), "bottom": (center, 0)})
ACCENTED = [
    c for c in NAME
    if len(unicodedata.normalize("NFD", c)) > 1 and c.isalpha() and c not in LETTERS
]  # fmt: skip
for char in ACCENTED:
    letter, _ = compose(char)
    center = LETTERS[letter][1]
    top = CAP if char.isupper() else XH
    add(NAME[char], f"{ord(char):04X}", accented(char), anchors={"bottom": (center, 0)})

# Single-storey a, the one of the Sans.
SIMPLE = LETTERS | {"a": (lower("a", 446, 292), 292)}
SIMPLE_A = ["a", *(c for c in ACCENTED if compose(c)[0] == "a")]
for char in SIMPLE_A:
    draw = SIMPLE["a"][0] if char == "a" else accented(char, SIMPLE)
    anchors = {"top": (292, XH), "bottom": (292, 0)} if char == "a" else {}
    add(f"{NAME[char]}.ss01", None, draw, anchors=anchors)
add("idotaccent", None, LETTERS["i"][0], anchors={"bottom": (326, 0)})

# Marks for letters without a drawing of their own: no width, over the cell before.
for mark, name in (ABOVE | BELOW).items():
    side = "_top" if mark in ABOVE else "_bottom"
    height = XH if mark in ABOVE else 0

    def draw(i, mark=mark):
        if mark in ABOVE:
            return above([mark], i, -300, XH)
        return below(mark, i, -300)

    anchors = {side: (-300, height)}
    if mark in ABOVE:
        anchors["top"] = (-300, XH + 220)
    add(name, f"{ord(mark):04X}", draw, anchors=anchors, width=0)
add(
    "horncomb", "031B", lambda i: natural("horncomb", i, -110),
    anchors={"_horn": (-110, XH)}, width=0,
)  # fmt: skip
for name in [g.name for g in sans.glyphs if g.name.startswith(("brevecomb_", "circumflexcomb_"))]:
    marks = [next(m for m, n in ABOVE.items() if n == part) for part in name.split("_")]
    add(
        name, None, lambda i, marks=marks: above(marks, i, -300, XH),
        anchors={"_top": (-300, XH)}, width=0,
    )  # fmt: skip
for char, name in {
    "¨": "\u0308", "˙": "\u0307", "´": "\u0301", "˝": "\u030b", "ˇ": "\u030c", "˘": "\u0306",
    "˚": "\u030a", "˜": "\u0303", "¯": "\u0304",
}.items():  # fmt: skip
    add(NAME[char], f"{ord(char):04X}", lambda i, m=name: above([m], i, 300, XH))
for char, mark in {"¸": "\u0327", "˛": "\u0328"}.items():
    add(NAME[char], f"{ord(char):04X}", lambda i, m=mark: below(m, i, 300))
add(
    "grave",
    "0060",
    lambda i: [
        poly((336, 610), (212, 780), (212 + [60, 110, 160][i], 780), (336 + [36, 76, 118][i], 610))
    ],
)
add("circumflex", "02C6", lambda i: above(["\u0302"], i, 300, XH))


def caret(i):
    """Tall enough to read as an operator in code, unlike the accent."""
    return [stroke([(118, 372), (300, CAP - [22, 53, 92][i]), (482, 372)], SIGN[i])]


add("asciicircum", "005E", caret)

# --- Figures ---

zero = upper("zero", 452, 300, [v * 0.96 for v in CAP_STEM], [v * 0.96 for v in CAP_BAR])
for name, (ink, center) in FIGURES.items():
    factor = {"four": 0.92, "eight": 0.94, "seven": 1.06, "two": 1.02}.get(name, 1)
    stems, bars = [v * factor for v in CAP_STEM], [v * factor for v in CAP_BAR]
    char = {"two": "2", "three": "3", "four": "4", "five": "5", "seven": "7", "eight": "8"}[name]
    add(name, f"{ord(char):04X}", upper(name, ink, center, stems, bars))
add("zero", "0030", lambda i: slash_in(zero(i), i))


def figure_three(i):
    """Flat on top, which keeps it apart from 8, S and 2."""
    s, b = CAP_STEM[i], CAP_BAR[i]
    right, knee = 520 + (-6, 0, 7)[i] - s / 2, [446, 450, 462][i]
    turn = knee - b / 2
    start = [250, 236, 206][i]
    bowl = [(start, turn), (318, turn), (450, turn, right, 346, right, 222)]
    bowl += [(right, 90, 430, b / 2 - 9, 296, b / 2 - 9), (88, b / 2 - 9)]
    w = [34, 82, 128][i]
    lean = w * 0.72
    slope_down = poly(
        (490, CAP - b * 0.5),
        (490 - lean * 1.5, CAP - b * 0.5),
        (start, turn),
        (start + lean * 1.5, turn),
    )
    return [
        rect(94, CAP - b, 490, CAP),
        reverse(slope_down) if area(slope_down) < 0 else slope_down,
        ribbon(bowl, s, b),
    ]


def figure_seven(i):
    """The drop on the left keeps it apart from Z and ?."""
    seven = upper("seven", 462, 304, [v * 1.04 for v in CAP_STEM], [v * 1.04 for v in CAP_BAR])(i)
    left = box(seven)[0]
    return [*seven, rect(left, CAP - [160, 178, 206][i], left + CAP_STEM[i] * 0.9, CAP)]


add("seven", "0037", figure_seven)
add("three", "0033", figure_three)
add("one", "0031", figure_one)
add("six", "0036", upper("six.ss02", 462))
add("nine", "0039", upper("nine.ss02", 462))
add("zero.ss02", None, zero)

SMALL = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"]
# One set of small figures, set high or low.
for name in SMALL:
    for kind, down in (("superior", 0), ("inferior", -615)):
        add(
            name + kind, sans.glyphs[name + kind].unicode,
            lambda i, n=name + "superior", dy=down: move(natural(n, i), 0, dy),
        )  # fmt: skip
add("ordfeminine", "00AA", lambda i: natural("ordfeminine", i))
add("ordmasculine", "00BA", lambda i: natural("ordmasculine", i))


def small_figure(name, i, x, y):
    """A figure of a fraction, `x` its middle and `y` its foot."""
    ink = {"one": 120}.get(name, 222) + (-8, 0, 12)[i]
    drawn = fit(name, ink, [26, 58, 82][i], [25, 50, 66][i], UPPER, 300, 340 / 740)
    return move(drawn, x - 300, y)


def fraction(above_line, below_line):
    def draw(i):
        line = slope_line(i, 150, -10, 450, CAP + 10, [28, 52, 72])
        top = small_figure(above_line, i, 132, CAP - 340)
        return [line, *small_figure(below_line, i, 468, 0), *top]

    return draw


def slope_line(i, x0, y0, x1, y1, weight):
    return stroke([(x0, y0), (x1, y1)], weight[i])


for name, over, under in (
    ("onehalf", "one", "two"), ("onequarter", "one", "four"), ("threequarters", "three", "four"),
    ("oneeighth", "one", "eight"), ("threeeighths", "three", "eight"),
    ("fiveeighths", "five", "eight"), ("seveneighths", "seven", "eight"),
    ("onethird", "one", "three"), ("twothirds", "two", "three"),
):  # fmt: skip
    add(name, sans.glyphs[name].unicode, fraction(over, under))

# --- Punctuation: larger than in the Sans, code is read by it ---


def point(i, y, x=MIDDLE):
    return ellipse(x, y, POINT[i], POINT[i])


def comma(i):
    """A slanted stroke as tall as two points, so it is never read as one."""
    top, bottom = 2 * POINT[i] - 6, [-150, -166, -178][i]
    wide, foot = [66, 118, 168][i], [44, 88, 130][i]
    right = 300 + wide / 2 + [14, 18, 22][i]
    end = 300 - [118, 128, 146][i]
    return [poly((right - wide, top), (end, bottom), (end + foot, bottom), (right, top))]


def low(i):
    return POINT[i] - 6


COLON_TOP = [490, 470, 446]
add("period", "002E", lambda i: [point(i, low(i))])
add("comma", "002C", comma)
add("colon", "003A", lambda i: [point(i, low(i)), point(i, COLON_TOP[i])])
add("semicolon", "003B", lambda i: [*comma(i), point(i, COLON_TOP[i])])
add(
    "ellipsis",
    "2026",
    lambda i: [ellipse(x, r - 6, r, r) for r in [[34, 54, 72][i]] for x in (108, 300, 492)],
)
add(
    "midlineEllipsis",
    "22EF",
    lambda i: [ellipse(x, AXIS, r, r) for r in [[34, 54, 72][i]] for x in (108, 300, 492)],
    False,
)
add(
    "verticalEllipsis",
    "22EE",
    lambda i: [ellipse(300, AXIS + d, r, r) for r in [[36, 60, 80][i]] for d in (-230, 0, 230)],
    False,
)
add("periodcentered", "00B7", lambda i: [point(i, AXIS)])
add("bullet", "2022", lambda i: [ellipse(300, AXIS, r, r) for r in [[104, 134, 154][i]]])
for name, code in (("exclam", "0021"), ("exclamdown", "00A1")):

    def exclamation(i, down=name == "exclamdown"):
        wide, thin = [44, 104, 164][i], [30, 72, 112][i]
        foot = 2 * POINT[i] + [96, 74, 56][i]
        top = [
            (300 + wide / 2, CAP),
            (300 - wide / 2, CAP),
            (300 - thin / 2, foot),
            (300 + thin / 2, foot),
        ]
        contours = [poly(*top), point(i, low(i))]
        if down:
            contours = [[(600 - x, XH - y, k, s) for x, y, k, s in c] for c in contours]
        return contours

    add(name, code, exclamation)
add("question", "003F", upper("question", 392, 306))
add(
    "questiondown",
    "00BF",
    lambda i: fit("questiondown", 416, CAP_STEM[i], CAP_BAR[i], UPPER, MIDDLE, CAP / 740),
)
for name, ink in (
    ("quotesinglbase", 0),
    ("quoteleft", 0),
    ("quoteright", 0),
    ("quotedblbase", 1),
    ("quotedblleft", 1),
    ("quotedblright", 1),
):
    ink_at = [[96, 158, 214], [232, 340, 424]][ink]
    dy = 0 if "base" in name else -14
    add(
        name,
        sans.glyphs[name].unicode,
        lambda i, n=name, w=ink_at, dy=dy: move(
            fit(n, w[i], STEM[i] * 1.05, STEM[i], LOWER), 0, dy
        ),
    )


def tick(i, x):
    wide, thin = [44, 96, 146][i], [30, 72, 112][i]
    return poly((x + wide / 2, ASC), (x - wide / 2, ASC), (x - thin / 2, 440), (x + thin / 2, 440))


add("quotesingle", "0027", lambda i: [tick(i, 300)])
add(
    "quotedbl",
    "0022",
    lambda i: [tick(i, 300 + d * s) for s in [[84, 104, 122][i]] for d in (-1, 1)],
)
add("minute", "2032", lambda i: natural("minute", i))
add("second", "2033", lambda i: natural("second", i))

# Brackets, slashes and bars share a top and a bottom, centred on capitals and figures.
FENCE = (-110, 840)
BRACKET = {
    "parenleft": (300, 344),
    "parenright": (300, 256),
    "bracketleft": (250, 304),
    "bracketright": (250, 296),
    "braceleft": (440, 326),
    "braceright": (440, 274),
}


def fence(name, ink, center):
    def draw(i):
        contours = fit(
            name, ink + (-10, 0, 20)[i], [33, 79, 128][i], [31, 78, 116][i], SYMBOL, center
        )
        _, bottom, _, top = box(contours)
        k = (FENCE[1] - FENCE[0]) / (top - bottom)
        return heights(contours, lambda y: FENCE[0] + (y - bottom) * k)

    return draw


for name, (ink, center) in BRACKET.items():
    add(name, sans.glyphs[name].unicode, fence(name, ink, center))
RAIL = [32, 76, 128]


def slope(i, x0, y0, x1, y1):
    """A slanted line whose ends are cut level."""
    half = RAIL[i] / 2 * math.hypot(x1 - x0, y1 - y0) / abs(y1 - y0)
    return poly((x0 + half, y0), (x1 + half, y1), (x1 - half, y1), (x0 - half, y0))


add("slash", "002F", lambda i: [slope(i, 112, FENCE[0], 488, FENCE[1])])
add("backslash", "005C", lambda i: [slope(i, 488, FENCE[0], 112, FENCE[1])])
add("bar", "007C", lambda i: [rect(300 - RAIL[i] / 2, FENCE[0], 300 + RAIL[i] / 2, FENCE[1])])
add(
    "brokenbar",
    "00A6",
    lambda i: [
        rect(300 - RAIL[i] / 2, a, 300 + RAIL[i] / 2, b)
        for a, b in ((FENCE[0], 270), (430, FENCE[1]))
    ],
)
add("fraction", "2044", lambda i: [stroke([(76, 0), (524, CAP)], SIGN[i])])
add("divisionslash", "2215", lambda i: [stroke([(94, -20), (506, 720)], SIGN[i])])


def bar(x0, x1, y, weight=SIGN):
    return lambda i: [rect(x0, y - weight[i] / 2, x1, y + weight[i] / 2)]


HYPHEN, EN, EM = (132, 468), (60, 540), (0, 600)
add("hyphen", ["002D", "2011"], bar(*HYPHEN, AXIS))
add("softhyphen", "00AD", bar(*HYPHEN, AXIS))
add("endash", "2013", bar(*EN, AXIS))
add("emdash", "2014", bar(*EM, AXIS), False)
# A gap, so __init__ shows how many there are.
add("underscore", "005F", bar(40, 560, -100, RAIL), False)
add("hyphen.case", None, bar(*HYPHEN, CAP / 2))
add("endash.case", None, bar(*EN, CAP / 2))
add("emdash.case", None, bar(*EM, CAP / 2), False)
for name, ink in (
    ("guillemetleft", 470),
    ("guillemetright", 470),
    ("guilsinglleft", 270),
    ("guilsinglright", 270),
):
    for suffix, middle in (("", 300), (".case", CAP / 2)):
        code = sans.glyphs[name].unicode if not suffix else None
        add(
            name + suffix,
            code,
            lambda i, n=name, w=ink, m=middle: sign(n, w + (-20, 0, 30)[i], SIGN[i] * 0.94, m),
        )

# --- Operators: one width, one weight, one axis ---

LEFT, RIGHT = 64, 536
add(
    "plus",
    "002B",
    lambda i: (
        bar(LEFT, RIGHT, AXIS)(i)
        + [rect(300 - SIGN[i] / 2, AXIS - 236, 300 + SIGN[i] / 2, AXIS + 236)]
    ),
)
add("minus", "2212", bar(LEFT, RIGHT, AXIS))
add(
    "multiply",
    "00D7",
    lambda i: [
        stroke([(300 - 168, AXIS - 168 * d), (300 + 168, AXIS + 168 * d)], SIGN[i]) for d in (1, -1)
    ],
)
add(
    "divide",
    "00F7",
    lambda i: (
        bar(LEFT, RIGHT, AXIS)(i)
        + [
            ellipse(300, AXIS + d * [168, 184, 202][i], r, r)
            for r in [[42, 66, 84][i]]
            for d in (1, -1)
        ]
    ),
)
GAP = [105, 110, 126]
RULE = [34, 78, 120]


def equal(i):
    return bar(LEFT, RIGHT, AXIS + GAP[i], RULE)(i) + bar(LEFT, RIGHT, AXIS - GAP[i], RULE)(i)


add("equal", "003D", equal)
add(
    "notequal",
    "2260",
    lambda i: [*equal(i), stroke([(186, AXIS - 330), (414, AXIS + 330)], RULE[i])],
)
add(
    "equivalence",
    "2261",
    lambda i: [r for d in (190, 0, -190) for r in bar(LEFT, RIGHT, AXIS + d, [34, 70, 96])(i)],
)


def chevron(i, side, y=AXIS, half=244, weight=SIGN, x0=LEFT, x1=RIGHT):
    """< for side -1, > for side 1, drawn from x0 to x1."""
    left, right = x0, x1
    for _ in range(20):
        back, tip = (left, right) if side > 0 else (right, left)
        contour = stroke([(back, y + half), (tip, y), (back, y - half)], weight[i])
        low, _, high, _ = box([contour])
        left, right = left + x0 - low, right + x1 - high
    return contour


add("less", "003C", lambda i: [chevron(i, -1)])
add("greater", "003E", lambda i: [chevron(i, 1)])
for name, code, side in (("lessequal", "2264", -1), ("greaterequal", "2265", 1)):
    add(
        name,
        code,
        lambda i, s=side: (
            [chevron(i, s, AXIS + 80, 170, RULE)] + bar(LEFT, RIGHT, AXIS - 240, RULE)(i)
        ),
    )
add(
    "plusminus",
    "00B1",
    lambda i: (
        bar(LEFT, RIGHT, AXIS + 70, RULE)(i)
        + [rect(300 - RULE[i] / 2, AXIS - 120, 300 + RULE[i] / 2, AXIS + 260)]
        + bar(LEFT, RIGHT, AXIS - 240, RULE)(i)
    ),
)
add(
    "logicalnot",
    "00AC",
    lambda i: (
        bar(LEFT, RIGHT, AXIS + 60)(i) + [rect(RIGHT - SIGN[i], AXIS - 160, RIGHT, AXIS + 60)]
    ),
)
add("asciitilde", "007E", lambda i: scale(sign("asciitilde", 484, SIGN[i] * 0.94), 1, 1.22))
add("approxequal", "2248", lambda i: sign("approxequal", 440, SIGN[i] * 1.12))
add("asterisk", "002A", lambda i: sign("asterisk", 576, SIGN[i] * 0.96))
add(
    "numbersign",
    "0023",
    lambda i: fit("numbersign", 520, [33, 70, 98][i], [33, 68, 94][i], UPPER, 300, CAP / 740),
)
add(
    "percent",
    "0025",
    lambda i: fit(
        "percent",
        572,
        [31, 68, 100][i],
        [31, 69, 100][i],
        ([31, 76, 113], [31, 72, 120]),
        300,
        CAP / 740,
    ),
)
add(
    "perthousand",
    "2030",
    lambda i: fit(
        "perthousand",
        584,
        [26, 44, 58][i],
        [28, 52, 72][i],
        ([31, 76, 113], [31, 72, 120]),
        300,
        CAP / 740,
    ),
)
add("ampersand", "0026", upper("ampersand", 524, 304, [35, 78, 122]))
add(
    "at",
    "0040",
    lambda i: fit(
        "at", 540, [30, 50, 70][i], [30, 54, 74][i], ([32, 68, 110], [32, 68, 110]), 300, 0.96
    ),
)
add(
    "dollar",
    "0024",
    lambda i: move(
        fit("dollar", 440 + (-12, 0, 14)[i], CAP_STEM[i], CAP_BAR[i], UPPER, 300, 0.93), 0, 8
    ),
)
add("cent", "00A2", lower("cent", 436, 304))
add("sterling", "00A3", upper("sterling", 452))
add("yen", "00A5", upper("yen", 524))
add("euro", "20AC", upper("euro", 500))
add(
    "dong",
    "20AB",
    lambda i: fit("dong", 440, STEM[i], BAR[i] * 0.94, ([33, 88, 158], [31, 73, 124]), 300),
)
add("currency", "00A4", lambda i: sign("currency", 460, SIGN[i]))
for name, ink in (
    ("kip", 530),
    ("baht", 440),
    ("won", 584),
    ("ruble", 510),
    ("rupeeIndian", 460),
    ("bitcoin", 440),
):
    dense = [32, 62, 94] if name == "won" else [35, 80, 124]
    add(name, sans.glyphs[name].unicode, upper(name, ink, 300, dense, CAP_BAR, (0, 0, 8)))


def peso(i):
    """P with the ends of two lines; drawn through, they would close its bowl."""
    letter = upper("P", 410, 306)(i)
    w = [30, 54, 74][i]
    ends = [(24, 120), (492, 576)]
    rows = [CAP * 0.81, CAP * 0.58]
    return letter + [rect(a, y - w / 2, b, y + w / 2) for y in rows for a, b in ends]


add("peso", "20B1", peso)
add(
    "section",
    "00A7",
    lambda i: fit("section", 430, [33, 70, 98][i], [31, 62, 82][i], LOWER, 300, 0.88),
)
add("paragraph", "00B6", upper("paragraph", 430, 300, [34, 74, 112], [33, 70, 96]))
add("dagger", "2020", lambda i: fit("dagger", 400, SIGN[i], SIGN[i], SYMBOL))
add("daggerdbl", "2021", lambda i: fit("daggerdbl", 400, SIGN[i], SIGN[i], SYMBOL))
add(
    "degree",
    "00B0",
    lambda i: sign("degree", 300, [32, 64, 92][i], 590, ([35, 72, 126], [35, 72, 126])),
)
for name, ink, middle in (
    ("copyright", 560, 350),
    ("registered", 400, 540),
    ("trademark", 560, 560),
):
    add(
        name,
        sans.glyphs[name].unicode,
        lambda i, n=name, w=ink, m=middle: sign(
            n, w, [28, 46, 60][i], m, ([32, 60, 90], [32, 60, 90])
        ),
    )
add("numero", "2116", upper("numero", 570, 300, [30, 58, 84], CAP_BAR, (0, 0, 4)))
for name, ink in (("celsius", 566), ("fahrenheit", 546)):
    add(name, sans.glyphs[name].unicode, upper(name, ink, 300, [32, 64, 92], CAP_BAR, (0, 0, 8)))

# --- Greek and mathematics ---

for name, ink in (
    ("Omega", 500),
    ("Delta", 530),
    ("Tau", 488),
    ("Phi", 530),
    ("summation", 470),
    ("product", 480),
    ("radical", 550),
    ("integral", 300),
    ("partialdiff", 446),
    ("emptyset", 520),
    ("diameter", 520),
):
    codes = sans.glyphs[name].unicodes
    add(name, codes, upper(name, ink))
for name, ink in (
    ("mu", 452),
    ("micro", 452),
    ("pi", 510),
    ("tau", 420),
    ("omega", 556),
    ("phi", 548),
):
    if sans.glyphs[name]:
        stems = [32, 62, 96] if name in ("omega", "phi") else STEM
        add(name, sans.glyphs[name].unicodes, lower(name, ink, 300, stems, BAR, (0, 0, 8)))
add(
    "infinity",
    "221E",
    lambda i: sign("infinity", 556, [32, 66, 96][i], AXIS, ([34, 79, 147], [34, 79, 147])),
)
add("element", "2208", lambda i: sign("element", 440, SIGN[i]))
add("notelement", "2209", lambda i: sign("notelement", 440, SIGN[i]))

# --- Arrows, shapes and keys: upright in both slopes ---

ARROWS = {
    "leftArrow": 530, "rightArrow": 530, "leftRightArrow": 560, "upArrow": 430, "downArrow": 430,
    "upDownArrow": 410, "upRightArrow": 440, "downRightArrow": 440, "downLeftArrow": 440,
    "upLeftArrow": 440, "leftDoubleArrow": 540, "rightDoubleArrow": 540,
    "leftRightDoubleArrow": 560, "checkmark": 520, "ballotx": 440, "ballotX": 440,
    "returnsymbol": 540, "commandkey": 540, "shiftkey": 540, "optionkey": 540, "controlkey": 460,
    "deletekey": 560, "blackstar": 550, "whitestar": 550, "blackUpTriangle": 500,
    "blackDownTriangle": 500, "blackLeftTriangle": 440, "blackRightTriangle": 440,
    "blackCircle": 440, "whiteCircle": 440, "blackSquare": 420, "whiteSquare": 420,
    "blackDiamond": 500, "whiteDiamond": 500, "ballotBox": 500, "ballotBoxCheck": 500,
    "ballotBoxX": 500,
}  # fmt: skip
for name, ink in ARROWS.items():
    middle = 560 if name == "controlkey" else AXIS
    add(
        name, sans.glyphs[name].unicodes,
        lambda i, n=name, w=ink, m=middle: sign(
            n, w, SIGN[i] * (0.96, 0.96, 0.78 if "ballotBox" in n else 0.9)[i], m
        ), False,
    )  # fmt: skip

for name in (
    "space",
    "nbspace",
    "figurespace",
    "punctuationspace",
    "enspace",
    "emspace",
    "thinspace",
    "hairspace",
    "narrownbspace",
):
    add(name, sans.glyphs[name].unicodes, lambda i: [], False)
add("CR", "000D", lambda i: [], False)
add("zerowidthspace", "200B", lambda i: [], False, width=0)

# --- More alphabets: extended Latin, Greek, Cyrillic ---


def ring(cx, cy, rx, ry, stem, bar):
    return [ellipse(cx, cy, rx, ry), reverse(ellipse(cx, cy, rx - stem, ry - bar))]


def mirror(contours):
    return [reverse([(CELL - x, y, k, s) for x, y, k, s in c]) for c in contours]


def flip(contours, height):
    return [reverse([(x, height - y, k, s) for x, y, k, s in c]) for c in contours]


def turned(contours, height):
    return [[(CELL - x, height - y, k, s) for x, y, k, s in c] for c in contours]


class Size:
    """Height and strokes of capitals, or of small letters that look like small capitals."""

    def __init__(self, i, capital):
        self.i, self.capital = i, capital
        self.top = CAP if capital else XH
        self.stem = (CAP_STEM if capital else STEM)[i]
        self.bar = (CAP_BAR if capital else BAR)[i]

    def sans(self, name, ink, center=MIDDLE, thin=1.0):
        grow = (-12, 0, 14)[self.i]
        stem, bar = self.stem * thin, self.bar * min(1, thin * 1.05)
        return fit(name, ink + grow, stem, bar, UPPER, center, self.top / 740)

    def post(self, x, y0=0, y1=None, thin=1.0):
        half = self.stem * thin / 2
        return rect(x - half, y0, x + half, self.top if y1 is None else y1)

    def beam(self, x0, x1, y):
        """A bar whose lower edge is at `y`."""
        return rect(x0, y, x1, y + self.bar)

    def bowl(self, x0, x1, y1):
        """Stem on the left and a bowl on the right from the baseline to `y1`."""
        s, b, r = self.stem, self.bar, y1 / 2
        turn = min(r, (x1 - x0) * 0.62)
        outer = Outline().to(x0, 0).to(x1 - turn, 0).turn(x1, r, "x").turn(x1 - turn, y1, "y")
        outer.to(x0, y1)
        inner = Outline().to(x0, b).to(x1 - turn, b)
        inner.turn(x1 - s, r, "x").turn(x1 - turn, y1 - b, "y").to(x0, y1 - b)
        return [outer.close(), reverse(inner.close()), rect(x0, 0, x0 + s, y1)]


def gamma(z):
    return [z.post(172), z.beam(172, 500, z.top - z.bar)]


def pi_shape(z):
    return [z.post(128), z.post(472), z.beam(128, 472, z.top - z.bar)]


def be(z):
    return [
        *z.bowl(104, 526, z.top * 0.59),
        z.post(104 + z.stem / 2),
        z.beam(104, 486, z.top - z.bar),
    ]


def soft(z):
    return [*z.bowl(112, 530, z.top * 0.59), z.post(112 + z.stem / 2)]


def hard(z):
    return [
        *z.bowl(176, 550, z.top * 0.59),
        z.post(176 + z.stem / 2),
        z.beam(36, 200, z.top - z.bar),
    ]


def yery(z):
    t = 0.86
    z.stem *= t
    return [*z.bowl(56, 392, z.top * 0.59), z.post(56 + z.stem / 2), z.post(544 - z.stem / 2)]


def de(z):
    s, b, low = z.stem, z.bar, [-132, -136, -140][z.i]
    legs = [rect(34, low, 34 + s * 0.92, b), rect(566 - s * 0.92, low, 566, b), rect(34, 0, 566, b)]
    left = ribbon([(118, b / 2), (150, z.top * 0.3, 184, z.top * 0.6, 184, z.top - b / 2)], s, b)
    return [*legs, left, z.post(482 - s / 2), z.beam(184 - s / 2, 482, z.top - b)]


def el(z):
    s, b = z.stem, z.bar
    left = ribbon([(44, b / 2), (150, b / 2, 172, z.top * 0.4, 172, z.top - b / 2)], s, b)
    return [left, z.post(486), z.beam(172 - s / 2, 486, z.top - b)]


def zhe(z):
    s, h = z.stem * 0.84, z.top
    less = [0, 8, 26][z.i]
    lines = []
    for way in (-1, 1):
        lines.append(
            stroke(
                [
                    (300 + way * (252 - less), h + 1),
                    (300 + way * 40, h * 0.5),
                    (300 + way * (262 - less), -1),
                ],
                s,
            )
        )
    clipped = [[(x, min(max(y, 0), h), k, m) for x, y, k, m in c] for c in lines]
    return [
        *clipped,
        rect(300 - s / 2, 0, 300 + s / 2, h),
        rect(260, h * 0.5 - z.bar * 0.45, 340, h * 0.5 + z.bar * 0.45),
    ]


def che(z):
    s, b, h = z.stem, z.bar, z.top
    left = ribbon(
        [
            (112 + s / 2, h),
            (112 + s / 2, h * 0.62),
            (112 + s / 2, h * 0.42, 190, h * 0.36, 290, h * 0.36),
            (488 - s / 2, h * 0.40),
        ],
        s,
        b,
    )
    return [left, z.post(488 - s / 2)]


def tail(z, x):
    return rect(x - z.stem * 0.9, -138, x, z.bar)


def tse(z):
    return [z.post(88 + z.stem / 2), z.post(472 - z.stem / 2), z.beam(88, 560, 0), tail(z, 560)]


def dzhe(z):
    return [
        z.post(94 + z.stem / 2),
        z.post(506 - z.stem / 2),
        z.beam(94, 506, 0),
        rect(300 - z.stem / 2, -138, 300 + z.stem / 2, z.bar),
    ]


def sha(z, right=544, last=False):
    t = 0.80
    x0 = 56
    xs = [x0 + z.stem * t / 2, (x0 + right) / 2, right - z.stem * t / 2]
    done = [z.post(x, thin=t) for x in xs] + [z.beam(x0, 578 if last else right, 0)]
    return [*done, tail(z, 578)] if last else done


def reversed_e(z):
    return [
        *mirror(z.sans("C", 446, 302)),
        rect(240, z.top / 2 - z.bar / 2, 500, z.top / 2 + z.bar / 2),
    ]


def ukrainian_ie(z):
    return [*z.sans("C", 446, 302), rect(100, z.top / 2 - z.bar / 2, 370, z.top / 2 + z.bar / 2)]


def yu(z):
    s = z.stem * 0.86
    oval = ring(398, z.top / 2, 168, z.top / 2 + 9, s, z.bar)
    return [
        rect(42, 0, 42 + s, z.top),
        rect(42, z.top / 2 - z.bar / 2, 250, z.top / 2 + z.bar / 2),
        *oval,
    ]


def lje(z):
    s = z.stem * 0.82
    z.stem = s
    left = ribbon(
        [(16, z.bar / 2), (92, z.bar / 2, 112, z.top * 0.4, 112, z.top - z.bar / 2)], s, z.bar
    )
    return [
        left,
        z.beam(112 - s / 2, 300, z.top - z.bar),
        z.post(300),
        *z.bowl(300 - s / 2, 584, z.top * 0.59),
    ]


def nje(z):
    s = z.stem * 0.82
    z.stem = s
    return [
        z.post(40 + s / 2),
        z.beam(40, 300, z.top * 0.59 - z.bar),
        z.post(300),
        *z.bowl(300 - s / 2, 584, z.top * 0.59),
    ]


def tshe(z, hook):
    """Ћ and Ђ: a stem under a wide bar, an arch, and for Ђ a hook below."""
    s, b, h = z.stem, z.bar, z.top
    end = [(490 - s / 2, h * 0.34), (490 - s / 2, 0)]
    if hook:
        end = [(490 - s / 2, 40), (490 - s / 2, -70, 440, -140 + b / 2, 330, -140 + b / 2)]
    arch = ribbon(
        [
            (160, h * 0.44),
            (220, h * 0.6, 300, h * 0.61, 340, h * 0.61),
            (440, h * 0.61, 490 - s / 2, h * 0.52, *end[0]),
            end[1],
        ],
        s,
        b,
    )
    return [z.beam(30, 470, h - b), z.post(160), arch]


def u_cyrillic(z):
    h = z.top
    less = [0, 14, 34][z.i]
    down = stroke([(556 - less, h + 60), (218, -20)], z.stem * 0.96)
    left = stroke([(44 + less, h + 60), (330, h * 0.28)], z.stem * 0.96)
    keep = lambda c, low: [(x, min(max(y, low), h), k, m) for x, y, k, m in c]
    foot = ribbon([(250, h * 0.12), (228, z.bar / 2, 200, z.bar / 2, 96, z.bar / 2)], z.stem, z.bar)
    return [keep(down, h * 0.08), keep(left, h * 0.2), foot]


def theta(z):
    return [*z.sans("O", 472), rect(94, z.top / 2 - z.bar / 2, 506, z.top / 2 + z.bar / 2)]


def lambda_capital(z):
    s, h = z.stem * 1.06, z.top
    foot = [262, 242, 214][z.i]
    lines = [
        stroke([(300 - foot, -40), (300, h + 40)], s),
        stroke([(300, h + 40), (300 + foot, -40)], s),
    ]
    return [[(x, min(max(y, 0), h), k, m) for x, y, k, m in c] for c in lines]


def xi_capital(z):
    return [
        z.beam(96, 504, z.top - z.bar),
        z.beam(130, 470, z.top / 2 - z.bar / 2),
        z.beam(96, 504, 0),
    ]


def psi(z, low, high):
    z.stem *= [1, 0.92, 0.72][z.i]
    s, b, h = z.stem, z.bar, z.top
    floor = h * 0.25 if z.capital else 0
    x0, x1 = 70 + s / 2, 530 - s / 2
    r = h * 0.4
    y = floor + b / 2 - (0 if z.capital else 8)
    left = ribbon([(x0, h), (x0, y + r), (x0, y + r * 0.3, 170, y, 300, y)], s, b)
    right = ribbon([(300, y), (430, y, x1, y + r * 0.3, x1, y + r), (x1, h)], s, b)
    return [left, right, rect(300 - s / 2, low, 300 + s / 2, high)]


def small_beta(i):
    body = LETTERS["ß"][0](i)
    if area(max(body, key=lambda c: abs(area(c)))) < 0:
        body = [reverse(c) for c in body]
    left = box(body)[0]
    return [*body, rect(left, -176, left + STEM[i], 120)]


def small_gamma(i):
    return [*LETTERS["v"][0](i), rect(300 - STEM[i] / 2, -176, 300 + STEM[i] / 2, 120)]


def small_delta(i):
    s, b = STEM[i], BAR[i]
    oval = ring(300, 236, 234 + (-6, 0, 7)[i], 246, s, b)
    neck = ribbon(
        [
            (330, 482 - b / 2),
            (250, 520, 178, 590, 178, 650),
            (178, 700, 230, ASC - b / 2, 330, ASC - b / 2),
            (470, ASC - b / 2),
        ],
        s,
        b,
    )
    return [*oval, neck]


def small_epsilon(i):
    three = fit("three", 424, STEM[i], BAR[i], UPPER, 300, XH / 740)
    return mirror(three)


def small_zeta(i):
    s, b = STEM[i], BAR[i]
    line = [
        (478, ASC - b / 2),
        (250, 600, 118, 400, 118, 230),
        (118, 90, 210, b / 2, 330, b / 2),
        (450, b / 2, 494, -16, 494, -70),
        (494, -120, 470, -150, 430, -176),
    ]
    return [rect(124, ASC - b, 484, ASC), ribbon(line, s, b)]


def small_eta(i):
    body = LETTERS["n"][0](i)
    right = box(body)[2]
    return [*body, rect(right - STEM[i], -176, right, 200)]


def small_theta(i):
    s, b = STEM[i], BAR[i]
    return [
        *ring(300, ASC / 2, 212, ASC / 2 + 9, s, b),
        rect(120, ASC / 2 - b / 2, 480, ASC / 2 + b / 2),
    ]


def small_lambda(i):
    s = STEM[i]
    long = ribbon(
        [(96, ASC - BAR[i] / 2), (190, ASC - BAR[i] / 2, 212, 690, 244, 600), (478, 0)], s, BAR[i]
    )
    short = stroke([(318, 452), (92, -40)], s)
    return [long, [(x, max(y, 0), k, m) for x, y, k, m in short]]


def small_xi(i):
    s, b = STEM[i], BAR[i]
    upper = [
        (478, ASC - b / 2),
        (300, ASC - b / 2, 164, 690, 164, 590),
        (164, 500, 240, 420, 400, 420),
    ]
    lower_part = [
        (400, 420),
        (220, 420, 116, 340, 116, 220),
        (116, 90, 210, b / 2, 330, b / 2),
        (450, b / 2, 494, -16, 494, -70),
        (494, -120, 470, -150, 430, -176),
    ]
    return [ribbon(upper, s, b), ribbon(lower_part, s, b)]


def small_rho(i):
    s, b = STEM[i], BAR[i]
    left = 66 - (-6, 0, 7)[i]
    return [*ring(300, XH / 2, 300 - left, XH / 2 + 10, s, b), rect(left, -176, left + s, XH / 2)]


def small_sigma(i):
    s, b = STEM[i], BAR[i]
    return [
        *ring(278, (XH - 6) / 2, 220 + (-6, 0, 7)[i], (XH + 14) / 2, s, b),
        rect(278, XH - b, 562, XH),
    ]


def final_sigma(i):
    s, b = STEM[i], BAR[i]
    line = [
        (496, XH - b),
        (440, XH - b / 2, 400, XH - b / 2, 340, XH - b / 2),
        (190, XH - b / 2, 104 + s / 2 - 20, 420, 104 + s / 2 - 20, 280),
        (104 + s / 2 - 20, 90, 210, b / 2, 330, b / 2),
        (450, b / 2, 494, -16, 494, -70),
        (494, -120, 470, -150, 430, -176),
    ]
    return [ribbon(line, s, b)]


def small_chi(i):
    s = STEM[i] * 0.96
    lines = [stroke([(64, XH + 60), (536, -236)], s), stroke([(536, XH + 60), (64, -236)], s)]
    return [[(x, min(max(y, -176), XH), k, m) for x, y, k, m in c] for c in lines]


def sized(draw, capital, *more):
    return lambda i: draw(Size(i, capital), *more)


def from_sans(name, ink, capital, center=MIDDLE, change=None, thin=1.0):
    def draw(i):
        z = Size(i, capital)
        contours = z.sans(name, ink, center, thin)
        return change(contours) if change else contours

    return draw


def with_dot(char, x, y):
    return lambda i: [*LETTERS[char][0](i), ellipse(x, y, DOT[i], DOT[i])]


def hooked(char):
    """n and N with the tail of a j."""

    def draw(i):
        body = LETTERS[char][0](i)
        s, b, right = STEM[i], BAR[i], box(body)[2]
        x = right - s / 2
        hook = ribbon(
            [(x, 60), (x, -40), (x, -130, x - 60, -176 + b / 2, x - 150, -176 + b / 2)], s, b
        )
        return [*body, hook]

    return draw


def long_s(i):
    s, b = STEM[i], BAR[i]
    line = [(250, 0), (250, 560), (250, 690, 320, ASC - b / 2, 480, ASC - b / 2)]
    return [ribbon(line, s, b), rect(120, 0, 420, b)]


def florin(i):
    s, b = STEM[i], BAR[i]
    line = [
        (96, -176 + b / 2),
        (190, -176 + b / 2, 226, -120, 240, -20),
        (326, 590),
        (342, 700, 390, ASC - b / 2, 520, ASC - b / 2),
    ]
    return [ribbon(line, s, b), rect(140, 380 - b / 2, 470, 380 + b / 2)]


def apostrophe_n(i):
    n = small("n", 372, STEM[i] * 0.94, BAR[i], 392)
    return n + caron_apostrophe(i, 34)


MORE = {
    "ĸ": (from_sans("K", 446, False, 316), 300), "Ŀ": (with_dot("L", 440, 365), 300),
    "ŀ": (with_dot("l", 460, 400), 262), "ŉ": (apostrophe_n, 392), "Ŋ": (hooked("N"), 300),
    "ŋ": (hooked("n"), 300), "ſ": (long_s, 300), "ƒ": (florin, 300),
    "Ə": (lambda i: turned(fit("e", 470, CAP_STEM[i], CAP_BAR[i], LOWER, 300, CAP / 530), CAP), 300),
    "ə": (lambda i: turned(LETTERS["e"][0](i), XH), 300),
    "Γ": (sized(gamma, True), 330), "Θ": (sized(theta, True), 300),
    "Λ": (sized(lambda_capital, True), 300), "Ξ": (sized(xi_capital, True), 300),
    "Π": (sized(pi_shape, True), 300), "Σ": (upper("summation", 450), 300),
    "Ψ": (sized(psi, True, 0, CAP), 300), "α": (lower("a", 446, 296), 290),
    "β": (small_beta, 300), "γ": (small_gamma, 300), "δ": (small_delta, 300),
    "ε": (small_epsilon, 300), "ζ": (small_zeta, 300), "η": (small_eta, 300),
    "θ": (small_theta, 300), "ι": (lambda i: stem_l(i, XH), 262),
    "κ": (from_sans("K", 446, False, 316), 300), "λ": (small_lambda, 300),
    "ν": (LETTERS["v"][0], 300), "ξ": (small_xi, 300), "ο": LETTERS["o"], "ρ": (small_rho, 300),
    "ς": (final_sigma, 300), "σ": (small_sigma, 300), "υ": (from_sans("U", 430, False), 300),
    "χ": (small_chi, 300), "ψ": (sized(psi, False, -176, ASC), 300),
    "ω": (lower("omega", 556, 300, [32, 62, 96], BAR, (0, 0, 8)), 300),
    "Ω": (upper("Omega", 500), 300),
    "Б": (sized(be, True), 300), "Д": (sized(de, True), 330), "Ж": (sized(zhe, True), 300),
    "З": (upper("three", 430, 298), 300), "И": (from_sans("N", 436, True, 300, mirror), 300),
    "Л": (sized(el, True), 330), "У": (sized(u_cyrillic, True), 300),
    "Ц": (sized(tse, True), 280), "Ч": (sized(che, True), 300), "Ш": (sized(sha, True), 300),
    "Щ": (sized(sha, True, 528, True), 300), "Ъ": (sized(hard, True), 300),
    "Ы": (sized(yery, True), 300), "Ь": (sized(soft, True), 300),
    "Э": (sized(reversed_e, True), 300), "Ю": (sized(yu, True), 300),
    "Я": (from_sans("R", 454, True, 316, mirror), 300), "Ђ": (sized(tshe, True, True), 300),
    "Є": (sized(ukrainian_ie, True), 300), "Љ": (sized(lje, True), 300),
    "Њ": (sized(nje, True), 300), "Ћ": (sized(tshe, True, False), 300),
    "Џ": (sized(dzhe, True), 300), "Ү": LETTERS["Y"], "Ө": (sized(theta, True), 300),
    "б": (lambda i: fit("six.ss02", 462 + (-12, 0, 14)[i], STEM[i], BAR[i], UPPER, 300, ASC / 740), 300),
    "в": (from_sans("B", 420, False, 312), 300), "г": (sized(gamma, False), 330),
    "д": (sized(de, False), 330), "ж": (sized(zhe, False), 300),
    "з": (from_sans("three", 410, False, 298), 300), "и": (from_sans("N", 424, False, 300, mirror), 300),
    "к": (from_sans("K", 446, False, 316), 300), "л": (sized(el, False), 330),
    "м": (from_sans("M", 464, False, 300, None, 0.9), 300), "н": (from_sans("H", 424, False), 300),
    "п": (sized(pi_shape, False), 300), "т": (from_sans("T", 440, False), 300),
    "ц": (sized(tse, False), 280), "ч": (sized(che, False), 300), "ш": (sized(sha, False), 300),
    "щ": (sized(sha, False, 528, True), 300), "ъ": (sized(hard, False), 300),
    "ы": (sized(yery, False), 300), "ь": (sized(soft, False), 300),
    "э": (sized(reversed_e, False), 300), "ю": (sized(yu, False), 300),
    "я": (from_sans("R", 430, False, 312, mirror), 300), "є": (sized(ukrainian_ie, False), 300),
    "љ": (sized(lje, False), 300), "њ": (sized(nje, False), 300), "ћ": LETTERS["ħ"],
    "џ": (sized(dzhe, False), 300), "ө": (sized(theta, False), 300), "ү": (small_gamma, 300),
    "ф": (lower("phi", 548, 300, [32, 62, 96], BAR, (0, 0, 8)), 300),
}  # fmt: skip


def upturned(capital):
    def draw(i):
        z = Size(i, capital)
        return [*gamma(z), rect(500 - z.stem, z.top - z.bar, 500, z.top + 120)]

    return draw


def small_dje(i):
    body = LETTERS["ħ"][0](i)
    s, b, right = STEM[i], BAR[i], box(body)[2]
    x = right - s / 2
    return [
        *body,
        ribbon([(x, 60), (x, -40), (x, -130, x - 60, -176 + b / 2, x - 150, -176 + b / 2)], s, b),
    ]


MORE |= {"Ґ": (upturned(True), 330), "ґ": (upturned(False), 330), "ђ": (small_dje, 300)}
SAME = dict(zip("ΑΒΕΖΗΙΚΜΝΟΡΥΧ", "ABEZHIKMNOPYX")) | dict(zip("АВЕКМНОРСТХЅІЈ", "ABEKMHOPCTXSIJ"))
SAME |= dict(zip("аеорсухѕіј", "aeopcyxsij"))
MORE |= {char: LETTERS[latin] for char, latin in SAME.items()}
MORE |= {"Г": MORE["Γ"], "П": MORE["Π"], "Ф": (upper("Phi", 530), 300)}

for char, (draw, center) in MORE.items():
    if char in "ωΩ":
        continue
    top = CAP if char.isupper() else XH
    anchors = {"top": (center, top), "bottom": (center, 0)}
    add(f"uni{ord(char):04X}", f"{ord(char):04X}", draw, anchors=anchors)

EVERY = LETTERS | MORE | {"ı": LETTERS["ı"], "і": LETTERS["ı"], "ј": LETTERS["ȷ"]}
for char in "ĈĉĔĕĜĝĤĥĬĭĴĵŎŏŜŝŬŭǪǫǴǵǼǽǾǿȲȳ" + "ΪΫΐάέήίΰϊϋόύώ" + "ЁЃЇЌЎЙйёѓїќў":
    letter, _ = compose(char)
    center = EVERY[letter][1]
    add(
        f"uni{ord(char):04X}",
        f"{ord(char):04X}",
        accented(char, EVERY),
        anchors={"bottom": (center, 0)},
    )


def tonos(char, name, ink, center):
    """Greek capitals carry the accent on their left."""

    def draw(i):
        less = [0, 8, 26][i]
        if name == "I":
            letter = scale(capital_i(i), [0.86, 0.82, 0.74][i], 1, 580)
        else:
            letter = upper(name, ink - less, center + less / 2)(i)
        mark = accent("\u0301", i, 0, [0.72, 0.68, 0.58][i])
        left, _, _, top = box(mark)
        return [*letter, *move(mark, 4 - left, CAP + 50 - top)]

    add(f"uni{ord(char):04X}", f"{ord(char):04X}", draw)


for char, name, ink, center in (
    ("Ά", "A", 500, 330), ("Έ", "E", 340, 372), ("Ή", "H", 390, 368), ("Ί", "I", 0, 0),
    ("Ό", "O", 420, 360), ("Ύ", "Y", 440, 364), ("Ώ", "Omega", 440, 364),
):  # fmt: skip
    tonos(char, name, ink, center)


def kai(i, capital=False):
    k = from_sans("K", 446, capital, 316)(i)
    z = Size(i, capital)
    foot = 480
    return [
        *k,
        ribbon([(foot, z.bar), (foot + 30, -20, foot + 10, -90, foot - 50, -150)], z.stem, z.bar),
    ]


add("uni03CF", "03CF", lambda i: kai(i, True))
add("uni03D7", "03D7", kai)

# --- More signs: mathematics, shapes, terminal prompts ---


def sign_of(code, draw, slanted=False, width=CELL, anchors=None):
    add(f"uni{ord(code):04X}", f"{ord(code):04X}", draw, slanted, anchors, width)


def line_sign(*paths, weight=SIGN, slanted=False):
    return lambda i: [stroke(path, weight[i]) for path in paths]


def copy_of(name, dx=0, dy=0):
    return lambda i: move(GLYPHS[name][1][i], dx, dy)


def shape(points, hollow=False):
    """A filled shape, or its outline drawn inward from the same points."""

    def draw(i):
        outer = poly(*points)
        if area(outer) < 0:
            outer = reverse(outer)
        if not hollow:
            return [outer]
        cx = sum(x for x, _ in points) / len(points)
        cy = sum(y for _, y in points) / len(points)
        n, t = len(points), SIGN[i] * [0.8, 0.8, 0.62][i]
        reach = min(
            abs((b[0] - a[0]) * (a[1] - cy) - (a[0] - cx) * (b[1] - a[1])) / math.dist(a, b)
            for a, b in zip(points, points[1:] + points[:1])
        )
        k = max(0.36, 1 - t / reach)
        inner = [(cx + (x - cx) * k, cy + (y - cy) * k, kind, s) for x, y, kind, s in outer]
        assert n == len(inner)
        return [outer, reverse(inner)]

    return draw


# Written as codes: some of these look the same, and editors may swap them for each other.
for code, name in {
    0x02B9: "minute", 0x0374: "minute", 0x02BA: "second", 0x02BC: "quoteright", 0x02C9: "macron",
    0x0384: "acute", 0x0387: "periodcentered", 0x2219: "periodcentered", 0x2010: "hyphen",
    0x037E: "semicolon", 0x2024: "period",
}.items():  # fmt: skip
    sign_of(chr(code), copy_of(name), True)
sign_of("͵", lambda i: move(natural("minute", i), 0, -640), True)
sign_of("΅", lambda i: above(["\u0308", "\u0301"], i, 300, XH), True)
sign_of("˳", lambda i: ring(300, -120, 84, 84, [24, 46, 58][i], [24, 46, 58][i]), True)
sign_of("˷", lambda i: move(sign("asciitilde", 300, SIGN[i] * 0.8), 0, -AXIS - 130), True)
sign_of(
    "⁺",
    lambda i: [
        rect(300 - 130, 600 - RULE[i] * 0.42, 300 + 130, 600 + RULE[i] * 0.42),
        rect(300 - RULE[i] * 0.42, 470, 300 + RULE[i] * 0.42, 730),
    ],
    True,
)


def slope_bar(i, y):
    return stroke([(150, y - 50), (450, y + 50)], [28, 52, 72][i])


sign_of("₮", lambda i: [*LETTERS["T"][0](i), *[slope_bar(i, y) for y in (400, 270)]], True)


sign_of(
    "ℓ",
    lambda i: [
        ribbon(
            [
                (110, 210),
                (330, 420, 440, 560, 440, 660),
                (440, 720, 410, ASC - 20, 360, ASC - 20),
                (280, ASC - 20, 230, 600, 230, 330),
                (230, 110, 270, 30, 350, 30),
                (420, 30, 470, 80, 510, 150),
            ],
            STEM[i] * 0.86,
            BAR[i] * 0.86,
        )
    ],
    True,
)
sign_of(
    "ℕ",
    lambda i: [
        *fit("N", 470, CAP_STEM[i] * 0.55, CAP_BAR[i] * 0.55, UPPER, 300, CAP / 740),
        rect(170, 0, 170 + CAP_STEM[i] * 0.4, CAP),
    ],
    True,
)
sign_of("℮", lambda i: small("e", 500, STEM[i] * 0.95, BAR[i] * 0.66))
sign_of("∀", lambda i: flip(LETTERS["A"][0](i), CAP))
sign_of("∃", lambda i: mirror(LETTERS["E"][0](i)))
sign_of("∋", lambda i: mirror(GLYPHS["element"][1][i]))
sign_of(
    "∌",
    lambda i: [
        *mirror(GLYPHS["element"][1][i]),
        stroke([(180, AXIS - 340), (420, AXIS + 340)], RULE[i]),
    ],
)
sign_of("∐", lambda i: flip(upper("product", 480)(i), CAP))
sign_of("∘", lambda i: ring(300, AXIS, 130, 130, [30, 58, 74][i], [30, 58, 74][i]))
sign_of("∣", lambda i: [rect(300 - RAIL[i] / 2, FENCE[0], 300 + RAIL[i] / 2, FENCE[1])])
sign_of(
    "∥", lambda i: [rect(x - RAIL[i] / 2, FENCE[0], x + RAIL[i] / 2, FENCE[1]) for x in (190, 410)]
)
sign_of("∧", line_sign([(90, 100), (300, 560), (510, 100)]))
sign_of("∨", line_sign([(90, 560), (300, 100), (510, 560)]))
sign_of(
    "∷",
    lambda i: [
        ellipse(x, y, POINT[i] * 0.82, POINT[i] * 0.82)
        for x in (170, 430)
        for y in (AXIS - 160, AXIS + 160)
    ],
)
sign_of("∼", copy_of("asciitilde"))
sign_of(
    "≉",
    lambda i: [
        *GLYPHS["approxequal"][1][i],
        stroke([(186, AXIS - 330), (414, AXIS + 330)], [34, 60, 94][i]),
    ],
)


def subset(i, line=False, middle=AXIS):
    w, r = SIGN[i], 200
    y0, y1 = middle - r + w / 2, middle + r - w / 2
    done = [
        ribbon(
            [
                (510, y1),
                (290, y1),
                (165, y1, 90 + w / 2, middle + 110, 90 + w / 2, middle),
                (90 + w / 2, middle - 110, 165, y0, 290, y0),
                (510, y0),
            ],
            w,
            w,
        )
    ]
    return [*done, rect(90, middle - 330, 510, middle - 330 + RULE[i])] if line else done


def crossed(contours, i):
    return [*contours, stroke([(186, AXIS - 330), (414, AXIS + 330)], RULE[i])]


sign_of("⊂", subset)
sign_of("⊃", lambda i: mirror(subset(i)))
sign_of("⊄", lambda i: crossed(subset(i), i))
sign_of("⊅", lambda i: crossed(mirror(subset(i)), i))
sign_of("⊆", lambda i: subset(i, True, AXIS + 60))
sign_of("⊇", lambda i: mirror(subset(i, True, AXIS + 60)))
sign_of("⌂", shape([(90, 20), (510, 20), (510, 340), (300, 590), (90, 340)], True))
sign_of("⌄", line_sign([(110, 430), (300, 230), (490, 430)]))
sign_of(
    "⌅",
    lambda i: [
        stroke([(110, 150), (300, 370), (490, 150)], SIGN[i]),
        rect(90, 490, 510, 490 + SIGN[i]),
    ],
)
sign_of("⍴", small_rho, True)


def power(i, kind):
    w = SIGN[i] * 0.92
    r = 230
    if kind == "circle":
        return ring(300, AXIS, r, r, w, w)
    if kind == "line":
        return [rect(300 - w / 2, AXIS - 250, 300 + w / 2, AXIS + 250)]
    if kind == "moon":
        outer = Outline().to(400, AXIS + 240)
        outer += [
            (190, AXIS + 250, "offcurve", False),
            (60, AXIS + 90, "offcurve", False),
            (100, AXIS - 70, "curve", False),
        ]
        outer += [
            (140, AXIS - 250, "offcurve", False),
            (400, AXIS - 310, "offcurve", False),
            (530, AXIS - 120, "curve", False),
        ]
        outer += [
            (330, AXIS - 150, "offcurve", False),
            (230, AXIS + 80, "offcurve", False),
            (400, AXIS + 240, "curve", False),
        ]
        return [outer.close()]
    a, k = 0.52, ROUND * 1.18
    x, y = r * math.sin(a), r * math.cos(a)
    path = [(300 - x, AXIS + y)]
    path += [
        (300 - x - (r - x) * k * 0.9, AXIS + y - 60, 300 - r, AXIS + r * 0.42, 300 - r, AXIS),
        (300 - r, AXIS - r * ROUND, 300 - r * ROUND, AXIS - r, 300, AXIS - r),
    ]
    path += [
        (300 + r * ROUND, AXIS - r, 300 + r, AXIS - r * ROUND, 300 + r, AXIS),
        (300 + r, AXIS + r * 0.42, 300 + x + (r - x) * k * 0.9, AXIS + y - 60, 300 + x, AXIS + y),
    ]
    bar_line = rect(300 - w / 2, AXIS + 20, 300 + w / 2, AXIS + 290)
    if kind == "toggle":
        return [
            *ring(300, AXIS, r, r, w, w),
            rect(
                300 - w * [0.5, 0.5, 0.3][i],
                AXIS - [110, 92, 62][i],
                300 + w * [0.5, 0.5, 0.3][i],
                AXIS + [110, 92, 62][i],
            ),
        ]
    return [ribbon(path, w, w), bar_line]


for char, kind in {"⏻": "power", "⏼": "toggle", "⏽": "line", "⭘": "circle", "⏾": "moon"}.items():
    sign_of(char, lambda i, k=kind: power(i, k))
sign_of("◯", lambda i: ring(300, AXIS, 270, 270, SIGN[i] * 0.7, SIGN[i] * 0.7))
sign_of(
    "◎",
    lambda i: [
        *ring(300, AXIS, 230, 230, SIGN[i] * 0.7, SIGN[i] * 0.7),
        ellipse(300, AXIS, 92, 92),
    ],
)
sign_of(
    "◌",
    lambda i: [
        ellipse(
            300 + 215 * math.cos(n * math.pi / 4),
            AXIS + 215 * math.sin(n * math.pi / 4),
            30 + 6 * i,
            30 + 6 * i,
        )
        for n in range(8)
    ],
    anchors={"top": (300, XH), "bottom": (300, 0), "horn": (490, XH), "middle": (300, 275)},
)


def pie(i, quarters):
    w = SIGN[i] * 0.7
    k = 230 * ROUND
    c, y = 300, AXIS
    path = [
        (c, y, "line", False),
        (c, y + 230, "line", False),
        (c + k, y + 230, "offcurve", False),
        (c + 230, y + k, "offcurve", False),
        (c + 230, y, "curve", False),
    ]
    if quarters == 3:
        path += [
            (c + 230, y - k, "offcurve", False),
            (c + k, y - 230, "offcurve", False),
            (c, y - 230, "curve", False),
            (c - k, y - 230, "offcurve", False),
            (c - 230, y - k, "offcurve", False),
            (c - 230, y, "curve", False),
        ]
    return [*ring(c, y, 230, 230, w, w), reverse(path[1:] + path[:1])]


sign_of("◔", lambda i: pie(i, 1))
sign_of("◕", lambda i: pie(i, 3))
for char, points in {
    "◧": [(90, 120), (300, 120), (300, 540), (90, 540)], "◨": [(300, 120), (510, 120), (510, 540), (300, 540)],
    "◩": [(90, 120), (510, 540), (90, 540)], "◪": [(90, 120), (510, 120), (510, 540)],
}.items():  # fmt: skip
    sign_of(char, lambda i, p=points: [*GLYPHS["whiteSquare"][1][i], *shape(p)(i)])
sign_of(
    "◫",
    lambda i: [
        *GLYPHS["whiteSquare"][1][i],
        rect(300 - SIGN[i] * 0.4, 130, 300 + SIGN[i] * 0.4, 530),
    ],
)
sign_of("◊", shape([(300, 20), (490, 330), (300, 640), (110, 330)], True))
sign_of("▪", shape([(190, 220), (410, 220), (410, 440), (190, 440)]))
sign_of("▫", shape([(170, 200), (430, 200), (430, 460), (170, 460)], True))
for solid, hollow, points in (
    ("", "△", [(50, 113), (550, 113), (300, 547)]), ("", "▽", [(550, 547), (50, 547), (300, 113)]),
    ("", "◁", [(520, 80), (520, 580), (80, 330)]), ("", "▷", [(80, 580), (80, 80), (520, 330)]),
    ("▴", "▵", [(130, 183), (470, 183), (300, 477)]), ("▾", "▿", [(470, 477), (130, 477), (300, 183)]),
    ("◂", "◃", [(450, 160), (450, 500), (150, 330)]), ("▸", "▹", [(150, 500), (150, 160), (450, 330)]),
    ("►", "▻", [(70, 520), (70, 140), (530, 330)]), ("◄", "◅", [(530, 140), (530, 520), (70, 330)]),
):  # fmt: skip
    if solid:
        sign_of(solid, shape(points))
    sign_of(hollow, shape(points, True))


def warning(i):
    outer = poly((24, 40), (576, 40), (300, 640))
    k = [0.80, 0.68, 0.60][i]
    inner = [(300 + (x - 300) * k, 240 + (y - 240) * k, kind, s) for x, y, kind, s in outer]
    w = [30, 50, 62][i]
    return [
        outer,
        reverse(inner),
        rect(300 - w / 2, 226, 300 + w / 2, 380),
        ellipse(300, 168, w * 0.6, w * 0.6),
    ]


sign_of("⚠", warning)
sign_of("⚡", shape([(360, 740), (110, 300), (280, 300), (230, -60), (490, 410), (310, 410)]))
for left, right, weight, half, x0, x1 in (
    ("❮", "❯", [70, 110, 150], 250, 190, 420),
    ("❰", "❱", [90, 130, 170], 280, 170, 440),
    ("⟨", "⟩", RAIL, 470, 200, 410),
):
    middle = AXIS if left != "⟨" else sum(FENCE) / 2
    sign_of(left, lambda i, w=weight, h=half, a=x0, b=x1, m=middle: [chevron(i, -1, m, h, w, a, b)])
    sign_of(
        right,
        lambda i, w=weight, h=half, a=x0, b=x1, m=middle: [
            chevron(i, 1, m, h, w, CELL - b, CELL - a)
        ],
    )
for char, name in (("⟵", "leftArrow"), ("⟶", "rightArrow"), ("⟷", "leftRightArrow")):
    sign_of(char, lambda i, n=name: sign(n, 580, SIGN[i] * 0.96))
sign_of("\ufeff", lambda i: [], width=0)


def small_text(i, text, width, middle, low, high):
    """Two small capitals for the line number sign."""
    done = []
    for k, name in enumerate(text):
        z = fit(name, width, [28, 50, 70][i], [28, 48, 62][i], UPPER, middle[k], (high - low) / 740)
        done += move(z, 0, low)
    return done


sign_of(
    "\ue0a1",
    lambda i: [
        *small_text(i, "LN", 210, (160, 440), 330, 760),
        stroke([(300, 270), (300, -30)], SIGN[i] * 0.8),
        stroke([(170, 90), (300, -50), (430, 90)], SIGN[i] * 0.8),
    ],
)
sign_of(
    "\ue0a2",
    lambda i: [
        rect(100, 0, 500, 370),
        ribbon(
            [
                (180, 340),
                (180, 480),
                (180, 590, 230, 640, 300, 640),
                (370, 640, 420, 590, 420, 480),
                (420, 340),
            ],
            SIGN[i] * 0.95,
            SIGN[i] * 0.95,
        ),
    ],
)

for code, draw in {
    "030F": lambda i: [c for x in (-90, 60) for c in move(accent("\u0300", i, -300, 0.7), x)],
    "0325": lambda i: ring(-300, -120, 84, 84, [24, 46, 58][i], [24, 46, 58][i]),
    "0336": lambda i: [rect(-600, 275 - BAR[i] / 2, 0, 275 + BAR[i] / 2)],
    "0338": lambda i: [stroke([(-520, -60), (-80, 620)], BAR[i])],
}.items():
    side = {"030F": {"_top": (-300, XH)}, "0325": {"_bottom": (-300, 0)}}.get(
        code, {"_middle": (-300, 275)}
    )
    add(f"uni{code}comb", code, draw, anchors=side, width=0)

# --- Box drawing, blocks and prompt symbols: they meet across cells and lines ---

LIGHT, HEAVY = [44, 76, 104], [100, 156, 200]
# A little over the edge of the cell, so no hairline shows when a cell is not whole pixels.
OVER = 48
TOP, BOTTOM, EAST, WEST = UP + OVER, DOWN - OVER, CELL + OVER / 2, -OVER / 2
CENTER_Y = (UP + DOWN) / 2


def arms(i, up, right, down, left):
    """Lines from the middle to the edges: 0 none, 1 light, 2 heavy, 3 double."""
    x, y = MIDDLE, CENTER_Y
    lines = [(up, 0, 1), (right, 1, 0), (down, 0, -1), (left, -1, 0)]
    thick = {0: 0, 1: LIGHT[i], 2: HEAVY[i]}
    across = max((thick[k] for k in (left, right)), default=0) / 2
    along = max((thick[k] for k in (up, down)), default=0) / 2
    contours = []
    for kind, dx, dy in lines:
        if not kind:
            continue
        h = thick[kind] / 2
        if dy:
            end = TOP if dy > 0 else BOTTOM
            contours.append(
                rect(x - h, min(end, y - dy * across), x + h, max(end, y - dy * across))
            )
        else:
            end = EAST if dx > 0 else WEST
            contours.append(rect(min(end, x - dx * along), y - h, max(end, x - dx * along), y + h))
    return contours


WORDS = {"UP": 0, "RIGHT": 1, "DOWN": 2, "LEFT": 3}


def box_arms(name):
    """Read the arms from the Unicode name, such as DOWN LIGHT AND RIGHT HEAVY."""
    kinds = {"LIGHT": 1, "HEAVY": 2}
    sides = [0, 0, 0, 0]
    words = (
        name.removeprefix("BOX DRAWINGS ")
        .replace("VERTICAL", "UP DOWN")
        .replace("HORIZONTAL", "LEFT RIGHT")
    )
    first = words.split()[0]
    if first in kinds:  # one weight, before the directions
        for word in words.split()[1:]:
            if word in kinds:
                break
            if word in WORDS:
                sides[WORDS[word]] = kinds[first]
        if sum(w in kinds for w in words.split()) == 1:
            return sides
        sides = [0, 0, 0, 0]
        kind = 0
        for word in words.split():  # LIGHT LEFT AND HEAVY RIGHT
            kind = kinds.get(word, kind)
            if word in WORDS:
                sides[WORDS[word]] = kind
        return sides
    waiting = []
    for word in words.split():  # DOWN LIGHT AND RIGHT HEAVY
        if word in WORDS:
            waiting.append(WORDS[word])
        elif word in kinds:
            for side in waiting:
                sides[side] = kinds[word]
            waiting = []
    return sides


def double(i, name):
    """Double lines, drawn as the outline of the corridor between them."""
    t, d = LIGHT[i] * 0.86, [92, 122, 150][i]
    words = (
        name.removeprefix("BOX DRAWINGS ")
        .replace("VERTICAL", "UP DOWN")
        .replace("HORIZONTAL", "LEFT RIGHT")
    )
    sides = {}
    parts = words.split(" AND ")
    for part in parts:
        kind = 3 if "DOUBLE" in words.split()[0] or "DOUBLE" in part else 1
        if "SINGLE" in part:
            kind = 1
        for word in part.split():
            if word in WORDS:
                sides[word] = kind
    x, y = MIDDLE, CENTER_Y
    xs = [x - d / 2, x + d / 2] if 3 in (sides.get("UP"), sides.get("DOWN")) else [x]
    ys = [y - d / 2, y + d / 2] if 3 in (sides.get("LEFT"), sides.get("RIGHT")) else [y]
    # A single line keeps the thickness it has everywhere else.
    wide = (t if len(xs) == 2 else LIGHT[i]) / 2
    tall = (t if len(ys) == 2 else LIGHT[i]) / 2
    contours = []
    for k, vx in enumerate(xs):
        outer_side = "LEFT" if k == 0 else "RIGHT"
        faces = outer_side in sides if len(xs) == 2 else bool({"LEFT", "RIGHT"} & sides.keys())
        for way, edge, near, far in (("UP", TOP, ys[-1], ys[0]), ("DOWN", BOTTOM, ys[0], ys[-1])):
            if way not in sides:
                continue
            both = {"UP", "DOWN"} <= sides.keys()
            stop = near if faces else (y if both else far)
            if len(xs) == 1 and len(ys) == 2 and not both:
                stop = near if {"LEFT", "RIGHT"} <= sides.keys() else far
            pad = tall if stop != y or len(ys) == 1 else 0
            stop += -pad if way == "UP" else pad
            contours.append(rect(vx - wide, min(edge, stop), vx + wide, max(edge, stop)))
    for k, vy in enumerate(ys):
        outer_side = "DOWN" if k == 0 else "UP"
        faces = outer_side in sides if len(ys) == 2 else bool({"UP", "DOWN"} & sides.keys())
        for way, edge, near, far in (("RIGHT", EAST, xs[-1], xs[0]), ("LEFT", WEST, xs[0], xs[-1])):
            if way not in sides:
                continue
            both = {"LEFT", "RIGHT"} <= sides.keys()
            stop = near if faces else (x if both else far)
            if len(ys) == 1 and len(xs) == 2 and not both:
                stop = near if {"UP", "DOWN"} <= sides.keys() else far
            pad = wide if stop != x or len(xs) == 1 else 0
            stop += -pad if way == "RIGHT" else pad
            contours.append(rect(min(edge, stop), vy - tall, max(edge, stop), vy + tall))
    return contours


def dashes(i, count, heavy, vertical):
    t = (HEAVY if heavy else LIGHT)[i] / 2
    size = (UP - DOWN if vertical else CELL) / count
    gap = size * 0.3
    contours = []
    for n in range(count):
        a, b = n * size + gap / 2, (n + 1) * size - gap / 2
        if vertical:
            contours.append(rect(MIDDLE - t, DOWN + a, MIDDLE + t, DOWN + b))
        else:
            contours.append(rect(a, CENTER_Y - t, b, CENTER_Y + t))
    return contours


def arc(i, dx, dy):
    """A rounded corner whose lines leave towards dx and dy."""
    h, r = LIGHT[i] / 2, 250
    x, y = MIDDLE, CENTER_Y
    ex, ey = (EAST if dx > 0 else WEST), (TOP if dy > 0 else BOTTOM)
    line = Outline().to(x - dx * h, ey).to(x - dx * h, y + dy * r)
    line.turn(x + dx * r, y - dy * h, "y").to(ex, y - dy * h).to(ex, y + dy * h).to(
        x + dx * r, y + dy * h
    )
    line.turn(x + dx * h, y + dy * r, "x").to(x + dx * h, ey)
    contour = line.close()
    return [contour if dx * dy > 0 else reverse(contour)]


def add_box():
    dashed = {"TRIPLE": 3, "QUADRUPLE": 4, "DOUBLE": 2}
    for code in range(0x2500, 0x2580):
        name = unicodedata.name(chr(code))
        words = name.split()
        if "DASH" in words:
            draw = lambda i, w=words: dashes(i, dashed[w[3]], "HEAVY" in w, "VERTICAL" in w)
        elif "ARC" in words:
            draw = lambda i, w=words: arc(i, 1 if "RIGHT" in w else -1, 1 if "UP" in w else -1)
        elif "DIAGONAL" in words:
            rising = [(0, DOWN), (CELL, UP)]
            falling = [(0, UP), (CELL, DOWN)]
            lines = (
                [rising, falling]
                if "CROSS" in words
                else [rising if "UPPER RIGHT TO LOWER LEFT" in name else falling]
            )
            draw = lambda i, lines=lines: [diagonal(p, LIGHT[i]) for p in lines]
        elif "DOUBLE" in words:
            draw = lambda i, n=name: double(i, n)
        else:
            draw = lambda i, n=name: arms(i, *box_arms(n))
        add(f"uni{code:04X}", f"{code:04X}", draw, False)


def diagonal(line, width):
    """Corner to corner, cut flat at the top and bottom of the cell."""
    (x0, y0), (x1, y1) = sorted(line, key=lambda p: p[1])
    half = width / 2 * math.hypot(CELL, UP - DOWN) / (UP - DOWN)
    return poly((x0 + half, y0), (x1 + half, y1), (x1 - half, y1), (x0 - half, y0))


def add_blocks():
    tall = UP - DOWN

    def part(x0, y0, x1, y1):
        left, right = x0 * CELL or WEST, x1 * CELL if x1 < 1 else EAST
        bottom, top = DOWN + y0 * tall if y0 else BOTTOM, DOWN + y1 * tall if y1 < 1 else TOP
        return lambda i: [rect(left, bottom, right, top)]

    blocks = {
        0x2580: part(0, 0.5, 1, 1),
        0x2588: part(0, 0, 1, 1),
        0x2590: part(0.5, 0, 1, 1),
        0x2594: part(0, 0.875, 1, 1),
        0x2595: part(0.875, 0, 1, 1),
    }
    for n in range(1, 8):
        blocks[0x2580 + n] = part(0, 0, 1, n / 8)
        blocks[0x2590 - n] = part(0, 0, n / 8, 1)
    quarters = {
        "UPPER LEFT": (0, 0.5, 0.5, 1),
        "UPPER RIGHT": (0.5, 0.5, 1, 1),
        "LOWER LEFT": (0, 0, 0.5, 0.5),
        "LOWER RIGHT": (0.5, 0, 1, 0.5),
    }
    for code in range(0x2596, 0x25A0):
        name = unicodedata.name(chr(code))
        chosen = [area for key, area in quarters.items() if key in name]
        blocks[code] = lambda i, chosen=chosen: [c for area in chosen for c in part(*area)(i)]
    for code, share in ((0x2591, 0.25), (0x2592, 0.5), (0x2593, 0.75)):

        def shade(i, share=share):
            columns, rows = 4, 9
            w, h = CELL / columns, tall / rows
            k = share**0.5
            return [
                rect((c + 0.5 - k / 2) * w, DOWN + (r + 0.5 - k / 2) * h, (c + 0.5 + k / 2) * w, DOWN + (r + 0.5 + k / 2) * h)
                for r in range(rows) for c in range(columns)
            ]  # fmt: skip

        blocks[code] = shade
    for code, draw in sorted(blocks.items()):
        add(f"uni{code:04X}", f"{code:04X}", draw, False)


def add_prompt():
    y = CENTER_Y

    def line(i, side):
        """A thin prompt arrow, cut flat where the line of text ends."""
        w = LIGHT[i] * 1.25
        points = [(WEST, TOP), (WEST, BOTTOM), (WEST + w, BOTTOM), (CELL, y), (WEST + w, TOP)]
        inner = [(CELL - w, y)]
        contour = poly(points[0], *inner, points[1], *points[2:])
        return contour if side > 0 else reverse([(CELL - px, py, k, s) for px, py, k, s in contour])

    add("uniE0B0", "E0B0", lambda i: [poly((WEST, BOTTOM), (CELL, y), (WEST, TOP))], False)
    add("uniE0B1", "E0B1", lambda i: [line(i, 1)], False)
    add("uniE0B2", "E0B2", lambda i: [poly((EAST, BOTTOM), (EAST, TOP), (0, y))], False)
    add("uniE0B3", "E0B3", lambda i: [line(i, -1)], False)

    def branch(i):
        t = SIGN[i] * 0.9
        bend = Outline().to(420 + t / 2, 480).to(420 - t / 2, 480).to(420 - t / 2, 400)
        bend.turn(300, 270, "y").to(190, 270).to(190, 270 - t).to(300, 270 - t).turn(
            420 + t / 2, 400, "x"
        )
        return [
            rect(190 - t / 2, -60, 190 + t / 2, 760),
            bend.close(),
            poly((420 + 110, 460), (420, 640), (420 - 110, 460)),
        ]

    add("uniE0A0", "E0A0", branch, False)


add_box()
add_blocks()
add_prompt()


def notdef(i):
    t = STEM[i]
    return [rect(90, 0, 510, CAP), reverse(rect(90 + t, t, 510 - t, CAP - t))]


add(".notdef", None, notdef, False)

# --- Code ligatures (calt): each keeps the width of its characters ---

SPELL = {
    "-": "hyphen", "=": "equal", "<": "less", ">": "greater", "|": "bar", "!": "exclam",
    "/": "slash", ":": "colon", "~": "asciitilde", ".": "period", "?": "question", "*": "asterisk",
    "#": "numbersign", "&": "ampersand", "+": "plus", "$": "dollar", "^": "asciicircum",
    "_": "underscore", "@": "at", ";": "semicolon", "(": "parenleft", "[": "bracketleft",
    "]": "bracketright", "{": "braceleft", "}": "braceright",
}  # fmt: skip
# Drawn as one sign: arrows of any length, with their shafts running through.
JOINED = [
    "->",
    "-->",
    "->>",
    "<-",
    "<--",
    "<->",
    "<-<",
    "<<-",
    "-<",
    "-<<",
    ">-",
    ">->",
    ">>-",
    "|->",
    "<-|",
    "-|",
    "|-",
    "||-",
    "=>",
    "==>",
    "=>>",
    "<=>",
    "<==>",
    "<==",
    "<=<",
    "=<<",
    ">=>",
    ">>=",
    "<<=",
    "|=>",
    "<=|",
    "|=",
    "||=",
]
SPECIAL = ["<=", ">=", "==", "===", "!=", "!==", "=/=", "|>", "<|", "||>", "|||>", "<||", "<|||"]
# Only moved closer, so they read as one word.
TIGHT = [
    "--",
    "---",
    "-~",
    "{|",
    "[|",
    "[||]",
    "[<",
    "]#",
    "..",
    "...",
    "..<",
    ".?",
    ".=",
    "::",
    ":::",
    "::=",
    ":?",
    ":?>",
    ":=",
    ":>",
    ":<",
    "=:=",
    "=!=",
    ";;",
    "!!",
    "?.",
    "?:",
    "??",
    "?=",
    "***",
    "**",
    "*>",
    "*/",
    "#(",
    "#{",
    "#[",
    "#:",
    "#!",
    "#?",
    "##",
    "###",
    "####",
    "#=",
    "#_",
    "#_(",
    "/*",
    "/=",
    "/==",
    "/>",
    "//",
    "//=",
    "///",
    "_|_",
    "__",
    "@_",
    "&&",
    "&&&",
    "&=",
    "|}",
    "|]",
    "||",
    "|||",
    "$>",
    "++",
    "+++",
    "+>",
    ">]",
    ">:",
    ">>",
    ">>>",
    "<:",
    "<!--",
    "<*",
    "<*>",
    "<|>",
    "<$",
    "<$>",
    "<#--",
    "<+",
    "<+>",
    "<>",
    "<<",
    "<<<",
    "<~",
    "<~>",
    "<~~",
    "</",
    "</>",
    "~-",
    "~@",
    "~>",
    "~~",
    "~~>",
    "^=",
    "+=",
    "-=",
    "*=",
]


def cell(char, i, run):
    contours = GLYPHS[SPELL[char]][1][i]
    if char == ":" and set(run) - {":", "?"}:  # level with the operator beside it
        _, bottom, _, top = box(contours)
        contours = move(contours, 0, AXIS - (bottom + top) / 2)
    return contours


def tight(run, i):
    """The characters of a run with less than half the space between them."""
    shapes = [move(cell(char, i, run), k * CELL) for k, char in enumerate(run)]
    boxes = [box(shape) for shape in shapes]
    shift, shifts = 0.0, [0.0]
    for (_, _, right, _), (left, _, _, _) in itertools.pairwise(boxes):
        gap = left - right
        shift -= gap - max(min(gap, [58, 48, 40][i]), gap * 0.42)
        shifts.append(shift)
    low, high = boxes[0][0], boxes[-1][2] + shift
    center = (len(run) * CELL - low - high) / 2
    return [c for shape, dx in zip(shapes, shifts) for c in move(shape, dx + center)]


def joined(run, i):
    """Arrows: < points left and > right, a bar stops the shaft, and the shaft joins them all."""
    double = "=" in run
    weight = (RULE if double else SIGN)[i]
    half = [214, 226, 240][i] if double else [176, 184, 196][i]
    back = half * 0.92
    marks, ends = [], []
    shaft = [k for k, char in enumerate(run) if char in "-="]
    first, last = shaft[0], shaft[-1]
    miter = weight / 2 * 2**0.5
    for k, char in enumerate(run):
        x = k * CELL + MIDDLE
        side = {"<": -1, ">": 1}.get(char, 0)
        if side:
            # Heads outside the shaft sit at the end of the sign, doubled ones close together.
            crowd = sum(1 for other in run if other == char)
            pack = 0 if crowd == 1 else [330, 320, 320][i]
            tip = x + side * 236
            if crowd > 1:
                same = [n for n, other in enumerate(run) if other == char]
                together = same == list(range(same[0], same[-1] + 1))
                if together:
                    outer = same[0] if k < first else same[-1]
                    away = abs(k - outer)
                    tip = outer * CELL + MIDDLE + side * 236
                    tip += (away if k < first else -away) * pack
            point = tip - side * miter
            marks.append(
                stroke(
                    [
                        (point - side * back, AXIS + half),
                        (point, AXIS),
                        (point - side * back, AXIS - half),
                    ],
                    weight,
                )
            )
            ends.append((k, side, tip))
        elif char == "|":
            near = 1 if k < first else -1
            gather = [n for n, other in enumerate(run) if other == "|"]
            inner = gather[-1] if near > 0 else gather[0]
            at = inner * CELL + MIDDLE - near * abs(inner - k) * 210
            marks.append(rect(at - weight / 2, AXIS - 300, at + weight / 2, AXIS + 300))
            ends.append((k, 0, at))
    x0, x1 = first * CELL + 70, (last + 1) * CELL - 70
    lines = [GAP[i], -GAP[i]] if double else [0]
    offset = GAP[i] + weight / 2 if double else weight * 0.5
    for k, side, at in ends:
        reach = {0: at}.get(side)
        if reach is None:
            points_out = (side < 0) == (k < first)
            # An arrowhead ends the shaft just inside its point; a tail starts it there.
            reach = at - side * (offset + 4) if points_out else at - side * miter * 0.6
            if double and not points_out:
                reach = at - side * (offset * 0.2 + miter)
        if k < first:
            x0 = min(x0, reach)
        elif k > last:
            x1 = max(x1, reach)
    return [rect(x0, AXIS + y - weight / 2, x1, AXIS + y + weight / 2) for y in lines] + marks


def special(run, i):
    """Signs with a drawing of their own."""
    width = len(run) * CELL
    middle = width / 2
    if run in ("<=", ">="):
        return move(GLYPHS["lessequal" if run == "<=" else "greaterequal"][1][i], CELL / 2)
    if "|" in run:  # triangles, with one bar or more behind
        side = 1 if run[-1] == ">" else -1
        bars = run.count("|")
        w = SIGN[i] * 0.94
        base = middle - side * 170
        body = [stroke([(base, AXIS + 236), (base + side * 420, AXIS), (base, AXIS - 236)], w)]
        body += [
            rect(
                base - side * 200 * n - w / 2, AXIS - 262, base - side * 200 * n + w / 2, AXIS + 262
            )
            for n in range(bars)
        ]
        return body
    three = run in ("===", "!==")
    offsets = [190, 0, -190] if three else [GAP[i], -GAP[i]]
    weight = [34, 70, 100][i] if three else RULE[i]
    lines = [rect(70, AXIS + y - weight / 2, width - 70, AXIS + y + weight / 2) for y in offsets]
    if "!" in run or "/" in run:
        lines.append(stroke([(middle - 130, AXIS - 370), (middle + 130, AXIS + 370)], weight))
    return lines


LIGATURES = {}
for run in dict.fromkeys([*JOINED, *SPECIAL, *TIGHT]):
    build_run = joined if run in JOINED else special if run in SPECIAL else tight
    # Named by the codes of its characters, as short as can be: 139 names count in a web font.
    name = "r" + "".join(f"{ord(c):02X}" for c in run) + ".calt"
    LIGATURES[run] = name
    back_to_start = -(len(run) - 1) * CELL
    add(
        name,
        None,
        lambda i, d=build_run, r=run, dx=back_to_start: move(d(r, i), dx),
        build_run is tight,
    )
add("LIG", None, lambda i: [], False)

# --- Features ---


def swap(pairs):
    return "".join(f"sub {a} by {b};\n" for a, b in pairs)


def ligature_code():
    """The helper lookups, and the feature that calls them with the longest sign first."""
    first_marks = "\n".join(f"  sub {name} by LIG;" for name in SPELL.values())
    helpers = [f"lookup to_blank {{\n{first_marks}\n}} to_blank;"]
    rules = []
    for run, glyph in sorted(LIGATURES.items(), key=lambda item: -len(item[0])):
        *first, last = [SPELL[char] for char in run]
        lookup = "run_" + glyph.removesuffix(".calt")
        helpers.append(f"lookup {lookup}_sign {{\n  sub {last} by {glyph};\n}} {lookup}_sign;")
        marked = " ".join(f"{name}'" for name in (*first, last))
        calls = " ".join(f"{name}' lookup to_blank" for name in first)
        # A longer run of the same characters, such as ===== or //////, stays as typed. One
        # lookup each: an `ignore` must not stop the other signs.
        edges = f"[{' '.join(sorted({SPELL[char] for char in run}))}]"
        rules.append(
            f"lookup {lookup} {{\n  ignore sub {edges} {marked};\n  ignore sub {marked} {edges};\n"
            f"  sub {calls} {last}' lookup {lookup}_sign;\n}} {lookup};"
        )
    return "\n".join(helpers), "\n".join(rules)


def features():
    sups = [(n, n + "superior") for n in SMALL]
    subs = [(n, n + "inferior") for n in SMALL]
    case = [(n.removesuffix(".case"), n) for n in GLYPHS if n.endswith(".case")]
    simple = [(n.removesuffix(".ss01"), n) for n in GLYPHS if n.endswith(".ss01")]
    source = {f.name: f for f in sans.features}
    kept = [copy.deepcopy(source[n]) for n in ("ccmp", "locl", "ordn")]
    new = [
        GSFeature("sups", swap(sups)),
        GSFeature("subs", swap(subs)),
        GSFeature("sinf", swap(subs)),
        GSFeature("case", swap(case)),
        GSFeature("calt", ligature_code()[1]),
        GSFeature("ss01", swap(simple)),
        GSFeature("ss02", swap([("zero", "zero.ss02")])),
    ]
    new[-2].notes = "Name: Single-storey a"
    new[-1].notes = "Name: Zero without a slash"
    for feature in new:
        feature.automatic = False
    return kept + new


# --- Shared parts ---

# Points saved before a part of its own pays for its entry in the font.
WORTH = 60


def shape_key(run, slanted):
    """The same drawing, wherever it stands, in all three masters."""
    key = [slanted]
    for contours in run:
        x0, y0 = contours[0][0][:2]
        key.append(
            tuple(
                tuple((round(x - x0, 1), round(y - y0, 1), k) for x, y, k, _ in c) for c in contours
            )
        )
    return tuple(key)


def runs(drawn):
    count = len(drawn[0])
    for size in range(count, 0, -1):
        for start in range(count - size + 1):
            yield start, size, [contours[start : start + size] for contours in drawn]


def share_parts():
    """Which glyphs can be put together from others: {name: [(part, [offset per master])]}.

    An accented letter is its letter and its marks, a ligature its characters. Shared, they take
    a fifth off the web font.
    """

    def simple(name, codes):
        """Not an accented letter or a ligature, which are made of others themselves."""
        if codes:
            return len(unicodedata.normalize("NFD", chr(int(codes[0], 16)))) == 1
        return not name.endswith(".calt") and (name == "a.ss01" or not name.endswith(".ss01"))

    whole = {}
    for name, (codes, drawn, slanted, _, _) in GLYPHS.items():
        if drawn[0] and simple(name, codes):
            whole.setdefault(shape_key(drawn, slanted), name)
    seen = Counter()
    for name, (_, drawn, slanted, _, _) in GLYPHS.items():
        if 1 < len(drawn[0]) <= 20:
            for _, _, run in runs(drawn):
                seen[shape_key(run, slanted)] += 1
    parts, extra = {}, {}
    for name, (_, drawn, slanted, _, _) in list(GLYPHS.items()):
        count = len(drawn[0])
        own = shape_key(drawn, slanted) if count else None
        if count and whole.get(own, name) != name:
            found = [(0, count, own)]  # the same drawing under another name
        elif 1 < count <= 20:
            found, start = [], 0
            while start < count:
                for size in range(count - start, 0, -1):
                    if size == count:
                        continue
                    key = shape_key([c[start : start + size] for c in drawn], slanted)
                    points = sum(len(c) for c in drawn[0][start : start + size])
                    if key in whole or points * (seen[key] - 1) >= WORTH:
                        found.append((start, size, key))
                        start += size
                        break
                else:
                    if start:  # the letter is shared, its marks are its own
                        rest = shape_key([c[start:] for c in drawn], slanted)
                        found.append((start, count - start, rest))
                    break
        else:
            continue
        pieces = []
        for start, size, key in found:
            run = [contours[start : start + size] for contours in drawn]
            source = whole.get(key) or extra.get(key)
            if not source:
                source = extra[key] = f"_{len(extra) + 1}"
                GLYPHS[source] = ([], run, slanted, {}, CELL)
            origin = GLYPHS[source][1]
            offsets = [
                (a[0][0][0] - b[0][0][0], a[0][0][1] - b[0][0][1]) for a, b in zip(run, origin)
            ]
            pieces.append((source, offsets))
        if pieces:
            parts[name] = pieces
    # One level only: a part is never put together from parts itself.
    used = {source for pieces in parts.values() for source, _ in pieces}
    return {name: pieces for name, pieces in parts.items() if name not in used}


PARTS = share_parts()

# --- Writing the sources ---


def build(italic):
    path = SOURCES / f"VietnamUISans{'-Italic' if italic else ''}.glyphs"
    font = glyphsLib.GSFont(str(path))
    font.familyName = "Vietnam UI Mono"
    font.copyright = font.copyright.replace("Vietnam UI Sans", "Vietnam UI Mono")
    font.glyphs, font.kerning = [], {}
    font.classes, font.features = [], features()
    font.featurePrefixes.append(GSFeaturePrefix("Ligatures", ligature_code()[0]))
    font.customParameters["isFixedPitch"] = True
    font.customParameters["panose"] = [2, 11, 5, 9, 0, 0, 0, 0, 0, 0]
    for master, weight in zip(font.masters, WEIGHTS):
        master.axes = [weight, 100]
        master.ascender, master.capHeight, master.xHeight, master.descender = ASC, CAP, XH, -204
        zones = [(ASC, 10), (CAP, 10), (XH, 10), (0, -10), (-204, -10)]
        master.alignmentZones = [glyphsLib.classes.GSAlignmentZone(p, s) for p, s in zones]
        values = {
            "typoAscender": UP, "typoDescender": DOWN, "typoLineGap": 0, "winAscent": TOP + 2,
            "winDescent": -BOTTOM + 2, "hheaAscender": UP, "hheaDescender": DOWN, "hheaLineGap": 0,
        }  # fmt: skip
        for key, value in values.items():
            master.customParameters[key] = value
    font.masters[2].name = "ExtraBold Italic" if italic else "ExtraBold"
    font.instances = [i for i in font.instances if i.axes[0] <= WEIGHTS[-1]]
    # Glyphs without width first: the rest then share one entry in the table of widths. Related
    # drawings side by side compress better.
    order = sorted(GLYPHS.items(), key=lambda item: (item[0] != ".notdef", item[1][4] != 0))
    for name, (codes, drawn, slanted, anchors, width) in order:
        glyph = GSGlyph(name)
        glyph.unicodes = codes
        font.glyphs.append(glyph)
        if width == 0 and name.endswith("comb") or "comb_" in name:
            glyph.category, glyph.subCategory = "Mark", "Nonspacing"
        for i, (master, contours) in enumerate(zip(font.masters, drawn)):
            layer = GSLayer()
            layer.layerId = layer.associatedMasterId = master.id
            layer.name, layer.width = master.name, width

            def lean(x, y, slope=SLANT if italic and slanted else 0):
                shift = (y - 265) * slope
                return Point(round(x + shift), round(y))

            slope = SLANT if italic and slanted else 0
            for source, offsets in PARTS.get(name, ()):
                dx, dy = offsets[i]
                part = GSComponent(source, (round(dx + dy * slope), round(dy)))
                part.automatic = False
                layer.components.append(part)
            for contour in contours if name not in PARTS else ():
                line = GSPath()
                line.closed = True
                line.nodes = [GSNode(lean(x, y), kind, smooth) for x, y, kind, smooth in contour]
                layer.paths.append(line)
            layer.anchors = [GSAnchor(n, lean(*at)) for n, at in anchors.items()]
            glyph.layers.append(layer)
    target = TARGET / f"VietnamUIMono{'-Italic' if italic else ''}.glyphs"
    with target.open("w") as file:
        glyphsLib.dump(font, file)
    print(f"{target.name}: {len(font.glyphs)} glyphs")


if __name__ == "__main__":
    for italic in (False, True):
        build(italic)
