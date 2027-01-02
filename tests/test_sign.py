"""Vietnam UI Sign: capitals with every Vietnamese mark, at every width."""

import json
import math
import re
import unicodedata
from itertools import combinations
from string import ascii_uppercase, digits, punctuation

import pytest
from conftest import FONTS as FOLDER
from conftest import SIGN_STATIC, SIGN_VARIABLE, load
from fontTools.ttLib import TTFont
from shapely.affinity import translate
from shapely.geometry import LinearRing, Polygon
from shapely.ops import unary_union
from test_languages import ALPHABETS
from test_spacing import Contours, outline

ROOT = FOLDER.parent
TONES = ["", "\u0300", "\u0301", "\u0303", "\u0309", "\u0323"]
VOWELS = [unicodedata.normalize("NFC", v + t) for v in "AĂÂEÊIOÔƠUƯY" for t in TONES]
LETTERS = [*VOWELS, *(c for c in ascii_uppercase + "Đ" if c not in VOWELS)]
MARKS = "′″“”‘’…–—«»·−×÷±°²³½©®™£¥€₫№→←↑↓"
SIGNS = punctuation + MARKS
PAGES = {  # everything Western and Vietnamese Windows can type
    c for page in ("cp1252", "cp1258") for c in bytes(range(32, 256)).decode(page, "ignore")
} - {"\x7f"}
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
    missing = [
        c
        for c in [*LETTERS, *digits, *SIGNS, *PAGES, *"ĬŎĔŬǍǏǑǓİı\u202f"]
        if ord(c) not in font.cmap
    ]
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


def inked(name, width, glyphs=None):
    """The glyph as it is filled, its counters open."""
    glyphs = glyphs or VARIABLE.tt.getGlyphSet(location={"wdth": width})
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
    characters = "ỈBCDGOPQRS0235689&@₫€£©®?§¢¤‰"
    for character in characters:
        shape = inked(VARIABLE.cmap[ord(character)], width)
        slits = shape.buffer(10, join_style="mitre").buffer(-10, join_style="mitre")
        lost = max((p.area for p in parts(slits.difference(shape.buffer(0.5)))), default=0)
        assert lost < 60, (character, lost)


def splinters(shape):
    """Sharp corners less than 11 units apart: a stroke that ends just outside another."""
    for part in parts(shape):
        for ring in (part.exterior, *part.interiors):
            points = list(ring.simplify(0.6).coords)[:-1]
            sharp = []
            for before, here, after in zip(points[-1:] + points, points, points[1:] + points[:1]):
                way_in = math.atan2(here[1] - before[1], here[0] - before[0])
                way_out = math.atan2(after[1] - here[1], after[0] - here[0])
                if abs(math.remainder(way_out - way_in, math.tau)) > math.radians(38):
                    sharp.append(here)
            for first, second in zip(sharp, sharp[1:] + sharp[:1]):
                if 0 < math.dist(first, second) < 11:
                    yield first


@at_widths
def test_strokes_end_inside_each_other(width):
    found = {}
    for character in [*LETTERS, *digits, *SIGNS, *"ÆŒØÇÅÞĬǓİ¢¤§¶†‡ƒµ‰¬"]:
        if corners := list(splinters(inked(VARIABLE.cmap[ord(character)], width))):
            found[character] = corners
    assert found == {}


@at_widths
def test_letters_follow_a_horn_closely(width):
    """CỬA and MƯA stay one word."""
    drawn = shapes("ƠƯẢHA", width)
    usual = drawn["H"].distance(translate(drawn["A"], shape("HA", width)[0][1]))
    for first in "ƠƯ":
        for second in "AẢ":
            advance = shape(first + second, width)[0][1]
            assert drawn[first].distance(translate(drawn[second], advance)) < usual + 62, first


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


@each
def test_covers_the_languages_of_the_sans(font):
    letters = {c for alphabet in ALPHABETS.values() for c in alphabet + alphabet.upper()}
    assert sorted(c for c in letters if ord(c) not in font.cmap) == []
    assert [
        c
        for c in "\u2009\u200a\u2002\u2003\u2007\u2008\u2012\u2015≠≤≥≈⁄"
        if ord(c) not in font.cmap
    ] == []
    figure = font.shape("0\u2007\u2012", tnum=True)
    assert len({glyph[1] for glyph in figure}) == 1


NOTICES = "↔↕↖↗↘↙■□▲▼▶◀◆◇○●★☆✓✕✗☐☑☒⁰⁴⁵⁶⁷⁸⁹₀₁₂₃₄₅₆₇₈₉⅓⅔⅛⅜⅝⅞℃℉₩₱₽₭฿₹Ω∞⋯ĦŦŴŶẀẂẄĊĠ\u200b"


@each
def test_has_the_signs_of_notices_and_price_boards(font):
    assert [c for c in NOTICES if ord(c) not in font.cmap] == []
    glyphs = font.tt.getGlyphSet()
    marks = font.tt["GDEF"].table.GlyphClassDef.classDefs
    for c in NOTICES[:-1]:
        name = font.cmap[ord(c)]
        assert marks.get(name) != 3, c  # Ω is a letter, not an accent
        assert glyphs[name].width > 0, c
    ink = font.tt["glyf"]
    assert all(
        -265 <= ink[font.cmap[ord(c)]].yMin and ink[font.cmap[ord(c)]].yMax <= 1000
        for c in NOTICES[:-1]
    )


@at_widths
def test_letters_of_other_languages_touch_nothing(width):
    added = sorted(
        {c.upper() for alphabet in ALPHABETS.values() for c in alphabet} - set(LETTERS) - {"SS"}
    )
    drawn = shapes([*added, *ascii_uppercase], width)
    found = {}
    for a, b in [(a, b) for a in added for b in drawn] + [
        (a, b) for a in ascii_uppercase for b in added
    ]:
        right = translate(drawn[b], shape(a + b, width)[0][1])
        if right.bounds[0] - drawn[a].bounds[2] < 16 and drawn[a].distance(right) < 14:
            found[a + b] = round(drawn[a].distance(right), 1)
    assert found == {}


def test_wide_letters_close_up_like_narrow_ones():
    """TÂY and LÝ are one word at every width: kerning grows with the letters."""

    def white(pair, width):
        drawn = shapes(pair, width)
        return drawn[pair[0]].distance(translate(drawn[pair[1]], shape(pair, width)[0][1]))

    for pair in ("TA", "AV", "AY", "LY", "LT", "VA", "PA"):
        narrow, wide = (white(pair, width) / white("HH", width) for width in (100, 150))
        assert wide < narrow * 1.15, pair
    for width in WIDTHS:  # the 4 keeps its corner off the foot before it
        assert white("24", width) >= 17 and white("L4", width) >= 17


@at_widths
def test_tabular_figures_share_one_width(width):
    assert len({glyph[1] for glyph in shape(digits, width, tnum=True)}) == 1
    assert len({glyph[1] for glyph in shape(digits, width)}) > 1


def test_gets_wider_with_the_axis():
    widths = [sum(g[1] for g in shape("PHỐ HÀNG BẠC 36", width)) for width in WIDTHS]
    assert widths == sorted(set(widths))
    assert 1.35 < widths[-1] / widths[0] < 1.6


def test_names_and_widths():
    styles = {"Regular": 5, "Expanded": 7, "Wide": 8}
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
    assert instances == [
        "VietnamUISign-Regular",  # the default has the name of the font
        "VietnamUISignRoman-Expanded",
        "VietnamUISignRoman-Wide",
    ]
    assert [i.coordinates["wdth"] for i in VARIABLE.tt["fvar"].instances] == [100, 125, 150]


def test_web_package_has_the_whole_font():
    folder = ROOT / "packages" / "sign"
    css = (folder / "index.css").read_text()
    assert "font-weight: 1 1000;" in css and "font-stretch: 100% 150%;" in css
    web = TTFont(folder / re.search(r"url\('\./(.+?)'\)", css)[1])
    assert web.getBestCmap() == VARIABLE.cmap
    version = json.loads((ROOT / "package.json").read_text())["version"]
    assert json.loads((folder / "package.json").read_text())["version"] == version
    major, minor, patch = map(int, version.split("."))
    assert VARIABLE.tt["name"].getDebugName(5) == f"Version {major}.{minor:02d}{patch}"


def test_describes_its_styles():
    stat = VARIABLE.tt["STAT"].table
    tags = [axis.AxisTag for axis in stat.DesignAxisRecord.Axis]
    names = VARIABLE.tt["name"]
    values = {
        (tags[v.AxisIndex], v.Value): names.getDebugName(v.ValueNameID)
        for v in stat.AxisValueArray.AxisValue
    }
    assert values == {
        ("wdth", 100): "Normal",
        ("wdth", 125): "Expanded",
        ("wdth", 150): "Wide",
        ("wght", 400): "Regular",
    }
    for font in FONTS:
        assert font.tt["OS/2"].usWeightClass == 400
        assert font.tt["head"].fontRevision == VARIABLE.tt["head"].fontRevision


@pytest.mark.parametrize("path", SIGN_STATIC, ids=lambda path: path.stem)
def test_statics_match_the_variable_font(path):
    font = load(path)
    width = {"Regular": 100, "Expanded": 125, "Wide": 150}[path.stem.split("-")[1]]
    place = {"wdth": width}
    assert font.cmap == VARIABLE.cmap
    fixed, varied = font.tt.getGlyphSet(), VARIABLE.tt.getGlyphSet(location=place)
    for name in font.tt.getGlyphOrder():
        assert abs(fixed[name].width - varied[name].width) <= 1, name
        one, other = inked(name, width, font.tt.getGlyphSet()), inked(name, width)
        assert one.symmetric_difference(other).buffer(-1.5).area < 150, name  # rounding
    for pair in ("AV", "TA", "LY", "ƠA", "P.", "7:", "ĐÀ", "T-"):
        for one, other in zip(font.shape(pair), shape(pair, width)):
            assert one[0] == other[0] and abs(one[1] - other[1]) <= 1, pair


def test_statics_are_not_hinted():
    """The hinter flattens the tilde into a macron at small sizes."""
    for path in SIGN_STATIC:
        assert "fpgm" not in load(path).tt


@at_widths
def test_contours_do_not_cross_themselves(width):
    glyphs = VARIABLE.tt.getGlyphSet(location={"wdth": width})
    found = []
    for name in VARIABLE.tt.getGlyphOrder():
        pen = Contours(glyphs)
        glyphs[name].draw(pen)
        found += [name for c in pen.contours if not LinearRing(c).is_valid]
    assert found == []


@each
def test_loose_marks_sit_on_any_letter(font):
    """V́ or M̃ has no glyph of its own."""
    font.hb.set_variations({"wdth": 100} if "fvar" in font.tt else {})
    marks = font.tt["GDEF"].table.GlyphClassDef.classDefs
    for mark in "\u0300\u0301\u0302\u0303\u0306\u0307\u0308\u0309\u030a\u030c\u0323\u031b":
        name = font.cmap[ord(mark)]
        assert marks[name] == 3
        ink = font.tt["glyf"][name]
        assert ink.xMax > ink.xMin
        for letter in "MVX":  # T with a caron is a letter of its own
            base, placed = font.shape(letter + mark)
            assert placed[0] == name
            if mark != "\u031b":
                middle = base[1] + placed[2] + (ink.xMin + ink.xMax) / 2
                assert abs(middle - base[1] / 2) <= 40, (letter, mark)
