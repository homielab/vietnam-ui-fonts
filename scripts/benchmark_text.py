# /// script
# requires-python = ">=3.12"
# dependencies = ["brotli", "fonttools", "numpy", "pillow", "shapely", "uharfbuzz"]
# ///
"""Measure Vietnam UI Sans and Vietnam UI Serif against other fonts with Vietnamese.

uv run scripts/build.py --variable              first, the fonts to measure
uv run scripts/benchmark_text.py sans           print the results (about a minute)
uv run scripts/benchmark_text.py serif --write  also write documentation/benchmark-serif.md, .json

The method and the pinned downloads are those of benchmark.py. Fonts with an axis of size are
measured at the size a browser picks for the text.
"""

import argparse
import io
import json
import unicodedata
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import uharfbuzz as hb
from benchmark import BASES, ROOT, TONES, Measure, apart, fetch
from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from shapely.affinity import translate
from shapely.geometry import Polygon
from shapely.ops import unary_union

OURS = {"sans": "Vietnam UI Sans", "serif": "Vietnam UI Serif"}
BUILT = {"sans": "VietnamUISans[wght].ttf", "serif": "VietnamUISerif[opsz,wght].ttf"}
OTHERS = {
    "sans": {
        "Be Vietnam Pro": (
            "bevietnampro/BeVietnamPro-Regular.ttf",
            "bevietnampro/BeVietnamPro-Bold.ttf",
        ),
        "Inter": ("inter/Inter%5Bopsz,wght%5D.ttf",),
        "Roboto": ("roboto/Roboto%5Bwdth,wght%5D.ttf",),
        "Open Sans": ("opensans/OpenSans%5Bwdth,wght%5D.ttf",),
        "Noto Sans": ("notosans/NotoSans%5Bwdth,wght%5D.ttf",),
        "Montserrat": ("montserrat/Montserrat%5Bwght%5D.ttf",),
    },
    "serif": {
        "Literata": ("literata/Literata%5Bopsz,wght%5D.ttf",),
        "Source Serif 4": ("sourceserif4/SourceSerif4%5Bopsz,wght%5D.ttf",),
        "Noto Serif": ("notoserif/NotoSerif%5Bwdth,wght%5D.ttf",),
        "Newsreader": ("newsreader/Newsreader%5Bopsz,wght%5D.ttf",),
        "EB Garamond": ("ebgaramond/EBGaramond%5Bwght%5D.ttf",),
        "Alegreya": ("alegreya/Alegreya%5Bwght%5D.ttf",),
    },
}
SIZES = (12, 13, 14, 16, 18, 20)
VOWELS = [unicodedata.normalize("NFC", v + t) for v in "aăâeêioôơuưy" for t in TONES]
CONSONANTS = "bcdđghklmnpqrstvx"
PAIRS = [
    *(a + b for a in VOWELS + [v.upper() for v in VOWELS] for b in "”’\"'?!)]},.:;…"),
    *(a + b for a in CONSONANTS + CONSONANTS.upper() for b in VOWELS),
    *(a + b for a in "“‘\"'([{" for b in VOWELS + [v.upper() for v in VOWELS]),
    *(a + b for a in VOWELS for b in "cghnmpt"),
]
MEASURES = {
    "vietnamese": Measure("Vietnamese letters in the font, of 147", "", "more"),
    "characters": Measure("Characters in the font", "", "more"),
    "weights": Measure("Weights", "", "more"),
    "sizes": Measure("Drawn for small text and for titles", "", ""),
    "x_height": Measure("Height of small letters", "‰ of the size", "more"),
}
for weight, name in ((400, "Regular"), (700, "Bold")):
    MEASURES[f"touch_{weight}"] = Measure(
        f"Vietnamese pairs that touch, {name}, of {len(PAIRS)}", "", "less"
    )
    for part, label in (("lower", "small letters"), ("upper", "capitals")):
        for size in SIZES:
            MEASURES[f"tones_{weight}_{part}_{size}"] = Measure(
                f"Vietnamese, {label}, {name}, {size} px", "pixels", "more", 2
            )


class Outline(BasePen):
    def __init__(self, glyphs):
        super().__init__(glyphs)
        self.contours = []

    def _moveTo(self, point):
        self.contours.append([point])

    def _lineTo(self, point):
        self.contours[-1].append(point)

    def _qCurveToOne(self, control, end):
        start = self.contours[-1][-1]
        for t in (0.25, 0.5, 0.75, 1):
            a, b, c = (1 - t) ** 2, 2 * t * (1 - t), t * t
            self.contours[-1].append(
                tuple(a * p + b * q + c * r for p, q, r in zip(start, control, end))
            )


def set_at(paths: list[Path], weight: int, pixels: float) -> bytes:
    if len(paths) > 1:  # one file per weight
        return next(p for p in paths if TTFont(p)["OS/2"].usWeightClass == weight).read_bytes()
    font = TTFont(paths[0])
    place = {axis.axisTag: axis.defaultValue for axis in font["fvar"].axes} | {"wght": weight}
    if "opsz" in place:
        axis = next(axis for axis in font["fvar"].axes if axis.axisTag == "opsz")
        place["opsz"] = min(max(pixels, axis.minValue), axis.maxValue)
    data = io.BytesIO()
    instantiateVariableFont(font, place).save(data)
    return data.getvalue()


def touching(data: bytes) -> int:
    """Pairs with less than a hundredth of the size between their inks."""
    font = TTFont(io.BytesIO(data))
    glyphs, cmap, em = font.getGlyphSet(), font.getBestCmap(), font["head"].unitsPerEm
    shaper = hb.Font(hb.Face(data))
    inks = {}
    for character in set("".join(PAIRS)):
        pen = Outline(glyphs)
        glyphs[cmap[ord(character)]].draw(pen)
        inks[character] = unary_union([Polygon(c).buffer(0) for c in pen.contours if len(c) > 2])
    count = 0
    for pair in PAIRS:
        buffer = hb.Buffer()
        buffer.add_str(pair)
        buffer.guess_segment_properties()
        hb.shape(shaper, buffer, {})
        if len(buffer.glyph_infos) != 2:
            continue
        advance = buffer.glyph_positions[0].x_advance
        left, right = inks[pair[0]], inks[pair[1]]
        if right.bounds[0] + advance - left.bounds[2] < em / 100:
            count += left.distance(translate(right, advance)) < em / 100
    return count


def measure(name: str, paths: list[Path]) -> tuple[str, dict]:
    font = TTFont(paths[0])
    cmap, em = font.getBestCmap(), font["head"].unitsPerEm
    axes = {axis.axisTag: axis for axis in font["fvar"].axes} if "fvar" in font else {}
    letters = [
        [unicodedata.normalize("NFC", b + t) for b in group for t in TONES]
        for group in BASES + [group.upper() for group in BASES]
    ]
    result = {
        "vietnamese": sum(ord(c) in cmap for g in [*letters, list("đĐ₫")] for c in g),
        "characters": len(cmap),
        # Be Vietnam Pro: nine files
        "weights": int(axes["wght"].maxValue - axes["wght"].minValue) // 100 + 1 if axes else 9,
        "sizes": int("opsz" in axes),
        "x_height": round(font["OS/2"].sxHeight / em * 1000),
    }
    for weight in (400, 700):
        result[f"touch_{weight}"] = touching(set_at(paths, weight, 16))
        for size in SIZES:
            data = set_at(paths, weight, size)
            for part, groups in (("lower", letters[:6]), ("upper", letters[6:])):
                result[f"tones_{weight}_{part}_{size}"] = round(apart(data, size, groups)[0], 2)
    return name, result


def table(results: dict[str, dict]) -> list[str]:
    lines = ["| | " + " | ".join(results) + " |", "| --- |" + " ---: |" * len(results)]
    for key, item in MEASURES.items():
        values = [result[key] for result in results.values()]
        best = {"more": max, "less": min}.get(item.better, lambda _: None)(values)
        cells = []
        for value in values:
            text = f"{value:.{item.digits}f}" if key != "sizes" else ("yes" if value else "no")
            cells.append(f"**{text}**" if value == best else text)
        title = f"{item.title} ({item.unit})" if item.unit else item.title
        lines.append(f"| {title} | " + " | ".join(cells) + " |")
    return lines


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("family", choices=OURS)
    parser.add_argument("--write", action="store_true", help="write documentation/benchmark-*")
    options = parser.parse_args()
    built = ROOT / "fonts" / "variable" / BUILT[options.family]
    if not built.exists():
        raise SystemExit("No font to measure: run `uv run scripts/build.py --variable` first")
    families = {OURS[options.family]: [built]}
    for name, paths in OTHERS[options.family].items():
        families[name] = [fetch(path) for path in paths]
    with ProcessPoolExecutor() as pool:
        results = dict(pool.map(measure, families, families.values()))
    text = "\n".join(
        [
            f"# Benchmark of the {options.family}",
            "",
            f"Written by `uv run scripts/benchmark_text.py {options.family} --write`. Best in bold."
            + " In pixels: how much ink a letter differs from the one it is most like, mean over all"
            + " letters.",
            "",
            *table(results),
            "",
        ]
    )
    print(text)
    if options.write:
        folder = ROOT / "documentation"
        (folder / f"benchmark-{options.family}.md").write_text(text)
        data = json.dumps(results, ensure_ascii=False, indent=2) + "\n"
        (folder / f"benchmark-{options.family}.json").write_text(data)


if __name__ == "__main__":
    main()
