"""Accents must not run into the next character."""

import unicodedata
from string import ascii_lowercase

import pytest
from conftest import VARIABLE, load
from fontTools.pens.basePen import BasePen
from shapely.affinity import translate
from shapely.geometry import MultiPolygon, Polygon
from shapely.ops import unary_union
from test_languages import ALPHABETS

TONES = ["", "\u0300", "\u0301", "\u0303", "\u0309", "\u0323"]
LETTERS = [unicodedata.normalize("NFC", v + t) for v in "aăâeêioôơuưy" for t in TONES]
CONSONANTS = "bcdđghklmnpqrstvx"
OPENING = "“‘\"'([{«/"
CLOSING = "”’\"'?!)]}»,.:;…/*"
CAPITALS = [letter.upper() for letter in LETTERS]
PAIRS = [
    *(a + b for a in LETTERS + CAPITALS for b in CLOSING),
    *(a + b for a in CONSONANTS + CONSONANTS.upper() for b in LETTERS),
    *(a + b for a in LETTERS for b in "cgnhmpt"),
    *(a + b for a in OPENING for b in [*LETTERS, *CAPITALS, "đ", "Đ"]),
    *(a + b for a in CONSONANTS.upper() for b in CAPITALS),
    *(a + b for a in CAPITALS for b in "CĐGNHMPT"),
    *("ưĩ", "ƯĨ"),
]
GAP = 16


class Contours(BasePen):
    def __init__(self, glyphs):
        super().__init__(glyphs)
        self.contours = []

    def _moveTo(self, point):
        self.contours.append([point])

    def _lineTo(self, point):
        self.contours[-1].append(point)

    def _qCurveToOne(self, control, end):
        start = self.contours[-1][-1]
        for t in (0.2, 0.4, 0.6, 0.8, 1):
            a, b, c = (1 - t) ** 2, 2 * t * (1 - t), t * t
            point = tuple(a * p + b * q + c * r for p, q, r in zip(start, control, end))
            self.contours[-1].append(point)


def outline(glyphs, name) -> MultiPolygon:
    pen = Contours(glyphs)
    glyphs[name].draw(pen)
    return unary_union([Polygon(c).buffer(0) for c in pen.contours if len(c) > 2])


def tight_pairs(font, weight, pairs=PAIRS, gap=GAP, **features) -> dict[str, float]:
    glyphs = font.tt.getGlyphSet(location={"wght": weight})
    shapes = {c: outline(glyphs, font.names(c, **features)[0]) for c in set("".join(pairs))}
    found = {}
    for pair in pairs:
        advance = font.shape(pair, weight, **features)[0][1]
        left, right = shapes[pair[0]], shapes[pair[1]]
        if right.bounds[0] + advance - left.bounds[2] < gap:
            distance = left.distance(translate(right, advance))
            if distance < gap:
                found[pair] = distance
    return found


@pytest.mark.parametrize("weight", [100, 200, 400, 550, 700, 900])
@pytest.mark.parametrize("path", VARIABLE, ids=lambda path: path.stem)
def test_accents_keep_clear_of_the_next_character(path, weight):
    assert tight_pairs(load(path), weight) == {}
    double_storey = [pair for pair in PAIRS if unicodedata.normalize("NFD", pair)[0] == "a"]
    assert tight_pairs(load(path), weight, double_storey, ss01=True) == {}
    apart = [pair for pair in PAIRS if set(unicodedata.normalize("NFD", pair)) & set("Il")]
    assert tight_pairs(load(path), weight, apart, ss02=True) == {}


def language_pairs(alphabet: str) -> list[str]:
    """The accented letters of a language next to its other letters, quotes and brackets."""
    lower = [letter for letter in alphabet if letter.isalpha()]
    upper = [letter.upper() for letter in lower if letter not in "ßı"]
    all_lower, all_upper = [*lower, *ascii_lowercase], [*upper, *ascii_lowercase.upper()]
    pairs = {
        *(a + b for a in lower + upper for b in all_lower + list(CLOSING)),
        *(a + b for a in all_lower + all_upper + list(OPENING) for b in lower),
        *(a + b for a in upper for b in all_upper),
        *(a + b for a in all_upper + list(OPENING) for b in upper),
    }
    return sorted(pairs)


@pytest.mark.parametrize("weight", [100, 200, 400, 700, 900])
@pytest.mark.parametrize("path", VARIABLE, ids=lambda path: path.stem)
@pytest.mark.parametrize("language", ALPHABETS)
def test_other_languages_keep_clear_too(language, path, weight):
    font, pairs = load(path), language_pairs(ALPHABETS[language])
    assert tight_pairs(font, weight, pairs) == {}
    apart = [pair for pair in pairs if font.names(pair, ss02=True) != font.names(pair)]
    assert tight_pairs(font, weight, apart, ss02=True) == {}


@pytest.mark.parametrize("weight", [100, 400, 700, 900])
@pytest.mark.parametrize("path", VARIABLE, ids=lambda path: path.stem)
def test_brackets_keep_clear_of_j(path, weight):
    assert tight_pairs(load(path), weight, ["(j", "{j"]) == {}


@pytest.mark.parametrize("path", VARIABLE, ids=lambda path: path.stem)
def test_comma_below_grows_with_the_weight(path):
    font = load(path)
    name = font.cmap[0x326]
    outlines = [
        outline(font.tt.getGlyphSet(location={"wght": weight}), name)
        for weight in (100, 400, 700, 900)
    ]
    areas = [shape.area for shape in outlines]
    assert areas == sorted(areas) and areas[-1] > 1.2 * areas[1]
    assert min(shape.bounds[1] for shape in outlines) >= font.tt["hhea"].descent
