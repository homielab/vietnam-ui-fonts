"""Vietnam UI Serif: beside the Sans, clear accents, and light files for the web."""

import json
import re
import tomllib
import unicodedata
from itertools import combinations

import pytest
from conftest import FONTS, SERIF_STATIC, SERIF_VARIABLE, VARIABLE, load
from fontTools.ttLib import TTFont
from shapely.affinity import translate
from test_languages import ALPHABETS
from test_mono import cuts, parts
from test_spacing import PAIRS, Contours, language_pairs
from test_spacing import outline as filled
from test_vietnamese import LETTERS

from shapely.geometry import Polygon  # isort: skip
from shapely.ops import unary_union  # isort: skip

ROOT = FONTS.parent
PACKAGE = ROOT / "packages" / "serif"
WEIGHTS = [200, 300, 400, 550, 700, 900]
SIZES = [7, 12, 36, 72]
VIETNAMESE = [unicodedata.normalize("NFC", letter) for letter in LETTERS] + list("đĐ₫")


def glyphs_at(font, weight, size):
    font.hb.set_variations({"wght": weight, "opsz": size})
    return font.tt.getGlyphSet(location={"wght": weight, "opsz": size})


def solid(glyphs, name):
    """The glyph with its counters open."""
    pen = Contours(glyphs)
    glyphs[name].draw(pen)
    rings = [Polygon(c).buffer(0) for c in pen.contours if len(c) > 2]
    ink = unary_union([r for r, c in zip(rings, pen.contours) if not Polygon(c).exterior.is_ccw])
    return ink.difference(
        unary_union([r for r, c in zip(rings, pen.contours) if Polygon(c).exterior.is_ccw])
    )


# --- Beside the Sans ---


def test_lines_and_letters_are_as_tall_as_in_the_sans(serif):
    sans = load(VARIABLE[0]).tt
    for table, names in {
        "hhea": ("ascent", "descent", "lineGap"),
        "OS/2": ("sTypoAscender", "sTypoDescender", "sTypoLineGap"),
    }.items():
        for name in names:
            assert getattr(serif.tt[table], name) == getattr(sans[table], name), name
    assert abs(serif.tt["OS/2"].sxHeight - sans["OS/2"].sxHeight) <= 11
    assert abs(serif.tt["OS/2"].sCapHeight - sans["OS/2"].sCapHeight) <= 10
    x = serif.tt["glyf"][serif.cmap[ord("x")]]
    assert x.yMax == pytest.approx(530, abs=26)


def test_has_every_character_of_the_sans(serif):
    missing = set(load(VARIABLE[0]).cmap) - set(serif.cmap) - {0x0D}
    assert [chr(code) for code in missing] == []


def test_windows_does_not_clip_any_letter(serif):
    os2, head = serif.tt["OS/2"], serif.tt["head"]
    assert head.yMax <= os2.usWinAscent and -head.yMin <= os2.usWinDescent


# --- Vietnamese ---


def test_decomposed_text_looks_like_composed_text(serif):
    for letter in VIETNAMESE:
        typed = serif.shape(unicodedata.normalize("NFD", letter))
        assert typed == serif.shape(letter), letter


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("weight", WEIGHTS)
def test_tones_stay_clear_of_the_circumflex_and_the_breve(serif_variable, weight, size):
    glyphs = glyphs_at(serif_variable, weight, size)
    for letter in "ấầẩẫắằẳẵếềểễốồổỗẤẦẨẪẮẰẲẴẾỀỂỄỐỒỔỖ":
        shapes = parts(solid(glyphs, serif_variable.cmap[ord(letter)]))
        assert len(shapes) == 3, letter
        assert min(a.distance(b) for a, b in combinations(shapes, 2)) >= 15, letter


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("weight", WEIGHTS)
def test_the_circumflex_stays_over_the_letter(serif_variable, weight, size):
    """Only the tone stands to one side: in ấ the circumflex is where it is in â."""
    glyphs = glyphs_at(serif_variable, weight, size)

    def circumflex(letter):
        shapes = parts(solid(glyphs, serif_variable.cmap[ord(letter)]))
        _, first, *_ = sorted(shapes, key=lambda shape: shape.bounds[1])
        left, _, right, _ = first.bounds
        return (left + right) / 2

    for plain in "âêôÂÊÔ":
        for tone in "\u0300\u0301\u0309":
            letter = unicodedata.normalize("NFC", plain + tone)
            assert abs(circumflex(letter) - circumflex(plain)) <= 15, letter


def touching(font, pairs, weight, size, gap=13):
    glyphs = glyphs_at(font, weight, size)
    names = {c: font.shape(c)[0][0] for c in set("".join(pairs))}
    shapes = {c: filled(glyphs, name) for c, name in names.items()}
    found = {}
    for pair in pairs:
        shaped = font.shape(pair)
        left, right = shapes[pair[0]], shapes[pair[1]]
        if len(shaped) != 2 or right.bounds[0] + shaped[0][1] - left.bounds[2] >= gap:
            continue
        distance = left.distance(translate(right, shaped[0][1]))
        if distance < gap:
            found[pair] = round(distance, 1)
    return found


@pytest.mark.parametrize("size", [7, 12, 24, 72])
@pytest.mark.parametrize("weight", [200, 400, 700, 900])
def test_no_vietnamese_letters_touch(serif_variable, weight, size):
    assert touching(serif_variable, PAIRS, weight, size) == {}


@pytest.mark.parametrize("weight", [400, 700])
@pytest.mark.parametrize("language", ALPHABETS)
def test_no_letters_of_other_languages_touch(serif_variable, language, weight):
    assert touching(serif_variable, language_pairs(ALPHABETS[language]), weight, 12) == {}


# --- One design from caption to title ---


@pytest.mark.parametrize("path", SERIF_VARIABLE, ids=lambda path: path.stem)
def test_axes_do_what_they_say(path):
    font = load(path)
    axes = {a.axisTag: (a.minValue, a.defaultValue, a.maxValue) for a in font.tt["fvar"].axes}
    assert axes == {"opsz": (7, 12, 72), "wght": (200, 400, 900)}
    stems = []
    for weight in (200, 300, 400, 500, 600, 700, 800, 900):
        shape = solid(glyphs_at(font, weight, 12), font.cmap[ord("H")])
        left, right = cuts(shape, y=200)[0]
        stems.append(right - left)
    assert stems == sorted(stems) and stems[-1] > 3 * stems[0]
    # Titles have thinner thins than captions: the bar of H.
    bars = []
    for size in (7, 12, 36, 72):
        shape = solid(glyphs_at(font, 400, size), font.cmap[ord("H")])
        low, high = cuts(shape, x=420)[0]
        bars.append(high - low)
    assert bars == sorted(bars, reverse=True) and bars[0] > 1.5 * bars[-1]


def test_figures_line_up_when_asked(serif):
    assert len({glyph[1] for glyph in serif.shape("0123456789", tnum=True)}) == 1
    names = {record.FeatureTag for record in serif.tt["GSUB"].table.FeatureList.FeatureRecord}
    assert {"tnum", "onum", "lnum", "smcp", "c2sc", "frac", "case", "zero"} <= names


def test_only_marks_have_no_width(serif):
    kinds = serif.tt["GDEF"].table.GlyphClassDef.classDefs
    flat = [n for n, (w, _) in serif.tt["hmtx"].metrics.items() if w == 0 and kinds.get(n) != 3]
    allowed = {serif.cmap.get(code) for code in (0xAD, 0x200B, 0x200C, 0x200D, 0xFEFF)}
    assert set(flat) - allowed - {n for n in flat if n in ("NULL", ".null")} == set()


def test_italic_has_letters_of_its_own():
    roman, italic = (
        next(f for f in map(load, SERIF_VARIABLE) if f.italic is slope) for slope in (False, True)
    )
    assert roman.cmap.keys() == italic.cmap.keys()
    for letter in "aefkvwz":
        one, two = (len(f.tt["glyf"][f.cmap[ord(letter)]].coordinates) for f in (roman, italic))
        assert one != two, letter


# --- Files ---


def test_styles_and_names():
    assert len(SERIF_VARIABLE) == 2 and len(SERIF_STATIC) == 16
    for path in SERIF_VARIABLE + SERIF_STATIC:
        name = load(path).tt["name"]
        assert (name.getDebugName(16) or name.getDebugName(1)) == "Vietnam UI Serif"
        assert "2017 The Literata Project Authors" in name.getDebugName(0)
        assert "2026 The Vietnam UI Serif Project Authors" in name.getDebugName(0)
        assert "SIL Open Font License" in name.getDebugName(13)
        assert "github.com/googlefonts/literata" in name.getDebugName(10)
        assert load(path).tt["OS/2"].fsType == 0
        others = [str(r) for r in name.names if r.nameID not in (0, 10)]
        assert not any("Literata" in text for text in others)


def faces(sheet: str) -> list[tuple[str, str, str]]:
    css = (PACKAGE / sheet).read_text()
    pattern = r"font-family: '(.+?)';\s+font-style: (\w+);.*?url\('\./(.+?)'\)"
    return re.findall(pattern, css, re.DOTALL)


def test_web_files_are_light_and_complete():
    full = set(load(SERIF_VARIABLE[0]).cmap)
    for sheet, family in (
        ("index.css", "Vietnam UI Serif"),
        ("display.css", "Vietnam UI Serif Display"),
    ):
        found = faces(sheet)
        assert [f[:2] for f in found if "fallback" not in f[0].lower()] == [
            (family, "normal"), (family, "normal"), (family, "italic"), (family, "italic")
        ]  # fmt: skip
        for rest, latin in (found[:2], found[2:4]):
            covered = [set(TTFont(PACKAGE / f[2]).getBestCmap()) for f in (rest, latin)]
            assert covered[0] | covered[1] == full
            assert {ord(c) for c in VIETNAMESE} <= covered[1]
            assert (PACKAGE / latin[2]).stat().st_size < 125_000
            assert [a.axisTag for a in TTFont(PACKAGE / latin[2])["fvar"].axes] == ["wght"]
    assert len(faces("full.css")) == 2
    assert "Vietnam UI Serif Fallback" in (PACKAGE / "index.css").read_text()


def test_version_matches():
    version = json.loads((PACKAGE / "package.json").read_text())["version"]
    assert version == tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"]
    major, minor, patch = version.split(".")
    for path in SERIF_VARIABLE:
        assert load(path).tt["name"].getDebugName(5) == f"Version {major}.{int(minor):02d}{patch}"
