"""Vietnam UI Mono NF: the Mono, and icons that fit its cells. Needs scripts/build_nerd.py."""

import pytest
from conftest import FONTS
from fontTools.ttLib import TTFont

NERD = sorted((FONTS / "nerd").glob("*.ttf"))
pytestmark = pytest.mark.skipif(not NERD, reason="run scripts/build_nerd.py first")
CELL, BOTTOM, TOP = 600, -348, 1068
# One of each set, from the cheat sheet of Nerd Fonts
SETS = [0xE000, 0xE0B4, 0xE200, 0xE300, 0xE5FA, 0xE700, 0xEA60, 0xEE00, 0xF015, 0xF300, 0xF400]
SETS += [0x23FB, 0x276C, 0xF0001, 0xF1AF0]


@pytest.fixture(scope="module", params=NERD, ids=lambda path: path.stem)
def fonts(request):
    plain = FONTS / "ttf" / request.param.name.replace("MonoNF", "Mono")
    return TTFont(request.param), TTFont(plain)


def box(font, code):
    glyph = font["glyf"][font.getBestCmap()[code]]
    return glyph.xMin, glyph.yMin, glyph.xMax, glyph.yMax


def outline(font, code):
    name = font.getBestCmap()[code]
    points, ends, flags = font["glyf"][name].getCoordinates(font["glyf"])
    return list(points), list(ends), list(flags), font["hmtx"][name]


def icons(nerd, plain):
    return sorted(set(nerd.getBestCmap()) - set(plain.getBestCmap()))


def test_letters_are_those_of_the_mono(fonts):
    nerd, plain = fonts
    assert nerd.getGlyphOrder()[:1] == plain.getGlyphOrder()[:1]
    new, old = nerd.getBestCmap(), plain.getBestCmap()
    assert set(old) <= set(new)
    for code in old:
        a, b = nerd.getGlyphID(new[code]), plain.getGlyphID(old[code])
        assert a == b, hex(code)
        assert outline(nerd, code) == outline(plain, code), hex(code)
    assert (nerd["hhea"].ascent, nerd["hhea"].descent) == (1020, -300)


def test_every_set_is_there_in_one_cell(fonts):
    nerd, plain = fonts
    cmap = nerd.getBestCmap()
    assert len(icons(nerd, plain)) > 10_000
    assert all(code in cmap for code in SETS)
    assert {nerd["hmtx"][cmap[code]][0] for code in icons(nerd, plain)} == {CELL}


def test_icons_stay_in_the_line(fonts):
    for code in icons(*fonts):
        _, bottom, right, top = box(fonts[0], code)
        assert bottom >= BOTTOM and top <= TOP and right <= 2 * CELL + 1, hex(code)


@pytest.mark.parametrize("code", [0xE0B0, 0xE0B4, 0xE0B6, 0xE0BC, 0xE0C0, 0xEE01])
def test_separators_leave_no_gap(fonts, code):
    left, bottom, right, top = box(fonts[0], code)
    assert bottom <= BOTTOM + 1 and top >= TOP - 1
    assert left <= -20 or right >= CELL + 20


def test_it_installs_beside_the_mono(fonts):
    nerd, plain = fonts
    for name in (1, 4, 6):
        assert nerd["name"].getDebugName(name) != plain["name"].getDebugName(name)
    family = nerd["name"].getBestFamilyName()
    assert family == "Vietnam UI Mono NF"
    assert len(nerd["name"].getDebugName(1)) <= 31  # older Windows apps
