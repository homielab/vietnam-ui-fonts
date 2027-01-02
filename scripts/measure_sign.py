"""Measure Vietnam UI Sign, for the drawings in the docs.

uv run scripts/build.py && uv run scripts/measure_sign.py

Every number is read from the built font, none from the drawing script, so the docs show what
ships. Writes documentation/sign-measures.json; the docs site of Vietnam UI keeps a copy.
"""

import json
from itertools import pairwise
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from shapely.affinity import translate
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parent.parent
FONT = ROOT / "fonts" / "variable" / "VietnamUISign[wdth].ttf"
TARGET = ROOT / "documentation" / "sign-measures.json"
DEPTH = 120  # how far into a letter white still belongs to the gap


def flat(glyphs, name):
    """The contours of a glyph as polygons: (points, is a hole)."""
    pen = DecomposingRecordingPen(glyphs)
    glyphs[name].draw(pen)
    contours, points, last = [], [], None
    for kind, args in pen.value:
        if kind == "moveTo":
            points, last = [args[0]], args[0]
        elif kind == "lineTo":
            points.append(args[0])
            last = args[0]
        elif kind == "qCurveTo":
            *off, end = args
            ons = [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) for a, b in pairwise(off)] + [end]
            for control, on in zip(off, ons):
                for step in range(1, 9):
                    t = step / 8
                    points.append(
                        tuple(
                            (1 - t) ** 2 * last[i] + 2 * t * (1 - t) * control[i] + t * t * on[i]
                            for i in (0, 1)
                        )
                    )
                last = on
        elif kind in ("closePath", "endPath") and len(points) > 2:
            ring = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(points, points[1:] + points[:1]))
            contours.append((Polygon(points).buffer(0), ring > 0))
    return contours


def ink(glyphs, name):
    contours = flat(glyphs, name)
    solids = []
    for shape, is_hole in contours:
        if is_hole:
            continue
        for gap, hollow in contours:
            if hollow and shape.buffer(1).contains(gap):
                shape = shape.difference(gap)
        solids.append(shape)
    return unary_union(solids)


def svg(glyphs, name):
    pen = SVGPathPen(glyphs, lambda number: f"{number:g}")
    glyphs[name].draw(pen)
    return pen.getCommands()


class Width:
    def __init__(self, font: TTFont, face: hb.Face, width: int):
        self.width = width
        self.glyphs = font.getGlyphSet(location={"wdth": width})
        self.cmap = font.getBestCmap()
        self.hb = hb.Font(face)
        self.hb.set_variations({"wdth": width})

    def line(self, text):
        """[{char, d, x, advance}] as the font sets the text, kerning included."""
        buffer = hb.Buffer()
        buffer.add_str(text)
        buffer.guess_segment_properties()
        hb.shape(self.hb, buffer)
        out, x = [], 0
        for char, info, place in zip(text, buffer.glyph_infos, buffer.glyph_positions):
            name = self.hb.glyph_to_string(info.codepoint)
            out.append(
                {
                    "char": char,
                    "name": name,
                    "d": svg(self.glyphs, name),
                    "x": x,
                    "advance": place.x_advance,
                }
            )
            x += place.x_advance
        return out, x

    def cut(self, char, *, y=None, x=None):
        """Lengths of ink along a level or an upright line through a letter."""
        shape = ink(self.glyphs, self.cmap[ord(char)])
        line = (
            LineString([(-500, y), (3000, y)])
            if y is not None
            else LineString([(x, -500), (x, 1500)])
        )
        hit = shape.intersection(line)
        parts = sorted(getattr(hit, "geoms", [hit]), key=lambda part: part.bounds)
        return [round(part.length) for part in parts if part.length]

    def bounds(self, char):
        return [round(v) for v in ink(self.glyphs, self.cmap[ord(char)]).bounds]

    def strokes(self):
        left, _, right, top = self.bounds("H")
        o = self.bounds("O")
        return {
            "stem": self.cut("H", y=top / 4)[0],
            "bar": self.cut("H", x=(left + right) / 2)[0],
            "letter": right - left,
            "round": self.cut("O", y=top / 2)[0],
            "over": o[3] - top,
            "under": -o[1],
            "side": left,
            "roundSide": o[0],
            "glyphs": self.line("HOE")[0],
        }

    def marks(self, char):
        """The letter and its marks apart, from below: bounds, and the white between them."""
        name = self.cmap[ord(char)]
        parts = sorted(
            (shape for shape, is_hole in flat(self.glyphs, name) if not is_hole),
            key=lambda shape: (shape.bounds[1] < 700, -shape.area),
        )
        letter = max(parts, key=lambda shape: shape.area)
        others = sorted(
            (p for p in parts if p is not letter), key=lambda p: (p.bounds[1], p.bounds[0])
        )
        above = [p for p in others if p.bounds[1] > 700]
        below = [p for p in others if p.bounds[3] < 0]
        middle = (letter.bounds[0] + letter.bounds[2]) / 2
        out = {
            "char": char,
            "d": svg(self.glyphs, name),
            "advance": self.glyphs[name].width,
            "letter": [round(v) for v in letter.bounds],
            "middle": round(middle),
            "above": [
                {
                    "bounds": [round(v) for v in part.bounds],
                    "clear": round(part.distance(letter)),
                    "apart": round(
                        min([part.distance(o) for o in above if o is not part], default=0)
                    ),
                    "off": round((part.bounds[0] + part.bounds[2]) / 2 - middle),
                }
                for part in above
            ],
            "below": [
                {"bounds": [round(v) for v in part.bounds], "clear": round(part.distance(letter))}
                for part in below
            ],
        }
        return out

    def rhythm(self, text):
        """The white between neighbours, as a shape and as its mean width over the capitals."""
        line, total = self.line(text)
        top = self.bounds("H")[3]
        inks = [translate(ink(self.glyphs, g["name"]), g["x"]) for g in line]
        gaps = []
        rows = range(5, top, 10)
        for (a, first), (b, second) in zip(zip(line, inks), zip(line[1:], inks[1:])):
            if first.is_empty or second.is_empty:  # a space
                continue
            edges = []
            for y in rows:
                level = LineString([(-500, y), (total + 500, y)])
                left, right = first.intersection(level), second.intersection(level)
                if not left.is_empty and not right.is_empty:
                    edges.append((y, left.bounds[2], right.bounds[0]))
            near = min(right - left for _, left, right in edges)
            most = near + DEPTH  # white deeper inside a letter is its own, not the gap's
            trimmed = []
            for y, left, right in edges:
                spare = max(0, right - left - most)
                into_first = min(spare, max(0, first.bounds[2] - left))  # under an arm, over a foot
                left += into_first
                right -= spare - into_first
                trimmed.append((y, left, right))
            outline = [(x, y) for y, x, _ in trimmed] + [(x, y) for y, _, x in reversed(trimmed)]
            gaps.append(
                {
                    "pair": a["char"] + b["char"],
                    "d": "M" + " L".join(f"{round(x)} {y}" for x, y in outline) + " Z",
                    "white": round(sum(right - left for _, left, right in trimmed) / len(trimmed)),
                    "near": round(first.distance(second)),
                    "kern": round(a["advance"] - self.glyphs[a["name"]].width),
                    "x": round(sum(left + right for _, left, right in trimmed) / len(trimmed) / 2),
                }
            )
        return {"text": text, "glyphs": line, "advance": total, "gaps": gaps}


def main() -> None:
    font = TTFont(FONT)
    face = hb.Face(FONT.read_bytes())
    narrow, wide = Width(font, face, 100), Width(font, face, 150)
    os2, glyf = font["OS/2"], font["glyf"]
    letters = [c for c in font.getBestCmap() if chr(c).isalpha()]
    names = {font.getBestCmap()[c]: chr(c) for c in reversed(letters) if chr(c).isupper()}
    tallest = max(names, key=lambda name: glyf[name].yMax)
    deepest = min(names, key=lambda name: glyf[name].yMin)
    line, advance = narrow.line("HẤỰỖ")
    figures = narrow.line("0123456789")[0]
    data = {
        "version": font["name"].getDebugName(5).removeprefix("Version "),
        "glyphs": len(font.getGlyphOrder()),
        "line": {
            "ascender": os2.sTypoAscender,
            "cap": os2.sCapHeight,
            "descender": os2.sTypoDescender,
            "top": glyf[tallest].yMax,
            "tallest": names[tallest],
            "bottom": glyf[deepest].yMin,
            "deepest": names[deepest],
            "glyphs": line,
            "advance": advance,
        },
        "strokes": {"narrow": narrow.strokes(), "wide": wide.strokes()},
        "marks": [narrow.marks(c) for c in "ẤỖẲỰ"],
        "rhythm": {"narrow": narrow.rhythm("HOÀN TÂY"), "wide": wide.rhythm("HOÀN TÂY")},
        "figures": {
            "cell": sorted({g["advance"] for g in figures}),
            "widths": [g["advance"] for g in figures],
        },
    }
    TARGET.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n")
    show = json.loads(json.dumps(data))
    for key in ("line",):
        show[key].pop("glyphs")
    for master in show["strokes"].values():
        master.pop("glyphs")
    print(
        json.dumps(
            {k: show[k] for k in ("version", "glyphs", "line", "strokes", "figures")},
            ensure_ascii=False,
        )
    )
    for mark in data["marks"]:
        print(mark["char"], mark["letter"], mark["middle"], mark["above"], mark["below"])
    for row in data["rhythm"].values():
        print(row["text"], [(g["pair"], g["white"], g["near"], g["kern"]) for g in row["gaps"]])
    print(TARGET.relative_to(ROOT), TARGET.stat().st_size)


if __name__ == "__main__":
    main()
