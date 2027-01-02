"""Draw Vietnam UI Sign into sources/VietnamUISign.glyphs.

uv run scripts/draw_sign.py

Capitals after the blue street signs of Hanoi: narrow, heavy, straight sides, flat marks. Each
letter is drawn from the measures in `Sign`, nothing is traced. The .glyphs file is the output:
change the drawing here, not there. The two masters, the narrow and the wide, run the same code
and so match point by point.
"""

import math
import re
import tomllib
import unicodedata
from datetime import datetime
from itertools import pairwise
from pathlib import Path

from glyphsLib.classes import (
    GSAnchor,
    GSFeature,
    GSFeaturePrefix,
    GSFont,
    GSFontMaster,
    GSGlyph,
    GSInstance,
    GSLayer,
    GSNode,
    GSPath,
)
from shapely.affinity import translate
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parent.parent
TARGET = ROOT / "sources" / "VietnamUISign.glyphs"
CAP = 730  # the Sans has 740, which leaves too little room for two marks in the line
ASCENT, DESCENT = 1000, -265  # the line of the Sans
OVER = 10  # how far round shapes pass the line
CURVE = 0.66  # squarer than a circle (0.5523)
WIDTHS = [(100, "Regular"), (125, "Expanded"), (150, "Wide")]  # Apple takes "Extra" for a weight


# --- Contours ---------------------------------------------------------------------------------
# A corner is (x, y), or (x, y, a, b) to round it: the curve starts a before the corner and ends
# b after it. A contour is a list of (x, y, type, smooth), its start point last.


def path(*corners):
    nodes = []
    count = len(corners)
    for index, corner in enumerate(corners):
        x, y, *cut = corner
        if not cut:
            nodes.append((x, y, "line", False))
            continue
        ends = []
        for (px, py, *_), length in (
            (corners[index - 1], cut[0]),
            (corners[(index + 1) % count], cut[1]),
        ):
            far = math.hypot(px - x, py - y)
            ends.append((x + (px - x) * length / far, y + (py - y) * length / far))
        (ax, ay), (bx, by) = ends
        nodes += [
            (ax, ay, "line", True),
            (ax + (x - ax) * CURVE, ay + (y - ay) * CURVE, "offcurve", False),
            (bx + (x - bx) * CURVE, by + (y - by) * CURVE, "offcurve", False),
            (bx, by, "curve", True),
        ]
    return nodes


def box(x0, y0, x1, y1):
    return path((x0, y0), (x1, y0), (x1, y1), (x0, y1))


def pill(x0, y0, x1, y1, rx, ry=None, corners=(1, 1, 1, 1)):
    """A box with round corners, from the bottom left one counterclockwise."""
    ry = ry or rx
    rx, ry = min(rx, (x1 - x0) * 0.495), min(ry, (y1 - y0) * 0.495)
    spots = [(x0, y0, ry, rx), (x1, y0, rx, ry), (x1, y1, ry, rx), (x0, y1, rx, ry)]
    return path(*(spot if on else spot[:2] for spot, on in zip(spots, corners)))


def area(contour):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(contour, contour[1:] + contour[:1])) / 2


def turned(contour):
    """The other direction, the start point still last."""
    back = contour[::-1]
    out = []
    for index, (x, y, kind, smooth) in enumerate(back):
        if kind != "offcurve":
            kind = "curve" if back[index - 1][2] == "offcurve" else "line"
        out.append((x, y, kind, smooth))
    while out[-1][2] == "offcurve":
        out.append(out.pop(0))
    return out


def solid(contour):
    return contour if area(contour) > 0 else turned(contour)


def hole(contour):
    return contour if area(contour) < 0 else turned(contour)


def move(contours, dx=0.0, dy=0.0):
    return [[(x + dx, y + dy, kind, smooth) for x, y, kind, smooth in c] for c in contours]


def half_turn(contours, width, height):
    """Turned by 180 degrees, as a 6 into a 9."""
    return [[(width - x, height - y, kind, smooth) for x, y, kind, smooth in c] for c in contours]


def mirror(contours, axis):
    """Mirrored left to right; direction is kept."""
    return [turned([(2 * axis - x, y, k, s) for x, y, k, s in c]) for c in contours]


def rotate(contours, degrees, cx, cy):
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return [
        [
            (cx + (x - cx) * c - (y - cy) * s, cy + (x - cx) * s + (y - cy) * c, k, m)
            for x, y, k, m in p
        ]
        for p in contours
    ]


def outline(contours):
    """The filled shape, for measuring."""
    solids, holes = [], []
    for contour in contours:
        points, queue = [], []
        last = contour[-1][:2]
        for x, y, kind, _ in contour:
            if kind == "offcurve":
                queue.append((x, y))
            elif kind == "curve":
                (bx, by), (cx, cy) = queue
                for step in range(1, 13):
                    t = step / 12
                    u = 1 - t
                    points.append(
                        (
                            u**3 * last[0] + 3 * u * u * t * bx + 3 * u * t * t * cx + t**3 * x,
                            u**3 * last[1] + 3 * u * u * t * by + 3 * u * t * t * cy + t**3 * y,
                        )
                    )
                queue, last = [], (x, y)
            else:
                points.append((x, y))
                last = (x, y)
        (solids if area(contour) > 0 else holes).append(Polygon(points).buffer(0))
    # A hole empties only the contour around it, not a stroke laid across it.
    shapes = []
    for shape in solids:
        for gap in holes:
            if shape.buffer(1).contains(gap):
                shape = shape.difference(gap)
        shapes.append(shape)
    return unary_union(shapes)


# --- Letters ----------------------------------------------------------------------------------


class Sign:
    """One master. Every letter returns its contours and its width, side space not included."""

    def __init__(self, wide: bool):
        self.wide = wide
        self.scale = 1.5 if wide else 1.0
        self.stem = 158 if wide else 148
        self.bar = 124 if wide else 117
        self.width = 400 * self.scale  # of H
        self.gap = 45 if not wide else 54  # beside a straight stem
        self.pull = 0.6 if not wide else 0.8  # how much of a wide gap kerning closes

    # Parts

    def outer(self, width):
        return width * 0.47, width * (0.5 if not self.wide else 0.352)

    def inner(self, width):
        room = width - 2 * self.stem
        return room * 0.49, room * (0.62 if not self.wide else 0.5)

    def diagonal(self, width, stroke, tip):
        """Height where the inside of a V (or an A upside down) meets, and how far it leans."""
        lean = (width - tip) / 2 / CAP
        return CAP * (1 - (width / 2 - stroke) / (width / 2 - tip / 2)), lean

    def open_ring(self, width, cut_top, cut_low, low=-OVER, high=CAP + OVER):
        """A C: the corners from the upper end round to the lower one."""
        st, bar = self.stem, self.bar
        (rx, ry), (ix, iy) = self.outer(width), self.inner(width)
        return path(
            (width, cut_top), (width, high, ry, rx), (0, high, rx, ry), (0, low, ry, rx),
            (width, low, rx, ry), (width, cut_low), (width - st, cut_low),
            (width - st, low + bar, iy, ix), (st, low + bar, ix, iy), (st, high - bar, iy, ix),
            (width - st, high - bar, ix, iy), (width - st, cut_top),
        )  # fmt: skip

    def ring(self, width, low=-OVER, high=CAP + OVER):
        st, bar = self.stem, self.bar
        return [
            solid(pill(0, low, width, high, *self.outer(width))),
            hole(pill(st, low + bar, width - st, high - bar, *self.inner(width))),
        ]

    # Straight and diagonal letters

    def H(self):
        w, st, bar = self.width, self.stem, self.bar
        return [box(0, 0, st, CAP), box(w - st, 0, w, CAP), box(20, 312, w - 20, 312 + bar)], w

    def I(self):
        return [box(0, 0, self.stem, CAP)], self.stem

    def L(self):
        w, st = self.width * 0.75, self.stem
        return [path((0, 0), (w, 0), (w, self.bar), (st, self.bar), (st, CAP), (0, CAP))], w

    def E(self):
        w, st, bar = self.width * 0.78, self.stem, self.bar
        return [
            box(0, 0, st, CAP), box(20, 0, w, bar), box(20, CAP - bar, w, CAP),
            box(20, 312, w - 14, 312 + bar),
        ], w  # fmt: skip

    def F(self):
        w, st, bar = self.width * 0.76, self.stem, self.bar
        return [box(0, 0, st, CAP), box(20, CAP - bar, w, CAP), box(20, 290, w - 14, 290 + bar)], w

    def T(self):
        w, st = self.width * 0.91, self.stem
        return [box((w - st) / 2, 0, (w + st) / 2, CAP - 20), box(0, CAP - self.bar, w, CAP)], w

    def N(self):
        w, st = self.width + 8, self.stem * 0.93
        k = self.stem * (0.97 if not self.wide else 1.12)
        slant = path((0, CAP), (k, CAP), (w, 0), (w - k, 0))
        return [box(0, 0, st, CAP), box(w - st, 0, w, CAP), solid(slant)], w

    def M(self):
        st, k = self.stem * 0.92, self.stem * (0.98 if not self.wide else 1.1)
        w = self.width * 1.0 + (128 if not self.wide else 130)
        foot, m = self.stem * 0.40, w / 2
        left = solid(path((0, CAP), (k, CAP), (m + foot, 0), (m - foot, 0)))
        return [box(0, 0, st, CAP), box(w - st, 0, w, CAP), left, *mirror([left], m)], w

    def V(self):
        w, k = self.width + 34 * self.scale, self.stem * 1.05
        tip = self.stem * 1.2
        inside, _ = self.diagonal(w, k, tip)
        m = w / 2
        return [
            path(
                (m - tip / 2, 0),
                (m + tip / 2, 0),
                (w, CAP),
                (w - k, CAP),
                (m, inside),
                (k, CAP),
                (0, CAP),
            )
        ], w

    def A(self):
        w, k = self.width + 38 * self.scale, self.stem * 1.02
        tip, m = self.stem * 1.2, w / 2
        _, lean = self.diagonal(w, k, tip)
        low, high = 124, 124 + self.bar * 0.9
        peak = CAP - (168 if not self.wide else 190)
        shape = path(
            (0, 0), (k, 0), (k + low * lean, low), (w - k - low * lean, low), (w - k, 0), (w, 0),
            (m + tip / 2, CAP), (m - tip / 2, CAP),
        )  # fmt: skip
        x = k + high * lean
        flat = 10 if not self.wide else 12
        return [
            solid(shape),
            hole(path((x, high), (w - x, high), (m + flat, peak), (m - flat, peak))),
        ], w

    def W(self):
        w, k = self.width * 1.62, self.stem * (0.94 if not self.wide else 0.98)
        tip, half = self.stem * 1.02, self.width * 1.62 / 2 + self.stem * 0.40
        inside, _ = self.diagonal(half, k, tip)
        m = half / 2
        left = path(
            (m - tip / 2, 0),
            (m + tip / 2, 0),
            (half, CAP),
            (half - k, CAP),
            (m, inside),
            (k, CAP),
            (0, CAP),
        )
        return [left, *mirror([left], w / 2)], w

    def X(self):
        w, k = self.width + 26 * self.scale, self.stem * (1.08 if not self.wide else 1.18)
        stroke = solid(path((0, 0), (k, 0), (w - 8, CAP), (w - 8 - k, CAP)))
        return [stroke, *mirror([stroke], w / 2)], w

    def Y(self):
        w, st, k = self.width + 30 * self.scale, self.stem, self.stem * 1.06
        m = w / 2
        drop = 275
        lean = (m - st / 2) / (CAP - drop)
        inside = CAP - (m - k) / lean
        return [
            path((m - st / 2, 0), (m + st / 2, 0), (m + st / 2, drop), (w, CAP), (w - k, CAP), (m, inside),
                 (k, CAP), (0, CAP), (m - st / 2, drop))
        ], w  # fmt: skip

    def Z(self):
        w, bar, k = self.width * 0.88, self.bar, self.stem * (1.08 if not self.wide else 1.3)
        return [
            path((0, 0), (w, 0), (w, bar), (k, bar), (w, CAP - bar), (w, CAP), (8, CAP), (8, CAP - bar),
                 (w - k, CAP - bar), (0, bar))
        ], w  # fmt: skip

    def K(self):
        w, st, k = (
            self.width + 22 * self.scale,
            self.stem,
            self.stem * (1.08 if not self.wide else 1.22),
        )
        arm = path((st - 20, 262), (st - 20, 262 + 205), (w - 10 - k, CAP), (w - 10, CAP))
        # The leg starts on the middle line of the arm.
        along = 0.30
        x = st - 20 + (w - 10 - k / 2 - st + 20) * along
        y = 365 + (CAP - 365) * along
        leg = path((w - k, 0), (w, 0), (x + k * 0.36, y), (x - k * 0.40, y))
        return [box(0, 0, st, CAP), solid(arm), solid(leg)], w

    # Round letters

    def O(self):
        return self.ring(self.width), self.width

    def Q(self):
        w, st = self.width, self.stem
        tail = path(
            (w * 0.50, 50), (w * 0.50 + st * 0.9, 50), (w + 14, -112), (w + 14 - st * 0.95, -112)
        )
        return [*self.ring(w), solid(tail)], w

    def C(self):
        w = self.width - 6
        return [solid(self.open_ring(w, 468, 270))], w

    def G(self):
        w, st, bar = self.width, self.stem, self.bar
        (rx, ry), (ix, iy) = self.outer(w), self.inner(w)
        low, high = -OVER, CAP + OVER
        shelf, lip = 402, w * 0.52
        return [
            solid(path(
                (w, 482), (w, high, ry, rx), (0, high, rx, ry), (0, low, ry, rx), (w, low, rx, ry),
                (w, shelf), (lip, shelf), (lip, shelf - bar * 0.88), (w - st, shelf - bar * 0.88),
                (w - st, low + bar, min(iy, 110), ix), (st, low + bar, ix, iy), (st, high - bar, iy, ix),
                (w - st, high - bar, ix, min(iy, 126)), (w - st, 482),
            ))
        ], w  # fmt: skip

    def U(self):
        w, st, low = self.width, self.stem, -OVER
        (rx, ry), (ix, iy) = self.outer(w), self.inner(w)
        return [
            path((0, CAP), (0, low, ry, rx), (w, low, rx, ry), (w, CAP), (w - st, CAP),
                 (w - st, low + self.bar, iy, ix), (st, low + self.bar, ix, iy), (st, CAP))
        ], w  # fmt: skip

    def J(self):
        w, st, low = self.width * 0.9, self.stem, -OVER
        (rx, ry), (ix, iy) = self.outer(w), self.inner(w)
        return [
            path((0, 232), (0, low, ry, rx), (w, low, rx, ry), (w, CAP), (w - st, CAP),
                 (w - st, low + self.bar, iy, ix), (st, low + self.bar, ix, min(iy, 90)), (st, 232))
        ], w  # fmt: skip

    def D(self):
        w, st, bar = self.width, self.stem, self.bar
        (rx, ry), (ix, iy) = self.outer(w), self.inner(w)
        right = (0, 1, 1, 0)
        return [
            pill(0, 0, w, CAP, rx, ry, right),
            hole(pill(st, bar, w - st, CAP - bar, ix * 1.1, iy, right)),
        ], w

    def bowl(self, w, low, left=0):
        """The upper half of P and R."""
        st, bar = self.stem, self.bar * 0.97
        rx, _ = self.outer(w)
        ix, _ = self.inner(w)
        right = (0, 1, 1, 0)
        return [
            pill(left, low, w, CAP, rx, 200, right),
            hole(
                pill(st, low + bar, w - st, CAP - bar, ix * 1.1, 72 if not self.wide else 86, right)
            ),
        ]

    def P(self):
        w = self.width - 12
        return [box(0, 0, self.stem, CAP), *self.bowl(w, 264)], w

    def R(self):
        w, st, k = self.width, self.stem, self.stem * 1.03
        leg = path((w + 10 - k, 0), (w + 10, 0), (w * 0.44 + k, 340), (w * 0.44, 340))
        return [box(0, 0, st, CAP), *self.bowl(w - 8, 290), solid(leg)], w + 10

    def stack(self, w, corners, small=12, mid=378):
        """B and 8: two bowls, one on the other."""
        st, bar = self.stem, self.bar * 0.93
        rx, _ = self.outer(w)
        ix, _ = self.inner(w)
        over = OVER if corners[0] else 0
        left = small if corners[0] else 0
        tall = 0.40
        grow = 1 if corners[0] else 1.1
        return [
            pill(0, -over, w, mid + 34, rx, w * tall if not self.wide else 205, corners),
            pill(
                left,
                mid - 34,
                w - small,
                CAP + over,
                rx * 0.97,
                w * tall if not self.wide else 200,
                corners,
            ),
            hole(pill(st, bar - over, w - st, mid - bar / 2, ix * grow, 74, corners)),
            hole(
                pill(
                    st + left * 0.5,
                    mid + bar / 2,
                    w - st - small * 0.5,
                    CAP + over - bar,
                    ix * grow,
                    70,
                    corners,
                )
            ),
        ]

    def B(self):
        w = self.width
        return self.stack(w, (0, 1, 1, 0)), w

    def S(self, w=None):
        w, st, bar = w or self.width - 4, self.stem, self.bar
        (rx, ry), (ix, iy) = self.outer(w), self.inner(w)
        low, high, mid = -OVER, CAP + OVER, CAP / 2
        slope = 0.50 if not self.wide else 0.20
        thick = self.bar * (1.42 if not self.wide else 1.10)
        a = mid + slope * w / 2 - thick / 2
        b = a - slope * (w - st)
        c, d = CAP - b, CAP - a
        turn, flow = (135, 150) if not self.wide else (150, 190)
        small, run = (62, 84) if not self.wide else (62, 130)
        return [
            solid(path(
                (w, 508), (w, high, ry, rx), (0, high, rx, ry), (0, a, turn, flow), (w - st, b, run, small),
                (w - st, low + bar, min(iy, 62), ix), (st, low + bar, ix, min(iy, 74)), (st, CAP - 508),
                (0, CAP - 508), (0, low, ry, rx), (w, low, rx, ry), (w, d, turn, flow), (st, c, run, small),
                (st, high - bar, min(iy, 62), ix), (w - st, high - bar, ix, min(iy, 74)), (w - st, 508),
            ))
        ], w  # fmt: skip

    # Figures, all of one width except 1

    @property
    def figure(self):
        return self.width - 10

    def zero(self):
        return self.ring(self.figure), self.figure

    def one(self):
        st = self.stem
        w = st + 92 * (1.0 if not self.wide else 1.25)
        return [
            path((w - st, 0), (w, 0), (w, CAP), (w - st * 0.86, CAP), (0, CAP - 92), (0, CAP - 92 - 128),
                 (w - st, CAP - 138))
        ], w  # fmt: skip

    def two(self):
        w, st, bar, high = self.figure, self.stem, self.bar, CAP + OVER
        (rx, ry), (ix, iy) = self.outer(w), self.inner(w)
        knee = 455 if not self.wide else 430
        return [
            solid(path(
                (0, 0), (w, 0), (w, bar), (st * 1.12, bar), (w, knee, 210, 90), (w, high, ry * 0.9, rx),
                (0, high, rx, ry), (0, 490), (st, 490), (st, high - bar, min(iy, 74), ix),
                (w - st, high - bar, ix, min(iy, 62)), (w - st, knee - 10, 50, 120), (0, bar * 1.08),
            ))
        ], w  # fmt: skip

    def three(self):
        w, st, bar, mid = self.figure, self.stem, self.bar * 0.95, 380
        rx, _ = self.outer(w)
        ix, _ = self.inner(w)
        low, high, stub = -OVER, CAP + OVER, w * 0.30
        r = 176 if not self.wide else 200
        bottom = path(
            (0, 226), (0, low, r, rx), (w, low, rx, r), (w, mid + 36, r, rx), (stub, mid + 36),
            (stub, mid - bar / 2), (w - st, mid - bar / 2, ix, 72), (w - st, low + bar, 72, ix),
            (st, low + bar, ix, 72), (st, 226),
        )  # fmt: skip
        s = w - 10
        ix, r = min(ix, (s - 2 * st) * 0.49), min(r, (high - mid + 36) * 0.49)
        top = path(
            (4, 512), (4, high, r, rx * 0.97), (s, high, rx * 0.97, r), (s, mid - 36, r, rx * 0.97),
            (stub, mid - 36), (stub, mid + bar / 2), (s - st + 4, mid + bar / 2, ix, 68),
            (s - st + 4, high - bar, 68, ix), (st + 4, high - bar, ix, 68), (st + 4, 512),
        )  # fmt: skip
        return [solid(bottom), solid(top)], w

    def four(self):
        w, st, bar = self.figure + 14, self.stem, self.bar * 0.95
        post, base = w - 34 - st, 138
        k, top = st * 1.02, post - st * 0.30
        peak = base + bar + (post - k) * (CAP - base - bar) / top
        return [
            box(post, 0, post + st, CAP), box(0, base, w, base + bar),
            solid(path((0, base), (post + 30, base), (post + 30, CAP), (top, CAP), (0, base + bar))),
            hole(path((k, base + bar), (post, base + bar), (post, peak))),
        ], w  # fmt: skip

    def five(self):
        w, st, bar = self.figure, self.stem, self.bar
        rx, ry = self.outer(w)
        ix, _ = self.inner(w)
        low, top = -OVER, 478
        return [
            solid(path(
                (w - 16, CAP), (10, CAP), (10, 300), (st, 300), (st, top - bar, 40, ix),
                (w - st, top - bar, ix, 74), (w - st, low + bar, 74, ix), (st, low + bar, ix, 74), (st, 226),
                (0, 226), (0, low, ry * 0.94, rx), (w, low, rx, ry), (w, top, ry * 0.94, rx * 0.86),
                (10 + st * 0.92, top), (10 + st * 0.92, CAP - bar), (w - 16, CAP - bar),
            ))
        ], w  # fmt: skip

    def six(self):
        w, st, bar = self.figure, self.stem, self.bar
        (rx, ry), (ix, iy) = self.outer(w), self.inner(w)
        low, high, top = -OVER, CAP + OVER, 462
        return [
            solid(path(
                (w, 528), (w, high, ry, rx), (0, high, rx, ry), (0, low, ry, rx), (w, low, rx, ry),
                (w, top, ry * 0.94, rx), (st, top), (st, high - bar, min(iy, 74), ix),
                (w - st, high - bar, ix, min(iy, 74)), (w - st, 528),
            )),
            hole(pill(st, low + bar, w - st, top - bar * 0.95, ix, min(iy, 92))),
        ], w  # fmt: skip

    def seven(self):
        w, bar, k = self.width * 0.9, self.bar, self.stem * 1.05
        foot = w * 0.20
        return [
            solid(path((foot, 0), (foot + k, 0), (w, CAP - bar * 1.05), (w, CAP), (0, CAP), (0, CAP - bar),
                       (w - k * 1.03, CAP - bar)))
        ], w  # fmt: skip

    def eight(self):
        return self.stack(self.figure, (1, 1, 1, 1)), self.figure

    def nine(self):
        contours, w = self.six()
        return half_turn(contours, w, CAP), w

    # Marks. Each sits with its lowest point at 0 and its middle at 0.

    @property
    def spread(self):
        return 1.0 if not self.wide else 1.22

    def acute(self):
        s = self.spread
        return [path((-75 * s, 0), (11 * s, 0), (80 * s, 118), (-38 * s, 118))]

    def grave(self):
        return mirror(self.acute(), 0)

    def circumflex(self):
        s, w, high, tip = self.spread, 122, 104, 47
        return [
            path(
                (-w * s, 0),
                (-28 * s, 0),
                (0, 46),
                (28 * s, 0),
                (w * s, 0),
                (tip * s, high),
                (-tip * s, high),
            )
        ]

    def caron(self):
        return [turned([(x, 104 - y, k, m) for x, y, k, m in c]) for c in self.circumflex()]

    def breve(self):
        w, t, high = 112 * self.spread, 54 * self.spread, 76
        return [
            path((-w, high), (-w, 0, 66, w * 0.9), (w, 0, w * 0.9, 66), (w, high), (w - t, high),
                 (w - t, 44, 26, (w - t) * 0.9), (t - w, 44, (w - t) * 0.9, 26), (t - w, high))
        ]  # fmt: skip

    def tilde(self):
        """One band with two bends, its ends cut upright."""
        w, t = 114 * self.spread, 60
        bend, pull = w * 0.50, w * 0.24
        points = [(-w, 2), (-bend, 34), (bend, 0), (w, 32)]
        flow = []
        for (ax, ay), (bx, by) in pairwise(points):
            out = pull * (0.4 if ax == -w else 1.3)
            back = pull * (0.4 if bx == w else 1.3)
            lift = 20 if ax == -w else 0
            sink = 20 if bx == w else 0
            flow.append(((ax + out, ay + lift), (bx - back, by - sink), (bx, by)))
        low = [(-w, 2, "line", False)]
        for a, b, c in flow:
            low += [(*a, "offcurve", False), (*b, "offcurve", False), (*c, "curve", c[0] != w)]
        high = [
            (x, y + t, "line", False) if k == "line" else (x, y + t, k, m)
            for x, y, k, m in turned(low)
        ]
        high[0] = (w, 32 + t, "line", False)
        return [solid(low + high[:-1] + [(-w, 2 + t, "curve", False)])]

    def hook(self):
        """The hook above, as in Ả: a small question mark, open to the left."""
        s, high, t = self.spread, 132, 46
        w, side = 80 * s, 50 * s
        return [
            solid(path(
                (-w, high - t), (-w, high), (w, high, 40 * s, 40), (w, 0, 40, 40 * s), (-24 * s, 0), (-24 * s, t),
                (w - side, t, 6, 6), (w - side, high - t, 6, 6),
            ))
        ]  # fmt: skip

    def dot(self):
        w = 64 * (1.0 if not self.wide else 1.15)
        return [pill(-w, 0, w, 122, 30)]

    def dot_above(self):
        half = 54 * self.spread
        return [pill(-half, 0, half, 108, 28)]

    def dieresis(self):
        half, gap = 50 * self.spread, 72 * self.spread
        one = pill(-half, 0, half, 104, 26)
        return [*move([one], -gap), *move([one], gap)]

    def ring_above(self):
        w = 72 * self.spread
        return [
            solid(pill(-w, 0, w, 130, w * 0.97, 63)), hole(pill(-w + 44 * self.spread, 40, w - 44 * self.spread, 90, 26 * self.spread, 24)),
        ]  # fmt: skip

    def macron(self):
        w = 104 * self.spread
        return [box(-w, 0, w, 66)]

    def double_acute(self):
        s = self.spread
        one = [[(x * 0.78, y, k, m) for x, y, k, m in c] for c in self.acute()]
        return [*move(one, -64 * s), *move(one, 64 * s)]

    def comma_below(self):
        """Its top at 0."""
        s = self.spread
        return [solid(path((-34 * s, 0), (48 * s, 0), (8 * s, -132), (-58 * s, -132)))]

    def cedilla(self):
        """A slanted bar that starts inside the letter."""
        s = self.spread
        return [solid(path((-26 * s, 20), (66 * s, 20), (22 * s, -150), (-74 * s, -150)))]

    def ogonek(self):
        """A hook to the right, its top from 0 to `reach` inside the foot of the letter."""
        s = self.spread
        return [
            solid(path(
                (0, 10), (84 * s, 10), (52 * s, -96), (104 * s, -96), (104 * s, -170),
                (-44 * s, -170, 40 * s, 56),
            ))
        ]  # fmt: skip

    def horn(self, right, round_letter):
        """Joined to the upper right of O and U."""
        s = 1.0 if not self.wide else 1.2
        reach, rise, t = 84 * s, 58, 66 * s
        low = CAP - 128 if round_letter else CAP - 92
        high = low + (97 if round_letter else 92)
        start = right - self.stem * 0.6
        return solid(path(
            (start, low), (right + reach, low, 78, 84), (right + reach, CAP + rise), (right + reach - t, CAP + rise),
            (right + reach - t, high), (start, high),
        ))  # fmt: skip


# --- Accented letters -------------------------------------------------------------------------

ABOVE = {
    "\u0301": "acute", "\u0300": "grave", "\u0302": "circumflex", "\u0306": "breve",
    "\u0303": "tilde", "\u0309": "hook", "\u0308": "dieresis", "\u030a": "ring_above", "\u030c": "caron",
    "\u0307": "dot_above", "\u0304": "macron", "\u030b": "double_acute",
}  # fmt: skip
BELOW = {"\u0326": "comma_below", "\u0327": "cedilla", "\u0328": "ogonek"}
HATS = {
    "\u0302": 104,
    "\u0306": 76,
    "\u0308": 104,
}  # marks that carry a second one, and their height
CLEAR = 32  # between a letter and its mark
NEST = 28  # between two marks


def accented(sign: Sign, letter: str):
    """Contours and width of a letter with marks; the letter keeps its own width."""
    base, *marks = unicodedata.normalize("NFD", letter)
    contours, width = getattr(sign, base)()
    contours = list(contours)
    middle = width / 2
    if base in "EFLR":
        middle = width * 0.5 + 4
    if base == "L" and marks != ["\u0327"]:
        middle = sign.stem / 2 + 30 * sign.spread  # over the stem: the foot carries no mark
    advance = width
    if "\u031b" in marks:
        marks.remove("\u031b")
        contours.append(sign.horn(width, base == "O"))
        advance += 58 * (1.0 if not sign.wide else 1.2)
    if "\u0323" in marks:
        marks.remove("\u0323")
        under = OVER if base in "OU" else 0
        contours += move(sign.dot(), middle, -44 - 122 - under)
    if "\u0328" in marks:
        marks.remove("\u0328")
        foot = sign.stem * 1.02 if base == "A" else sign.stem
        reach = 84 * sign.spread
        start = {"A": width - foot + (foot - reach) / 2, "E": width - reach - 12, "U": width * 0.58}
        contours += move(
            sign.ogonek(), start.get(base, middle - reach / 2), -OVER if base == "U" else 0
        )
    if "\u0327" in marks:
        marks.remove("\u0327")
        if base in "CS":
            contours += move(sign.cedilla(), middle)
        else:  # Latvian and Romanian write a comma
            contours += move(sign.comma_below(), middle, -44)
    if "\u0326" in marks:
        marks.remove("\u0326")
        contours += move(sign.comma_below(), middle, -44 - (OVER if base == "S" else 0))
    top = CAP + CLEAR + (6 if base in "OCGQ" else 0)
    stacked = len(marks) == 2
    hat = next((m for m in marks if m in HATS), None) if stacked else None
    tone = next((m for m in marks if m != hat), None)
    if hat:
        contours += move(getattr(sign, ABOVE[hat])(), middle, top)
    if tone:
        shape, x, y = getattr(sign, ABOVE[tone])(), middle, top
        if hat == "\u0302" and tone in "\u0301\u0300\u0309":
            # Beside the tip of the circumflex, which stays over the middle of the letter.
            side = -1 if tone == "\u0300" else 1
            shift = 160 if tone != "\u0309" else 132
            x, y = middle + side * shift * sign.spread, top + (84 if tone != "\u0309" else 58)
        elif hat == "\u0308":
            y = top + HATS[hat] + NEST - 12  # Pinyin: closer, to stay in the line
        elif hat:
            y = top + HATS[hat] + NEST
        contours += move(shape, x, y)
    return contours, advance


def d_bar(sign: Sign):
    contours, w = sign.D()
    return [*contours, box(-46 * sign.spread, 318, sign.stem + 62 * sign.spread, 318 + 92)], w


def l_slash(sign: Sign):
    contours, w = sign.L()
    st, s = sign.stem, sign.spread
    stroke = path(
        (-52 * s, 236), (st + 84 * s, 236 + 170), (st + 84 * s, 236 + 278), (-52 * s, 236 + 108)
    )
    return [*contours, solid(stroke)], w


def l_caron(sign: Sign):
    """Slovak Ľ: the caron of a tall letter is a tick beside it."""
    contours, w = sign.L()
    x, s = sign.stem + 34 * sign.spread, sign.spread
    tick = path((x + 20 * s, CAP - 236), (x + 84 * s, CAP - 236), (x + 110 * s, CAP), (x, CAP))
    return [*contours, solid(tick)], w


def built(sign: Sign) -> dict:
    """{letter: (contours, width, letter whose left side it has, and right side)}"""
    st, s = sign.stem, sign.spread
    o, w = sign.O()
    e, e_width = sign.E()
    c, c_width = sign.C()
    ess, ess_width = sign.S()
    slash = solid(
        path((-16 * s, -46), (66 * s, -46), (w + 16 * s, CAP + 46), (w - 66 * s, CAP + 46))
    )
    tail = path((-26 * s, 20), (66 * s, 20), (22 * s, -150), (-74 * s, -150))
    # The left stroke of an A leaning on an E.
    reach = (sign.width + 38 * sign.scale) * 0.68
    lean = path((0, 0), (st * 1.02, 0), (reach + st * 0.8, CAP), (reach - st * 0.35, CAP))
    a = [
        solid(lean),
        box(st * 0.9, 124, reach + 20, 124 + sign.bar * 0.9),
        box(reach - st * 0.3, CAP - sign.bar, reach + 20, CAP),
    ]
    bowl_width = sign.width - 12
    bowl = [[(x, y - 132, k, m) for x, y, k, m in part] for part in sign.bowl(bowl_width, 264)]
    gap = 2 * side_space(sign, "S")[0]
    flat = [  # the O of Œ, level with the E
        solid(pill(0, 0, w, CAP, *sign.outer(w), (1, 0, 0, 1))),
        hole(pill(st, sign.bar, w - st, CAP - sign.bar, *sign.inner(w))),
    ]
    return {
        "Ø": ([*o, slash], w, "O", "O"),
        "Œ": ([*flat, *move(e, w - st * 0.95)], w - st * 0.95 + e_width, "O", "E"),
        "Æ": ([*a, *move(e, reach)], reach + e_width, "A", "E"),
        "Ç": ([*c, *move([solid(tail)], c_width / 2)], c_width, "C", "C"),
        "Þ": ([box(0, 0, st, CAP), *bowl], bowl_width, "P", "P"),
        "ẞ": ([*ess, *move(ess, ess_width + gap)], 2 * ess_width + gap, "S", "S"),
    }


# --- Punctuation and signs --------------------------------------------------------------------


def signs(sign: Sign) -> dict:
    """{character: (contours, width, side space)}"""
    st, bar, s = sign.stem, sign.bar, sign.spread
    thin = bar * 0.86  # strokes of signs
    dot = 142 if not sign.wide else 154
    gap = sign.gap
    out = {}

    def add(chars, contours, width, side=gap):
        out[chars] = (contours, width, side)

    point = pill(0, 0, dot, dot - 4, 24)
    comma = path(
        (0, dot - 4, 24, 24),
        (0, 0, 24, 24),
        (dot * 0.42, 0),
        (dot * 0.10, -106),
        (dot * 0.56, -106),
        (dot, 10),
        (dot, dot - 4, 24, 24),
    )
    add(".", [point], dot)
    add(",", [solid(comma)], dot)
    add(":", [point, *move([point], 0, 372)], dot)
    add(";", [solid(comma), *move([point], 0, 372)], dot)
    add("…", [c for i in range(3) for c in move([point], i * (dot + 62))], 3 * dot + 124)
    add("·•", move([pill(0, 0, dot * 1.1, dot * 1.1, 42)], 0, CAP / 2 - dot * 0.55), dot * 1.1)
    bang = path((dot * 0.17, 218), (dot * 0.83, 218), (dot + 8, CAP), (-8, CAP))
    add("!", [point, solid(bang)], dot)

    w = sign.width * 0.94
    (rx, ry), (ix, iy) = sign.outer(w), sign.inner(w)
    high, neck = CAP + OVER, w * 0.5 - st * 0.5
    question = path(
        (0, 500), (0, high, ry, rx), (w, high, rx, ry), (w, 330, ry * 0.9, rx * 0.5), (neck + st * 0.96, 330),
        (neck + st * 0.96, 218), (neck, 218), (neck, 330 + bar), (w - st, 330 + bar, ix, 58),
        (w - st, high - bar, min(iy, 62), ix), (st, high - bar, ix, min(iy, 74)), (st, 500),
    )  # fmt: skip
    add("?", [solid(question), *move([point], neck + st * 0.48 - dot / 2)], w, 22)

    for chars, width in (("-\u2010\u2011\u00ad", 190 * s), ("–", 330 * s), ("—\u2015", 560 * s)):
        add(chars, [box(0, 306, width, 306 + 104)], width, 26)
    add("_", [box(0, -150, 400 * s, -150 + 80)], 400 * s, 0)

    # Brackets
    w = 214 * s
    curve = path(
        (w, CAP + 40), (0, CAP + 40, w * 0.72, 220), (0, -110, 220, w * 0.72), (w, -110), (w, -110 + 88, ),
        (st * 0.94, -110 + 88, w * 0.30, 170), (st * 0.94, CAP + 40 - 88, 170, w * 0.30), (w, CAP + 40 - 88),
    )  # fmt: skip
    square = path(
        (0, -110),
        (w, -110),
        (w, -18),
        (st * 0.9, -18),
        (st * 0.9, CAP - 52),
        (w, CAP - 52),
        (w, CAP + 40),
        (0, CAP + 40),
    )
    b = w + 26
    hang, mid = b * 0.26, 318
    arm = hang + st * 0.84
    curly = path(
        (b, -110), (b, -22), (arm, -22, 40, 50), (arm, CAP - 48, 50, 40), (b, CAP - 48), (b, CAP + 40), (hang, CAP + 40, 90, 110),
        (hang, mid + 46, 60, 50), (0, mid + 46), (0, mid - 46), (hang, mid - 46, 50, 60), (hang, -110, 110, 90),
    )  # fmt: skip
    for left, right, shape, width in (
        ("(", ")", curve, w),
        ("[", "]", square, w),
        ("{", "}", curly, b),
    ):
        shape = solid(shape)
        add(left, [shape], width, 28)
        add(right, mirror([shape], width / 2), width, 28)
    lean = 250 * s
    slash = solid(path((0, -60), (104 * s, -60), (lean + 104 * s, CAP + 40), (lean, CAP + 40)))
    add("/\u2215", [slash], lean + 104 * s, 8)
    add("\\", mirror([slash], (lean + 104 * s) / 2), lean + 104 * s, 8)
    add("|", [box(0, -110, 92, CAP + 40)], 92, 50)

    # Quotes
    q = dot * 0.86
    tick = solid(path((q * 0.14, CAP - 250), (q * 0.86, CAP - 250), (q, CAP), (0, CAP)))
    close = solid(
        path(
            (0, CAP),
            (0, CAP - 118),
            (q * 0.42, CAP - 118),
            (q * 0.08, CAP - 232),
            (q * 0.56, CAP - 232),
            (q, CAP - 106),
            (q, CAP),
        )
    )
    open_ = half_turn([close], q, 2 * CAP - 232)[0]
    step = q + 44 * s
    for one, two, shape in (("'", '"', tick), ("’", "”", close), ("‘", "“", open_)):
        add(one, [shape], q, 26)
        add(two, [shape, *move([shape], step)], q + step, 26)
    prime = solid(path((0, CAP - 250), (q * 0.66, CAP - 250), (q * 1.24, CAP), (q * 0.36, CAP)))
    add("′", [prime], q * 1.24, 22)
    add("″", [prime, *move([prime], step)], q * 1.24 + step, 22)
    low = move([close], 0, -CAP + dot - 4)
    add("‚", low, q, 26)
    add("„", [*low, *move(low, step)], q + step, 26)
    g, h, t = 176 * s, 380, 108 * s
    chevron = solid(
        path(
            (0, 358),
            (g - t, 358 + h / 2),
            (g, 358 + h / 2),
            (t, 358),
            (g, 358 - h / 2),
            (g - t, 358 - h / 2),
        )
    )
    add("‹", [chevron], g, 24)
    add("›", mirror([chevron], g / 2), g, 24)
    add("«", [chevron, *move([chevron], g * 0.92)], g * 1.92, 24)
    add("»", mirror([chevron, *move([chevron], g * 0.92)], g * 0.96), g * 1.92, 24)

    # Arithmetic, on the middle of the capitals
    w, c = sign.figure, CAP / 2
    half = w / 2
    add(
        "+",
        [
            box(0, c - thin / 2, w, c + thin / 2),
            box(half - thin * 0.56, c - 195, half + thin * 0.56, c + 195),
        ],
        w,
        30,
    )
    add("−", [box(0, c - thin / 2, w, c + thin / 2)], w, 30)
    add("=", [box(0, c + 44, w, c + 44 + thin), box(0, c - 44 - thin, w, c - 44)], w, 30)
    cross = box(half - 225, c - thin * 0.54, half + 225, c + thin * 0.54)
    add("×", [*rotate([cross], 45, half, c), *rotate([cross], -45, half, c)], w, 30)
    add(
        "÷",
        [
            box(0, c - thin / 2, w, c + thin / 2),
            box(half - 62, c + 104, half + 62, c + 222),
            box(half - 62, c - 222, half + 62, c - 104),
        ],
        w,
        30,
    )
    less = solid(
        path(
            (0, c - 52),
            (w, c - 220),
            (w, c - 98),
            (w * 0.30, c),
            (w, c + 98),
            (w, c + 220),
            (0, c + 52),
        )
    )
    add("<", [less], w, 30)
    add(">", mirror([less], half), w, 30)
    low = box(0, c - 220, w, c - 220 + thin)
    flat = [[(x, c + 88 + (y - c) * 0.72, k, m) for x, y, k, m in less]]  # room for the line below
    add("≤", [*flat, low], w, 30)
    add("≥", [*mirror(flat, half), low], w, 30)
    strike = solid(
        path((half - 100, c - 262), (half - 6, c - 262), (half + 100, c + 262), (half + 6, c + 262))
    )
    add("≠", [*out["="][0], strike], w, 30)
    wave = [
        [(x * 1.55 + half, y * 1.5 + c - 58, k, m) for x, y, k, m in contour]
        for contour in sign.tilde()
    ]
    add("~", wave, w, 30)
    add("≈", [*move(wave, 0, 92), *move(wave, 0, -92)], w, 30)
    peak = solid(
        path(
            (0, CAP - 250),
            (118 * s, CAP - 250),
            (half, CAP - 120),
            (w - 118 * s, CAP - 250),
            (w, CAP - 250),
            (half + 62 * s, CAP),
            (half - 62 * s, CAP),
        )
    )
    add("^", [peak], w, 30)

    spoke = 196
    ray = box(190 - 46, CAP - spoke, 190 + 46, CAP)
    add(
        "*",
        [p for d in (0, 72, 144, 216, 288) for p in rotate([ray], d, 190, CAP - spoke)],
        380,
        14,
    )

    o, t = 246 * s, 74 * s
    small = [
        solid(pill(0, 0, o, 338, o * 0.47, 132)),
        hole(pill(t, 70, o - t, 268, (o - 2 * t) * 0.49, 58)),
    ]
    p = o * 2 + 78 * s
    bar_ = solid(
        path(
            (p * 0.5 - 150 * s, -OVER),
            (p * 0.5 - 62 * s, -OVER),
            (p * 0.5 + 150 * s, CAP + OVER),
            (p * 0.5 + 62 * s, CAP + OVER),
        )
    )
    add("%", [*move(small, 0, CAP + OVER - 338), *move(small, p - o, -OVER), bar_], p, 24)
    d = 232 * s
    add(
        "°",
        [
            solid(pill(0, CAP - 222, d, CAP + OVER, d * 0.48, 112)),
            hole(pill(66 * s, CAP - 158, d - 66 * s, CAP - 54, (d - 132 * s) * 0.49, 50)),
        ],
        d,
        22,
    )

    w = 470 * s
    up = solid(path((70 * s, 0), (168 * s, 0), (226 * s, CAP), (128 * s, CAP)))
    add(
        "#",
        [up, *move([up], 172 * s), box(0, 176, w - 16, 176 + 92), box(16, 462, w, 462 + 92)],
        w,
        20,
    )

    body, w = sign.S()
    add(
        "$",
        [
            *body,
            box(w / 2 - 46, CAP - 20, w / 2 + 46, CAP + 88),
            box(w / 2 - 46, -88, w / 2 + 46, 20),
        ],
        w,
        25,
    )
    body, w = sign.C()
    add(
        "€",
        [
            *move(body, 52 * s),
            box(0, 400, w * 0.53 + 52 * s, 400 + 76),
            box(0, 262, w * 0.50 + 52 * s, 262 + 76),
        ],
        w + 52 * s,
        18,
    )

    # đồng: a small d with its bar, and a line below
    w = sign.width * 0.86
    dong_top = 500
    ring = [
        solid(pill(0, 90, w, 90 + dong_top - 60, *[v * 0.9 for v in sign.outer(w)], (1, 0, 0, 1))),
        hole(
            pill(
                st * 0.9,
                90 + bar * 0.84,
                w - st * 0.9,
                90 + dong_top - 60 - bar * 0.84,
                sign.inner(w)[0],
                72,
            )
        ),
    ]
    stem_ = box(w - st * 0.9, 90, w, CAP)
    add(
        "₫",
        [*ring, stem_, box(w * 0.46, 586, w + 62 * s, 586 + 74), box(0, -62, w, 20)],
        w + 30 * s,
        22,
    )

    # Ampersand: a closed bowl over an open one, whose right end rises as an arm
    w, t, b = sign.width * (1.42 if not sign.wide else 1.24), st * 0.87, bar * 0.92
    arm, upper, dx = w * 0.90, w * 0.64, w * 0.07
    waist = 424
    amp = [
        solid(pill(dx, 344, dx + upper, CAP + OVER, upper * 0.47, 172)),
        hole(pill(dx + t, 344 + b, dx + upper - t, CAP + OVER - b, (upper - 2 * t) * 0.49, 66)),
        solid(path(
            (w * 0.34, waist), (0, waist, w * 0.26, 150), (0, -OVER, 190, w * 0.38), (arm, -OVER, w * 0.38, 210),
            (arm, 330), (arm - t, 330), (arm - t, b - OVER, 130, w * 0.24), (t, b - OVER, w * 0.20, 88),
            (t, waist - b, 70, w * 0.12), (w * 0.34, waist - b),
        )),
        solid(path((w + 14 - t * 1.12, 0), (w + 14, 0), (dx + t * 1.22, waist + 8), (dx + t * 0.48, waist - 8))),
    ]  # fmt: skip
    add("&", amp, w + 14, 20)

    # At
    w, t = 690 * s, 74 * s
    low, high = -96, CAP + 4
    r = w * 0.40
    a0, a1 = w * 0.265, w * 0.735
    at = [
        solid(path(
            (w * 0.80, low), (w * 0.80, low + 76), (t, low + 76, r * 0.8, 200), (t, high - 76, 200, r * 0.8),
            (w - t, high - 76, r * 0.8, 200), (w - t, 128, 70, 18 * s), (a1, 128, 8 * s, 30), (a1, 540), (a1 - 88 * s, 540),
            (a1 - 88 * s, 48, 70, 50 * s), (w, 48, 110 * s, 190), (w, high, 260, r), (0, high, r, 260), (0, low, 260, r),
        )),
        solid(pill(a0, 118, a1 - 20, 540, (a1 - a0) * 0.42, 160, (1, 0, 0, 1))),
        hole(pill(a0 + 96 * s, 206, a1 - 88 * s, 452, (a1 - a0 - 184 * s) * 0.49, 74)),
    ]  # fmt: skip
    add("@", at, w, 24)

    # Number sign of Vietnamese and French papers
    body, w = sign.N()
    o = 236 * s
    ring = [
        solid(pill(0, 0, o, 330, o * 0.47, 128)),
        hole(pill(76 * s, 74, o - 76 * s, 256, (o - 152 * s) * 0.49, 54)),
    ]
    add(
        "№",
        [*body, *move(ring, w + 44, CAP + OVER - 330), box(w + 44, 268, w + 44 + o, 268 + 76)],
        w + 44 + o,
        30,
    )

    # Small figures and what is built with them
    def small_figure(name, x=0.0, y=0.0, scale=0.56):
        contours, width = getattr(sign, name)()
        return [
            [(x + a * scale, y + b_ * scale, k, m) for a, b_, k, m in c] for c in contours
        ], width * scale

    rise = CAP * 0.44
    for char, name in (("¹", "one"), ("²", "two"), ("³", "three")):
        contours, width = small_figure(name, 0, rise)
        add(char, contours, width, 20)
    for char, letter in (("ª", "A"), ("º", "O")):
        contours, width = small_figure(letter, 0, CAP * 0.5, 0.5)
        add(char, [*contours, box(0, CAP * 0.5 - 110, width, CAP * 0.5 - 44)], width, 20)
    for char, top, bottom in (("½", "one", "two"), ("¼", "one", "four"), ("¾", "three", "four")):
        first, width = small_figure(top, 0, rise)
        foot = width + 176 * s
        second, last = small_figure(bottom, foot)
        middle = (width + foot) / 2
        stroke = path(
            (middle - 106 * s, 0), (middle - 36 * s, 0), (middle + 106 * s, CAP), (middle + 36 * s, CAP)
        )  # fmt: skip
        add(char, [*first, *second, solid(stroke)], foot + last, 22)
    add("⁄", [solid(path((0, 0), (70 * s, 0), (212 * s, CAP), (142 * s, CAP)))], 212 * s, 0)
    w = 700 * (1.0 if not sign.wide else 1.16)
    circle = [
        solid(pill(0, -OVER, w, CAP + OVER, w * 0.46, 330)),
        hole(pill(66 * s, 56, w - 66 * s, CAP - 56, (w - 132 * s) * 0.46, 270)),
    ]
    for char, name in (("©", "C"), ("®", "R")):
        contours, width = small_figure(name, scale=0.52)
        add(char, [*circle, *move(contours, (w - width) / 2, CAP * 0.24)], w, 24)
    first, width = small_figure("T", 0, CAP * 0.54, 0.46)
    second, last = small_figure("M", width + 34 * s, CAP * 0.54, 0.46)
    add("™", [*first, *second], width + 34 * s + last, 20)
    w = sign.figure
    add("±", [box(0, 0, w, thin), box(0, c - thin / 2 + 50, w, c + thin / 2 + 50),
              box(w / 2 - thin * 0.56, c - 115, w / 2 + thin * 0.56, c + 235)], w, 30)  # fmt: skip
    add("`", move(sign.grave(), 80 * s, CAP - 118), 160 * s, 24)
    body, w = sign.Y()
    add(
        "¥",
        [*body, box(w * 0.14, 236, w * 0.86, 236 + 68), box(w * 0.14, 92, w * 0.86, 92 + 68)],
        w,
        10,
    )
    w = sign.width * 0.98
    (rx, ry), (_, iy) = sign.outer(w), sign.inner(w)
    rx, ix = (w - 30) * 0.47, (w - 2 * st - 30) * 0.49
    pound = path(
        (w, 508), (w, CAP + OVER, ry, rx), (30, CAP + OVER, rx, ry), (30, 60), (30 + st, 60),
        (30 + st, CAP + OVER - bar, min(iy, 74), ix), (w - st, CAP + OVER - bar, ix, min(iy, 74)), (w - st, 508),
    )  # fmt: skip
    add("£", [solid(pound), box(0, 0, w, bar), box(0, 300, w * 0.78, 300 + 92)], w, 20)
    for char, name in (("¡", "!"), ("¿", "?")):
        contours, width, side = out[name]
        add(char, half_turn(contours, width, CAP), width, side)

    # The rest of the Windows code pages
    for char, mark, half, high in (
        ("´", "acute", 80, 118), ("ˆ", "circumflex", 122, 104), ("˜", "tilde", 114, 94), ("¨", "dieresis", 122, 104),
    ):  # fmt: skip
        add(char, move(getattr(sign, mark)(), half * s, CAP - high), 2 * half * s, 24)
    add("¯", [box(0, CAP - 88, 220 * s, CAP)], 220 * s, 24)
    add("¸", [solid(path((52 * s, 0), (144 * s, 0), (100 * s, -170), (0, -170)))], 144 * s, 24)
    body, w = sign.C()
    add("¢", [*body, box(w / 2 - 46, CAP - 20, w / 2 + 46, CAP + 88), box(w / 2 - 46, -88, w / 2 + 46, 20)], w, 22)  # fmt: skip
    add("¦", [box(0, -110, 92, 250), box(0, 410, 92, CAP + 40)], 92, 50)
    w = sign.figure
    add("¬", [box(0, c - thin / 2, w, c + thin / 2), box(w - thin * 1.12, c - 190, w, c)], w, 30)
    w, t = 400 * s, 84
    r_ = w / 2 - 40 * s
    ray = box((w - t) / 2, c + 110, (w + t) / 2, c + 250)
    add("¤", [
        solid(pill(w / 2 - r_, c - 170, w / 2 + r_, c + 170, r_ * 0.94, 160)),
        hole(pill(w / 2 - r_ + t, c - 170 + t, w / 2 + r_ - t, c + 170 - t, (r_ - t) * 0.94, 80)),
        *(part for turn in (45, 135, 225, 315) for part in rotate([ray], turn, w / 2, c)),
    ], w, 24)  # fmt: skip
    # Two S, the lower bowl of one being the upper bowl of the other.
    body, w = sign.S()
    piece = [[(x * 0.9, (y + OVER) * 0.72 - 25, k, m) for x, y, k, m in part] for part in body]
    add("§", [*piece, *move(piece, 0, 225)], w * 0.9, 24)
    w, t = 430 * s, 92 * s
    add("¶", [
        solid(pill(0, 300, w * 0.62, CAP, w * 0.38, 190, (1, 0, 0, 1))),
        box(w * 0.5, -60, w * 0.5 + t, CAP), box(w - t, -60, w, CAP), box(w * 0.5, CAP - 92, w, CAP),
    ], w, 30)  # fmt: skip
    w, t = 330 * s, st * 0.86
    post = box((w - t) / 2, -60, (w + t) / 2, CAP)
    add("†", [post, box(0, 440, w, 440 + 104)], w, 24)
    add("‡", [post, box(0, 490, w, 490 + 104), box(0, 92, w, 92 + 104)], w, 24)
    w, x = 430 * s, 140 * s
    florin = path(
        (0, -130), (x + st, -130, 130 * s, 150), (x + st, CAP - bar, 40, 40 * s), (w, CAP - bar), (w, CAP),
        (x, CAP, 130 * s, 150), (x, -130 + bar, 40, 40 * s), (0, -130 + bar),
    )  # fmt: skip
    add("ƒ", [solid(florin), box(20 * s, 330, w - 30 * s, 330 + 104)], w, 18)
    body, w = sign.U()
    add("µ", [*body, box(0, -170, st, 220)], w, gap)
    add("‰", [*out["%"][0], *move(small, p + 44 * s, -OVER)], p + 44 * s + o, 24)

    # Arrows
    w, t, head = 560 * s, 112, 218
    east = [solid(path((0, c - t / 2), (w - 190 * s, c - t / 2), (w - 250 * s, c - head), (w - 112 * s, c - head), (w, c), (w - 112 * s, c + head), (w - 250 * s, c + head), (w - 190 * s, c + t / 2), (0, c + t / 2)))]  # fmt: skip
    add("→", east, w, 30)
    add("←", mirror(east, w / 2), w, 30)
    w, t = 430 * s, 122 * (1 if not sign.wide else 1.1)
    m = w / 2
    north = [solid(path((m - t / 2, 0), (m + t / 2, 0), (m + t / 2, CAP - 200), (w, CAP - 270), (w, CAP - 132), (m, CAP), (0, CAP - 132), (0, CAP - 270), (m - t / 2, CAP - 200)))]  # fmt: skip
    add("↑", north, w, 24)
    add("↓", half_turn(north, w, CAP), w, 24)
    more(sign, out, add, small_figure)
    return out


def stroke(start, end, thick, past=0.0):
    """A straight stroke from one point to another, its ends cut square, `past` beyond each."""
    (ax, ay), (bx, by) = start, end
    far = math.hypot(bx - ax, by - ay)
    ux, uy = (bx - ax) / far, (by - ay) / far
    ax, ay, bx, by = ax - ux * past, ay - uy * past, bx + ux * past, by + uy * past
    nx, ny = -uy * thick / 2, ux * thick / 2
    return solid(
        path((ax + nx, ay + ny), (ax - nx, ay - ny), (bx - nx, by - ny), (bx + nx, by + ny))
    )


def widened(contours, factor, left=None):
    """Stretched sideways, as the wide master is; its left edge at `left`."""
    out = [[(x * factor, y, k, m) for x, y, k, m in c] for c in contours]
    if left is None:
        return out
    return move(out, left - min(x for c in out for x, *_ in c))


def more(sign: Sign, out: dict, add, small_figure) -> None:
    """Signs of notices, price boards and way-finding."""
    st, bar, s = sign.stem, sign.bar, sign.spread
    c = CAP / 2

    # Arrows: both ways, and the four corners
    w, t, head = 760 * s, 112, 218
    tip = [(112 * s, c + head), (250 * s, c + head), (190 * s, c + t / 2)]
    both = path(
        (0, c), *tip, *[(w - x, y) for x, y in reversed(tip)], (w, c),
        *[(w - x, 2 * c - y) for x, y in tip], *[(x, 2 * c - y) for x, y in reversed(tip)],
    )  # fmt: skip
    add("↔", [solid(both)], w, 30)
    w, t = 430 * s, 122 * (1 if not sign.wide else 1.1)
    m, low, high = w / 2, -40, CAP + 40
    tip = [(0, low + 132), (0, low + 270), (m - t / 2, low + 200)]
    updown = path(
        (m, low), *tip, *[(x, low + high - y) for x, y in reversed(tip)], (m, high),
        *[(w - x, low + high - y) for x, y in tip], *[(w - x, y) for x, y in reversed(tip)],
    )  # fmt: skip
    add("↕", [solid(updown)], w, 24)
    long, t, head = 620, 112, 218
    east = solid(path(
        (0, -t / 2), (long - 190, -t / 2), (long - 250, -head), (long - 112, -head), (long, 0),
        (long - 112, head), (long - 250, head), (long - 190, t / 2), (0, t / 2),
    ))  # fmt: skip
    for char, turn in (("↗", 45), ("↖", 135), ("↙", 225), ("↘", 315)):
        turned_ = rotate([east], turn, long / 2, 0)
        turned_ = move(turned_, 0, c)
        drawn = widened(turned_, s, 0)
        add(char, drawn, max(x for part in drawn for x, *_ in part), 30)

    # Shapes, on the middle of the capitals
    side, line = 540, 88
    w = side * s
    low, high = c - side / 2, c + side / 2
    add("■", [box(0, low, w, high)], w, 34)
    frame = [
        solid(box(0, low, w, high)),
        hole(box(line * s, low + line, w - line * s, high - line)),
    ]
    add("□☐", frame, w, 34)
    disc = solid(pill(0, low - OVER, w, high + OVER, w * 0.49, side * 0.49))
    add("●", [disc], w, 34)
    inner = hole(pill(line * s, low - OVER + line, w - line * s, high + OVER - line, (w - 2 * line * s) * 0.49, (side - 2 * line) * 0.49))  # fmt: skip
    add("○", [disc, inner], w, 34)
    reach = side / 2 + 40
    diamond = path((0, c), (reach * s, c - reach), (2 * reach * s, c), (reach * s, c + reach))
    add("◆", [solid(diamond)], 2 * reach * s, 28)
    gap = line * 1.5
    add("◇", [
        solid(diamond),
        hole(path((gap * s, c), (reach * s, c - reach + gap), ((2 * reach - gap) * s, c), (reach * s, c + reach - gap))),
    ], 2 * reach * s, 28)  # fmt: skip
    add("▲", [solid(path((0, low), (w, low), (w / 2, high)))], w, 28)
    add("▼", [solid(path((0, high), (w / 2, low), (w, high)))], w, 28)
    add("▶", [solid(path((0, low), (w, c), (0, high)))], w, 34)
    add("◀", [solid(path((w, low), (w, high), (0, c)))], w, 34)

    def star(outer, x, y):
        points = []
        for index in range(10):
            radius = outer if index % 2 == 0 else outer * 0.44
            angle = math.radians(90 + index * 36)
            points.append(((x + radius * math.cos(angle)) * s, y + radius * math.sin(angle)))
        return path(*points)

    size = 330
    add("★", [solid(star(size, size, c - 20))], 2 * size * s, 20)
    add(
        "☆",
        [solid(star(size, size, c - 20)), hole(star(size * 0.56, size, c - 20))],
        2 * size * s,
        20,
    )

    thick = 124
    foot, left, right = (214 * s, 96), (44 * s, 330), (566 * s, 668)
    bent = LineString([left, foot, right]).buffer(thick / 2, cap_style="flat", join_style="mitre")
    check = [solid(path(*list(bent.exterior.coords)[:-1]))]
    add("✓", check, 610 * s, 24)
    arm = 250
    cross = [
        stroke(((arm - arm) * s, c - arm), (2 * arm * s, c + arm), thick),
        stroke((0, c + arm), (2 * arm * s, c - arm), thick),
    ]
    add("✕✗", cross, 2 * arm * s, 34)
    small_check = [
        [((x - 305 * s) * 0.5 + w / 2, (y - c) * 0.5 + c, k, m) for x, y, k, m in part]
        for part in check
    ]
    add("☑", [*frame, *small_check], w, 34)
    small_cross = [
        [((x - arm * s) * 0.5 + w / 2, (y - c) * 0.5 + c, k, m) for x, y, k, m in part]
        for part in cross
    ]
    add("☒", [*frame, *small_cross], w, 34)

    # Small figures above and below, and the other fractions
    rise = CAP * 0.44
    for number, name in enumerate(FIGURES.values()):
        if number not in (1, 2, 3):
            contours, width = small_figure(name, 0, rise)
            add(chr(0x2070 + number), contours, width, 20)
        contours, width = small_figure(name, 0, -118)
        add(chr(0x2080 + number), contours, width, 20)
    for char, top, bottom in (
        ("⅓", "one", "three"), ("⅔", "two", "three"), ("⅛", "one", "eight"), ("⅜", "three", "eight"),
        ("⅝", "five", "eight"), ("⅞", "seven", "eight"),
    ):  # fmt: skip
        first, width = small_figure(top, 0, rise)
        foot = width + 176 * s
        second, last = small_figure(bottom, foot)
        middle = (width + foot) / 2
        bar_ = path(
            (middle - 106 * s, 0),
            (middle - 36 * s, 0),
            (middle + 106 * s, CAP),
            (middle + 36 * s, CAP),
        )
        add(char, [*first, *second, solid(bar_)], foot + last, 22)

    # Degrees of heat, and money of the neighbours
    degree, d, _ = out["°"]
    for char, letter in (("℃", "C"), ("℉", "F")):
        body, width = getattr(sign, letter)()
        add(char, [*degree, *move(body, d + 26 * s)], d + 26 * s + width, 22)
    body, w = sign.W()
    add(
        "₩",
        [*body, box(-14 * s, 396, w + 14 * s, 396 + 62), box(-14 * s, 266, w + 14 * s, 266 + 62)],
        w,
        24,
    )
    body, w = sign.P()
    add(
        "₱",
        [*body, box(-44 * s, 560, w + 40 * s, 560 + 58), box(-44 * s, 440, w + 40 * s, 440 + 58)],
        w,
        44 * s + 20,
    )
    add("₽", [*body, box(-44 * s, 110, w * 0.66, 110 + 84)], w, 44 * s + 20)
    body, w = sign.K()
    add("₭", [*body, box(-44 * s, 130, w * 0.5, 130 + 84)], w, 44 * s + 20)
    body, w = sign.B()
    add("฿", [*body, box(w * 0.46 - 46, CAP - 20, w * 0.46 + 46, CAP + 88), box(w * 0.46 - 46, -88, w * 0.46 + 46, 20)], w, 30)  # fmt: skip
    # Rupee: two bars, a bowl hung from them, a leg
    w, k = sign.width * 0.96, st * 1.04
    bowl = [
        solid(pill(w * 0.18, 300, w, CAP, sign.outer(w)[0], 190, (0, 1, 1, 0))),
        hole(
            pill(
                w * 0.18,
                300 + bar * 0.9,
                w - st,
                CAP - bar,
                sign.inner(w)[0] * 1.1,
                70,
                (0, 1, 1, 0),
            )
        ),
    ]
    add("₹", [
        *bowl, box(0, CAP - bar, w + 20 * s, CAP), box(0, 470, w + 20 * s, 470 + 84),
        solid(path((w - k + 6, 0), (w + 6, 0), (w * 0.16 + k, 340), (w * 0.16, 340))),
        box(0, 300, w * 0.5, 300 + bar * 0.9),
    ], w + 20 * s, 22)  # fmt: skip

    # Ohm and infinity
    body, w = sign.U()
    arch = half_turn(body, w, CAP)
    reach = st + 58 * s
    add(
        "Ω\u2126",
        [*arch, box(-34 * s, 0, reach, bar), box(w - reach, 0, w + 34 * s, bar)],
        w,
        sign.gap,
    )
    o, t, tall = 330 * s, 96 * s, 400
    loop = [
        solid(pill(0, c - tall / 2, o, c + tall / 2, o * 0.48, 150)),
        hole(pill(t, c - tall / 2 + 92, o - t, c + tall / 2 - 92, (o - 2 * t) * 0.49, 70)),
    ]
    add("∞", [*loop, *move(loop, o - t)], 2 * o - t, 28)
    dots, width, _ = out["…"]
    add("⋯", move(dots, 0, c - 70), width, sign.gap)
    for char, mark, half, high in (
        ("ˇ", "caron", 122, 104), ("˘", "breve", 112, 76), ("˙", "dot_above", 54, 108),
        ("˚", "ring_above", 72, 130), ("˝", "double_acute", 128, 118),
    ):  # fmt: skip
        add(char, move(getattr(sign, mark)(), half * s, CAP - high), 2 * half * s, 24)
    add("˛", move(sign.ogonek(), 44 * s, 0), 150 * s, 24)


# --- Spacing ----------------------------------------------------------------------------------

ROUND_LEFT, ROUND_RIGHT = set("CGOQ0689"), set("DOQ0689")
DIAGONAL = set("AVWXY")
FIGURES = {"0": "zero", "1": "one", "2": "two", "3": "three", "4": "four", "5": "five", "6": "six", "7": "seven", "8": "eight", "9": "nine"}  # fmt: skip


def side_space(sign: Sign, letter: str):
    gap = sign.gap
    left = right = gap
    if letter in ROUND_LEFT:
        left = gap * 0.76
    if letter in ROUND_RIGHT or letter == "B":
        right = gap * 0.76
    if letter in DIAGONAL:
        left = right = 14
    special = {
        "C": (None, 22), "G": (None, 26), "E": (None, 22), "F": (None, 14), "L": (None, 14), "K": (None, 20),
        "R": (None, 18), "P": (None, 16), "S": (20, 20), "T": (14, 14), "Z": (16, 16), "J": (12, None), "U": (gap * 0.94,) * 2,
        "1": (12, None), "2": (20, 18), "3": (20, 24), "4": (10, 10), "5": (26, 24), "7": (12, 8),
    }  # fmt: skip
    a, b = special.get(letter, (None, None))
    return a if a is not None else left, b if b is not None else right


CLOSEST = 42  # where kerning stops
DEPTH = 120  # how far into a letter white still counts
STEPS = range(20, CAP, 30)


def profile(contours, width, side, rows=STEPS):
    """White from the edge of the letter's space to its ink at each height."""
    shape = outline(contours)
    left, right = side
    out = ([], [])
    for y in rows:
        cut = shape.intersection(LineString([(-200, y), (width + 200, y)]))
        if cut.is_empty:
            out[0].append(DEPTH + 40)
            out[1].append(DEPTH + 40)
            continue
        out[0].append(cut.bounds[0] + left)
        out[1].append(width + right - cut.bounds[2])
    return out


def kern(first, second, normal, most=130, pull=0.6):
    """Bring a pair with much white between it closer to the distance of HH, by `most` at most."""
    gaps = [a + b for a, b in zip(first[1], second[0])]
    near = min(gaps)
    white = sum(min(g, near + DEPTH) for g in gaps) / len(gaps)
    amount = -(white - normal) * pull
    floor = CLOSEST - near
    return round(min(0, max(amount, floor, -most)))


TUCKED = ["period", "comma", "ellipsis", "hyphen", "endash", "quoteright", "quotedblright", "quoteleft",
          "quotedblleft", "quotesingle", "quotedbl"]  # fmt: skip


def tuck(letter, mark, usual, most=130):
    """Kerning of a small sign beside a letter: less white than beside an H, at its own height."""
    rows = [white for white, ink in zip(letter, mark) if ink < DEPTH]
    spare = sum(min(white, DEPTH + usual) for white in rows) / len(rows) - usual
    room = min(rows) - usual + 30  # some white always stays
    return round(min(0, max(-spare * 0.8, -max(0, room), -most)))


NEAR = 17  # no two shapes in a line come closer


def apart(glyphs, pairs, group_of):
    """{(glyph, glyph): kerning} for pairs whose marks or corners would come too close.

    `group_of` gives the kerning group of a glyph, as first and as second of a pair.
    """
    names = [
        n for n in glyphs if glyphs[n][0] and glyphs[n][1] and glyphs[n][2] and n != "underscore"
    ]
    drawn = {n: outline(glyphs[n][1]) for n in names}
    found = {}
    for a in names:
        left, advance = drawn[a], glyphs[a][2]
        for b in names:
            value = pairs.get((group_of[a][0], group_of[b][1]), 0)
            start, right = value, drawn[b]
            while True:
                shift = advance + value
                if right.bounds[0] + shift - left.bounds[2] >= NEAR:
                    break
                distance = left.distance(translate(right, shift))
                if distance >= NEAR:
                    break
                value += max(1, math.ceil((NEAR - distance) / 2))
            if value != start:
                found[a, b] = value
    return found


# --- The font ---------------------------------------------------------------------------------

TONES = ["", "\u0300", "\u0301", "\u0303", "\u0309", "\u0323"]
VIETNAMESE = [
    unicodedata.normalize("NFC", base + tone)
    for base in (
        "A",
        "A\u0302",
        "A\u0306",
        "E",
        "E\u0302",
        "I",
        "O",
        "O\u0302",
        "O\u031b",
        "U",
        "U\u031b",
        "Y",
    )
    for tone in TONES
]
OTHERS = list(
    "ÄËÏÖÜŸÑÛÎŠŽČĚŇŘÅĔĬŎŬǍǏǑǓİ"
    "ĄĆĘŃŚŹŻĎŤŮĹŔŐŰȘȚŞŢĞĀĒĪŌŪĖĮŲĢĶĻŅǕǗǙǛ"  # the other languages of the Sans
    "ĊĠŖŴŶǦḠẀẂẄ"
)
HORNED = {f"uni{ord(c):04X}" for c in VIETNAMESE if "\u031b" in unicodedata.normalize("NFD", c)}
HORN_GROUP = {"Ohorn": "Ơ", "Uhorn": "Ư"}


NAMES = {
    ".": "period", ",": "comma", ":": "colon", ";": "semicolon", "…": "ellipsis", "·•": "periodcentered",
    "!": "exclam", "?": "question", "-\u2010\u2011\u00ad": "hyphen", "–": "endash", "—\u2015": "emdash", "≠": "notequal", "≤": "lessequal",
    "≥": "greaterequal", "≈": "approxequal", "⁄": "fraction", "_": "underscore",
    "(": "parenleft", ")": "parenright", "[": "bracketleft", "]": "bracketright", "{": "braceleft",
    "}": "braceright", "/\u2215": "slash", "\\": "backslash", "|": "bar", "'": "quotesingle", '"': "quotedbl",
    "’": "quoteright", "”": "quotedblright", "‘": "quoteleft", "“": "quotedblleft", "‚": "quotesinglbase",
    "„": "quotedblbase", "‹": "guilsinglleft", "›": "guilsinglright", "«": "guillemetleft",
    "»": "guillemetright", "+": "plus", "−": "minus", "=": "equal", "×": "multiply", "÷": "divide",
    "<": "less", ">": "greater", "~": "asciitilde", "^": "asciicircum", "*": "asterisk", "%": "percent",
    "°": "degree", "#": "numbersign", "$": "dollar", "€": "euro", "₫": "dong", "&": "ampersand", "@": "at",
    "¹": "onesuperior", "²": "twosuperior", "³": "threesuperior", "½": "onehalf", "¼": "onequarter",
    "¾": "threequarters", "©": "copyright", "®": "registered", "™": "trademark", "±": "plusminus",
    "`": "grave", "¥": "yen", "£": "sterling", "¡": "exclamdown", "¿": "questiondown", "ª": "ordfeminine", "º": "ordmasculine", "№": "numero", "´": "acute", "ˆ": "circumflex", "˜": "tilde", "¨": "dieresis", "¯": "macron", "¸": "cedilla",
    "¢": "cent", "¦": "brokenbar", "¬": "logicalnot", "¤": "currency", "§": "section", "¶": "paragraph",
    "†": "dagger", "‡": "daggerdbl", "ƒ": "florin", "µ": "mu", "‰": "perthousand", "′": "minute", "″": "second", "→": "arrowright", "←": "arrowleft", "↑": "arrowup", "↓": "arrowdown",
}  # fmt: skip


SPACES = ("space", "uni202F", "uni200A", "uni2002", "uni2003", "uni2007", "uni2008", "uni200B")


def base_of(letter):
    return {"Đ": "D", "Ł": "L", "Ħ": "H", "Ŧ": "T"}.get(letter) or unicodedata.normalize(
        "NFD", letter
    )[0]


def glyph_name(letter):
    return letter if letter.isascii() and letter.isalpha() else f"uni{ord(letter):04X}"


def codes(letter):
    """A capital also stands for its small letter: the font has no others."""
    small = letter.lower()
    if letter == "I":
        return [ord("I"), ord("i"), ord("ı")]
    return [ord(letter)] + ([ord(small)] if len(small) == 1 and small != letter else [])


def draw(sign: Sign) -> dict:
    """{name: (codes, contours shifted to their place, advance)}, and what kerning needs."""
    glyphs, shapes = {}, {}

    def put(name, unicodes, contours, width, side):
        glyphs[name] = (unicodes, move(contours, side[0]), width + sum(side))

    for letter in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
        contours, width = getattr(sign, letter)()
        side = side_space(sign, letter)
        shapes[letter] = profile(contours, width, side)
        put(letter, codes(letter), contours, width, side)
    for letter in dict.fromkeys([c for c in VIETNAMESE if not c.isascii()] + OTHERS):
        contours, width = accented(sign, letter)
        side = side_space(sign, base_of(letter))
        put(glyph_name(letter), codes(letter), contours, width, side)
    contours, width = d_bar(sign)
    left, right = side_space(sign, "D")
    put("Dcroat", [0x110, 0x111, 0xD0, 0xF0], contours, width, (left + 22 * sign.spread, right))
    left, right = side_space(sign, "L")
    contours, width = l_slash(sign)
    put("uni0141", codes("Ł"), contours, width, (left + 30 * sign.spread, right))
    contours, width = sign.H()
    out = 34 * sign.spread
    put("uni0126", codes("Ħ"), [*contours, box(-out, 548, width + out, 548 + 74)], width,
        (sign.gap + out * 0.6, sign.gap + out * 0.6))  # fmt: skip
    contours, width = sign.T()
    left, right = side_space(sign, "T")
    middle = width / 2
    put("uni0166", codes("Ŧ"), [*contours, box(middle - 150 * sign.spread, 318, middle + 150 * sign.spread, 318 + 84)],
        width, (left, right))  # fmt: skip
    left, right = side_space(sign, "L")
    contours, width = l_caron(sign)
    put("uni013D", codes("Ľ"), contours, width, (left, right))
    for letter, (contours, width, first, last) in built(sign).items():
        side = (side_space(sign, first)[0], side_space(sign, last)[1])
        put(glyph_name(letter), codes(letter), contours, width, side)
    for figure, name in FIGURES.items():
        contours, width = getattr(sign, name)()
        side = side_space(sign, figure)
        shapes[figure] = profile(contours, width, side)
        put(name, [ord(figure)], contours, width, side)
    # In tabular figures every one has the width of 0.
    cell = glyphs["zero"][2]
    for figure, name in FIGURES.items():
        contours, width = getattr(sign, name)()
        put(f"{name}.tf", [], contours, width, ((cell - width) / 2,) * 2)
    for chars, (contours, width, side) in signs(sign).items():
        name = NAMES.get(chars) or f"uni{ord(chars[0]):04X}"
        put(name, [ord(c) for c in chars], contours, width, (side, side))
    # Marks typed after a letter. The letters above are ready made; these serve text that has
    # them apart, and stand over the letter before when there is no ready-made one.
    for mark, name in ABOVE.items():
        put(
            glyph_name(mark),
            [ord(mark)],
            move(getattr(sign, name)(), -sign.width / 2, CAP + CLEAR),
            0,
            (0, 0),
        )
    put("uni0323", [0x323], move(sign.dot(), -sign.width / 2, -176), 0, (0, 0))
    for mark, name in BELOW.items():
        drop = -44 if name == "comma_below" else 0
        put(
            glyph_name(mark),
            [ord(mark)],
            move(getattr(sign, name)(), -sign.width / 2, drop),
            0,
            (0, 0),
        )
    put("uni031B", [0x31B], move([sign.horn(0, False)], -sign.gap), 0, (0, 0))
    space = 150 * sign.scale
    put("space", [0x20, 0xA0], [], space, (0, 0))
    put("uni202F", [0x202F, 0x2009], [], space * 0.6, (0, 0))
    put("uni200A", [0x200A], [], space * 0.3, (0, 0))
    put("uni2002", [0x2002], [], 500, (0, 0))
    put("uni2003", [0x2003], [], 1000, (0, 0))
    put("uni200B", [0x200B], [], 0, (0, 0))
    put("uni2007", [0x2007], [], cell, (0, 0))
    put("figuredash", [0x2012], [box(0, 306, cell - 60, 306 + 104)], cell - 60, (30, 30))
    put("uni2008", [0x2008], [], glyphs["period"][2], (0, 0))
    put(
        ".notdef", [], [solid(box(0, 0, 340, CAP)), hole(box(70, 70, 270, CAP - 70))], 340, (40, 40)
    )

    firsts = dict(shapes)
    for group, letter in HORN_GROUP.items():
        _, contours, advance = glyphs[glyph_name(letter)]
        firsts[group] = profile(contours, advance, (0, 0))
    straight = shapes["H"]
    normal = sum(a + b for a, b in zip(straight[1], straight[0])) / len(STEPS)
    most = 130 * sign.scale  # wide letters leave wider gaps
    pairs = {
        (a, b): kern(firsts[a], shapes[b], normal, most, sign.pull) for a in firsts for b in shapes
    }
    # The rows above miss a corner that passes over another, as the 4 does in 24 and L4.
    corner = 30  # between the masters they come closer than at either
    inks = {}
    for key in firsts:
        _, contours, advance = glyphs[FIGURES.get(key) or glyph_name(HORN_GROUP.get(key, key))]
        inks[key] = outline(contours), advance
    for (a, b), value in pairs.items():
        while value < 0:
            distance = inks[a][0].distance(translate(inks[b][0], inks[a][1] + value))
            if distance >= corner - 1:
                break
            value = min(0, value + max(1, math.ceil((corner - distance) / 2)))
        pairs[a, b] = value
    for name in TUCKED:
        _, contours, advance = glyphs[name]
        sign_profile = profile(contours, advance, (0, 0), rows=range(-90, CAP, 15))
        for letter in firsts:
            _, drawn, reach = glyphs[
                FIGURES.get(letter) or glyph_name(HORN_GROUP.get(letter, letter))
            ]
            letter_profile = profile(drawn, reach, (0, 0), rows=range(-90, CAP, 15))
            pairs[letter, name] = tuck(letter_profile[1], sign_profile[0], sign.gap, most)
            if letter in shapes:
                pairs[name, letter] = tuck(letter_profile[0], sign_profile[1], sign.gap, most)
            if name in ("hyphen", "endash") and letter in FIGURES:  # as in 7:30–21:00
                for pair in ((letter, name), (name, letter)):
                    pairs[pair] = max(pairs[pair], -30)
    return glyphs, pairs


def anchors(sign: Sign, name, contours, advance):
    """{anchor: place} where a mark typed apart meets a letter without a ready-made form."""
    character = chr(int(name[3:], 16)) if name.startswith("uni") else name
    usual = -sign.width / 2
    if character in ABOVE:
        high = max(y for contour in contours for _, y, *_ in contour)
        return {"_top": (usual, CAP), "top": (usual, high + NEST - CLEAR)}
    if character in "\u0323\u0326\u0327":
        return {"_bottom": (usual, 0)}
    if character == "\u0328":
        return {}
    if character == "\u031b":
        return {"_horn": (-sign.gap, CAP)}
    if len(character) > 1 or not character.isalpha():
        return {}
    base = base_of(character)
    left, right = side_space(sign, base)
    high = CAP + (6 if base in "OCGQ" else 0)
    if set(unicodedata.normalize("NFD", character)) & set(ABOVE):
        high = max(y for contour in contours for _, y, *_ in contour) + NEST - CLEAR
    edge = advance - right
    middle = (left + edge) / 2
    if "\u031b" in unicodedata.normalize(
        "NFD", character
    ):  # the middle of the letter, not of the horn
        middle -= 29 * (1.0 if not sign.wide else 1.2)
    return {"top": (middle, high), "bottom": (middle, 10), "horn": (edge, CAP)}


def members(glyph_names, letter):
    """The glyphs kerned like `letter`."""
    group = {FIGURES.get(letter, letter)}
    if len(letter) > 1:
        return group
    for name in glyph_names:
        character = chr(int(name[3:], 16)) if re.fullmatch(r"uni[0-9A-F]{4}", name) else ""
        if character.isalpha() and base_of(character) == letter:
            group.add(name)
    return group


def compositions(names):
    """Every way to type a letter and its marks apart, as Apple's text engine passes them on."""
    for name in names:
        if not re.fullmatch(r"uni[0-9A-F]{4}", name):
            continue
        letter = chr(int(name[3:], 16))
        whole = unicodedata.normalize("NFD", letter)
        if not letter.isalpha() or len(whole) == 1:
            continue
        spellings = {tuple(whole)}
        for index in range(1, len(whole)):
            rest = whole[:index] + whole[index + 1 :]
            ready = unicodedata.normalize("NFC", rest)
            if len(ready) == 1:
                spellings.add((ready, whole[index]))
        for spelling in sorted(spellings, key=lambda spelling: (-len(spelling), spelling)):
            parts = [glyph_name(c) for c in spelling]
            if all(part in names for part in parts):
                yield name, parts


def main() -> None:
    masters = [Sign(wide=False), Sign(wide=True)]
    drawn = [draw(sign) for sign in masters]
    names = list(drawn[0][0])

    version = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"].split(".")
    font = GSFont()
    font.familyName = "Vietnam UI Sign"
    font.upm = 1000
    font.versionMajor, font.versionMinor = int(version[0]), int(version[1]) * 10 + int(version[2])
    font.date = datetime(2027, 1, 2)
    font.copyright = "Copyright 2027 The Vietnam UI Fonts Project Authors (https://github.com/homielab/vietnam-ui-fonts)"
    font.designer, font.designerURL = "HomieLab", "https://homielab.com"
    font.manufacturer, font.manufacturerURL = "HomieLab", "https://vui.homielab.com"
    for key, value in {
        "Axes": [{"Name": "Width", "Tag": "wdth"}],
        "license": "This Font Software is licensed under the SIL Open Font License, Version 1.1. "
        "This license is available with a FAQ at: https://openfontlicense.org",
        "licenseURL": "https://openfontlicense.org",
        "description": "Capitals, figures and signs after the blue street signs of Hanoi, "
        "part of the Vietnam UI project.",
        "fsType": [],
        "vendorID": "NONE",
        "codePageRanges": ["1252", "1258"],
        "Use Typo Metrics": True,
        "Don't use Production Names": True,
    }.items():
        font.customParameters[key] = value

    top = max(
        y for glyphs, _ in drawn for _, cs, _ in glyphs.values() for c in cs for _, y, *_ in c
    )
    font.masters = []
    for name, value in (("Regular", 100), ("Wide", 150)):
        master = GSFontMaster()
        master.name, master.axes = name, [value]
        master.id = f"sign-{value}"
        master.ascender, master.capHeight, master.xHeight, master.descender = CAP, CAP, CAP, DESCENT
        for key, number in {
            "typoAscender": ASCENT, "typoDescender": DESCENT, "typoLineGap": 0, "hheaAscender": ASCENT,
            "hheaDescender": DESCENT, "hheaLineGap": 0, "winAscent": max(ASCENT, math.ceil(top)),
            "winDescent": -DESCENT, "underlinePosition": -140, "underlineThickness": 90,
        }.items():  # fmt: skip
            master.customParameters[key] = number
        master.customParameters["Axis Location"] = [{"Axis": "Width", "Location": value}]
        font.masters.append(master)
    for value, name in WIDTHS:
        instance = GSInstance()
        instance.name, instance.axes = name, [value]
        instance.width = {100: "Medium (normal)", 125: "Expanded", 150: "Extra Expanded"}[value]
        instance.customParameters["Axis Location"] = [{"Axis": "Width", "Location": value}]
        font.instances.append(instance)

    font.glyphs = []
    for name in sorted(names, key=lambda n: (n != ".notdef", n)):
        glyph = GSGlyph(name)
        unicodes = drawn[0][0][name][0]
        if unicodes:
            glyph.unicodes = [f"{code:04X}" for code in unicodes]
        glyph.category = (
            "Separator"
            if name in SPACES
            else "Mark"
            if unicodes and unicodedata.combining(chr(unicodes[0]))
            else "Letter"
            if unicodes and unicodedata.category(chr(unicodes[0]))[0] == "L"
            else "Symbol"
        )
        if glyph.category == "Mark":
            glyph.subCategory = "Nonspacing"
        for master, sign, (glyphs, _) in zip(font.masters, masters, drawn):
            layer = GSLayer()
            layer.layerId = layer.associatedMasterId = master.id
            _, contours, advance = glyphs[name]
            layer.width = round(advance)
            for contour in contours:
                shape = GSPath()
                shape.closed = True
                for x, y, kind, smooth in contour:
                    shape.nodes.append(GSNode((round(x), round(y)), kind, smooth))
                layer.paths.append(shape)
            for anchor, (x, y) in anchors(sign, name, contours, advance).items():
                layer.anchors.append(GSAnchor(anchor, (round(x), round(y))))
            glyph.layers.append(layer)
        font.glyphs.append(glyph)

    # Kerning by group: an accented letter like its base. A horn reaches too far for that.
    pairs = [
        {pair: value for pair, value in table.items() if min(d[1][pair] for d in drawn) <= -8}
        for _, table in drawn
    ]
    group_of = {name: [None, None] for name in names}
    for name in HORNED:
        group = f"{base_of(chr(int(name[3:], 16)))}horn"
        group_of[name][0] = font.glyphs[name].rightKerningGroup = group
    for letter in sorted({b for _, b in drawn[0][1]}):
        for name in members(names, letter):
            group_of[name][1] = font.glyphs[name].leftKerningGroup = letter
            if name not in HORNED:
                group_of[name][0] = font.glyphs[name].rightKerningGroup = letter
    close = [apart(glyphs, table, group_of) for (glyphs, _), table in zip(drawn, pairs)]
    for master, table, tight in zip(font.masters, pairs, close):
        for (a, b), value in table.items():
            font.setKerningForPair(master.id, f"@MMK_L_{a}", f"@MMK_R_{b}", value)
        for a, b in sorted({pair for found in close for pair in found}):
            value = tight.get((a, b), table.get((group_of[a][0], group_of[b][1]), 0))
            font.setKerningForPair(master.id, a, b, value)
    print(f"{len(pairs[0])} pairs of groups, {len({p for c in close for p in c})} of glyphs")

    systems = "languagesystem DFLT dflt;\nlanguagesystem latn dflt;"  # or marks miss Latin text
    font.featurePrefixes.append(GSFeaturePrefix("Languagesystems", systems))
    figures = " ".join(FIGURES.values())
    tabular = " ".join(f"{name}.tf" for name in FIGURES.values())
    font.features.append(GSFeature("tnum", f"sub [{figures}] by [{tabular}];"))
    rules = [f"    sub {' '.join(parts)} by {name};" for name, parts in compositions(names)]
    font.features.insert(0, GSFeature("ccmp", "\n".join(rules)))
    font.save(str(TARGET))
    print(f"{len(names)} glyphs, top {top:.0f}: {TARGET.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
