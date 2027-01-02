"""Vietnam UI Sign: capitals with every Vietnamese mark, at every width."""

import unicodedata
from itertools import combinations
from string import ascii_uppercase, digits, punctuation

import pytest
from conftest import SIGN_STATIC, SIGN_VARIABLE, load
from shapely.affinity import translate
from shapely.geometry import LinearRing, Polygon
from shapely.ops import unary_union
from test_spacing import Contours, outline

TONES = ["", "\u0300", "\u0301", "\u0303", "\u0309", "\u0323"]
VOWELS = [unicodedata.normalize("NFC", v + t) for v in "AĂÂEÊIOÔƠUƯY" for t in TONES]
LETTERS = [*VOWELS, *(c for c in ascii_uppercase + "Đ" if c not in VOWELS)]
MARKS = "“”‘’…–—«»·−×÷±°²³½©®™£¥€₫№→←↑↓"
SIGNS = punctuation + MARKS
WIDTHS = [100, 112, 125, 137, 150]
VARIABLE = load(SIGN_VARIABLE[0])
FONTS = [load(path) for path in SIGN_VARIABLE + SIGN_STATIC]
each = pytest.mark.parametrize("font", FONTS, ids=lambda font: font.path.stem)
at_widths = pytest.mark.parametrize("width", WIDTHS)


def shape(text, width, **features):
    VARIABLE.hb.set_variations({"wdth": width})
    return VARIABLE.shape(text, **features)


def shapes(characters, width):
    glyphs = VARIABLE.tt.getGlyphSet(location={"wdth": width})
    return {c: outline(glyphs, VARIABLE.cmap[ord(c)]) for c in characters}


def parts(drawn):
    return sorted(getattr(drawn, "geoms", [drawn]), key=lambda part: part.bounds[1])


@each
def test_has_every_letter_and_sign(font):
    missing = [c for c in [*LETTERS, *digits, *SIGNS, " ", "\u00a0"] if ord(c) not in font.cmap]
    assert missing == []


@each
def test_small_letters_type_capitals(font):
    for letter in LETTERS:
        assert font.cmap[ord(letter.lower())] == font.cmap[ord(letter)], letter


@each
def test_decomposed_text_looks_like_composed_text(font):
    for letter in VOWELS:
        assert font.shape(unicodedata.normalize("NFD", letter)) == font.shape(letter), letter


@each
def test_has_marks_for_text_typed_apart(font):
    """HarfBuzz joins letter and mark by itself; Apple's engine needs both in the font."""
    joined = {
        (first, *ligature.Component): ligature.LigGlyph
        for lookup in font.tt["GSUB"].table.LookupList.Lookup
        for table in lookup.SubTable
        if hasattr(table, "ligatures")
        for first, ligatures in table.ligatures.items()
        for ligature in ligatures
    }
    for letter in VOWELS:
        typed = unicodedata.normalize("NFD", letter)
        names = tuple(font.cmap[ord(c)] for c in typed)
        if len(names) > 1:
            assert joined[names] == font.cmap[ord(letter)], letter


@each
def test_tells_windows_it_has_vietnamese(font):
    pages = font.tt["OS/2"].ulCodePageRange1
    assert pages & 1 and pages & 1 << 8


@each
def test_stays_in_the_line_of_the_sans(font):
    hhea, os2 = font.tt["hhea"], font.tt["OS/2"]
    assert (hhea.ascent, hhea.descent, hhea.lineGap) == (1000, -265, 0)
    assert (os2.sTypoAscender, os2.sTypoDescender, os2.sCapHeight) == (1000, -265, 730)
    assert font.tt["head"].yMax <= min(1000, os2.usWinAscent)
    assert font.tt["head"].yMin >= max(-265, -os2.usWinDescent)


@at_widths
def test_marks_touch_neither_the_letter_nor_each_other(width):
    for letter, drawn in shapes(VOWELS, width).items():
        marks = [m for m in unicodedata.normalize("NFD", letter)[1:] if m != "\u031b"]
        pieces = parts(drawn)
        assert len(pieces) == 1 + len(marks), letter
        if marks:
            assert min(a.distance(b) for a, b in combinations(pieces, 2)) >= 14, letter


@at_widths
def test_the_circumflex_stays_over_the_letter(width):
    drawn = shapes(VOWELS, width)

    def middle(letter):
        left, _, right, _ = parts(drawn[letter])[1].bounds
        return (left + right) / 2

    for plain in "ÂÊÔ":
        for tone in TONES[1:5]:
            letter = unicodedata.normalize("NFC", plain + tone)
            assert abs(middle(letter) - middle(plain)) <= 2, letter


def inked(name, width):
    """The glyph as it is filled, its counters open."""
    glyphs = VARIABLE.tt.getGlyphSet(location={"wdth": width})
    pen = Contours(glyphs)
    glyphs[name].draw(pen)
    rings = [LinearRing(c) for c in pen.contours if len(c) > 2]
    # TrueType: outer contours run clockwise, counters the other way.
    counters = [Polygon(r) for r in rings if r.is_ccw]
    filled = []
    for shape in (Polygon(r).buffer(0) for r in rings if not r.is_ccw):
        inside = [c for c in counters if shape.buffer(1).contains(c)]
        filled.append(shape.difference(unary_union(inside)))
    return unary_union(filled)


@at_widths
def test_hooks_and_bowls_stay_open(width):
    """No slit narrower than 20 units, which would clog in print and on screen."""
    characters = "ỈBCDGOPQRS0235689&@₫€£©®?"
    for character in characters:
        shape = inked(VARIABLE.cmap[ord(character)], width)
        slits = shape.buffer(10, join_style="mitre").buffer(-10, join_style="mitre")
        lost = max((p.area for p in parts(slits.difference(shape.buffer(0.5)))), default=0)
        assert lost < 60, (character, lost)


@at_widths
def test_punctuation_tucks_under_open_letters(width):
    def width_of(text):
        return sum(glyph[1] for glyph in shape(text, width))

    for pair in ("T.", "T,", "P.", "V,", "Y.", "F.", "7.", "L’", "T-"):
        assert width_of(pair) <= sum(map(width_of, pair)) - 20, pair
    assert width_of("H.") == width_of("H") + width_of(".")


@at_widths
def test_no_pair_touches(width):
    characters = [*LETTERS, *digits, *".,:;!?-–()/“”‘’\"'&%₫"]
    drawn = shapes(characters, width)
    found = {}
    for a in characters:
        for b in characters:
            advance = shape(a + b, width)[0][1]
            right = translate(drawn[b], advance)
            if right.bounds[0] - drawn[a].bounds[2] >= 16:
                continue
            distance = drawn[a].distance(right)
            if distance < 14:
                found[a + b] = round(distance, 1)
    assert found == {}


@at_widths
def test_tabular_figures_share_one_width(width):
    assert len({glyph[1] for glyph in shape(digits, width, tnum=True)}) == 1
    assert len({glyph[1] for glyph in shape(digits, width)}) > 1


def test_gets_wider_with_the_axis():
    widths = [sum(g[1] for g in shape("PHỐ HÀNG BẠC 36", width)) for width in WIDTHS]
    assert widths == sorted(set(widths))
    assert 1.35 < widths[-1] / widths[0] < 1.6


def test_names_and_widths():
    styles = {"Regular": 5, "Expanded": 7, "ExtraExpanded": 8}
    assert {path.stem for path in SIGN_STATIC} == {f"VietnamUISign-{style}" for style in styles}
    for font in FONTS:
        names = font.tt["name"]
        assert names.getBestFamilyName() == "Vietnam UI Sign"
        assert "SIL Open Font License" in names.getDebugName(13)
    for path in SIGN_STATIC:
        tt = load(path).tt
        assert tt["name"].getDebugName(6) == path.stem
        assert tt["OS/2"].usWidthClass == styles[path.stem.split("-")[1]]
    names = VARIABLE.tt["name"]
    instances = [names.getDebugName(i.postscriptNameID) for i in VARIABLE.tt["fvar"].instances]
    assert instances == [f"VietnamUISign-{style}" for style in styles]
