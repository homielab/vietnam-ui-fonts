"""Vietnam UI Sign: capitals with every Vietnamese mark, at every width."""

import unicodedata
from itertools import combinations
from string import ascii_uppercase, digits, punctuation

import pytest
from conftest import SIGN_STATIC, SIGN_VARIABLE, load
from shapely.affinity import translate
from test_spacing import outline

TONES = ["", "\u0300", "\u0301", "\u0303", "\u0309", "\u0323"]
VOWELS = [unicodedata.normalize("NFC", v + t) for v in "AĂÂEÊIOÔƠUƯY" for t in TONES]
LETTERS = [*VOWELS, *(c for c in ascii_uppercase + "Đ" if c not in VOWELS)]
MARKS = "“”‘’…–—«»·−×÷°€₫№→←↑↓"
SIGNS = punctuation.replace("`", "") + MARKS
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


def test_names():
    assert [path.stem for path in SIGN_STATIC] == [
        "VietnamUISign-Expanded",
        "VietnamUISign-ExtraExpanded",
        "VietnamUISign-Regular",
    ]
    for font in FONTS:
        names = font.tt["name"]
        assert (names.getBestFamilyName()) == "Vietnam UI Sign"
        assert "SIL Open Font License" in names.getDebugName(13)
