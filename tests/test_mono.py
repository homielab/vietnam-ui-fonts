"""Vietnam UI Mono: exact cells, things that line up, and one look in every weight."""

import json
import re
import subprocess
import sys
import tomllib
import unicodedata
from itertools import combinations
from statistics import mean, median, pstdev
from string import ascii_lowercase, ascii_uppercase, digits

import pytest
from conftest import FONTS, MONO_STATIC, MONO_VARIABLE, VARIABLE, load
from fontTools.ttLib import TTFont
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union
from test_spacing import Contours
from test_vietnamese import LETTERS

ROOT = FONTS.parent
CELL, UP, DOWN, CAP, XH, AXIS = 600, 1020, -300, 730, 550, 330
WEIGHTS = [100, 200, 300, 400, 500, 600, 700, 800]
BOX = [chr(code) for code in range(0x2500, 0x25A0)]
PROMPT = [chr(code) for code in range(0xE0B0, 0xE0B4)]
VIETNAMESE = [unicodedata.normalize("NFC", letter) for letter in LETTERS] + list("đĐ₫")
SIGNS = "->", "=>", "<-", "<=", ">=", "==", "===", "!=", "!==", "<->", "|>"


def roman():
    return next(font for font in map(load, MONO_VARIABLE) if not font.italic)


def ink(font, name, weight):
    """The glyph as it prints: a counter opens the contour around it, not a stroke inside it."""
    glyphs = font.tt.getGlyphSet(location={"wght": weight})
    pen = Contours(glyphs)
    glyphs[name].draw(pen)
    rings = [Polygon(c) for c in pen.contours if len(c) > 2]
    solid = [r.buffer(0) for r in rings if not r.exterior.is_ccw]
    for hole in (r.buffer(0) for r in rings if r.exterior.is_ccw):
        solid = [s.difference(hole) if s.buffer(1).contains(hole) else s for s in solid]
    return unary_union(solid)


def draw(font, character, weight=400, **features):
    names = font.names(character, **features)
    assert len(names) == 1, character
    return ink(font, names[0], weight)


def parts(shape) -> list[Polygon]:
    return [p for p in getattr(shape, "geoms", [shape]) if isinstance(p, Polygon) and p.area > 1]


def cuts(shape, *, y=None, x=None) -> list[tuple[float, float]]:
    """Where a horizontal or vertical line runs through ink: [(from, to), ...]"""
    line = LineString([(-900, y), (1500, y)] if x is None else [(x, -900), (x, 1500)])
    found = shape.intersection(line)
    pieces = getattr(found, "geoms", [found])
    at = 0 if x is None else 1
    return sorted((p.bounds[at], p.bounds[at + 2]) for p in pieces if p.length > 0.5)


# --- Exact: every character is there, in a cell of the same width ---


def test_every_glyph_is_one_cell_wide(mono):
    widths = {name: advance for name, (advance, _) in mono.tt["hmtx"].metrics.items()}
    marks = {
        name for name, kind in mono.tt["GDEF"].table.GlyphClassDef.classDefs.items() if kind == 3
    }
    assert {n for n, w in widths.items() if w != CELL} == marks | {
        mono.cmap[0x200B],
        mono.cmap[0xFEFF],
    }
    assert all(widths[name] == 0 for name in marks)


def test_apps_see_a_monospaced_font(mono):
    assert mono.tt["post"].isFixedPitch == 1
    assert mono.tt["OS/2"].panose.bProportion == 9
    assert mono.tt["OS/2"].xAvgCharWidth == CELL
    assert mono.tt["hhea"].advanceWidthMax == CELL


def test_nothing_moves_a_character_off_the_grid(mono):
    features = {record.FeatureTag for record in mono.tt["GPOS"].table.FeatureList.FeatureRecord}
    assert features <= {"mark", "mkmk"}
    text = "AVATAR To. Tư” f(x) ẵ, 1/4 WAW" + " ".join(SIGNS)
    for on in ({}, {"calt": False}, {"ss01": True, "ss02": True, "case": True}):
        assert {glyph[1] for glyph in mono.shape(text, **on)} == {CELL}, on


def test_has_the_alphabets_of_other_coding_fonts(mono):
    letters = {
        *map(chr, range(0x0410, 0x0450)), *"ЁЂЃЄЅІЇЈЉЊЋЌЎЏёђѓєѕіїјљњћќўџҐґ",
        *map(chr, range(0x0391, 0x03A2)), *map(chr, range(0x03A3, 0x03CF)),
        *"ĈĉĜĝĤĥĴĵŊŋŜŝŬŭƏəƒ∀∃∧∨⊂⊃⟨⟩⚠",
    }  # fmt: skip
    assert [c for c in sorted(letters) if ord(c) not in mono.cmap] == []


def test_has_every_character_of_the_sans_and_of_terminals(mono):
    assert set(load(VARIABLE[0]).cmap) - set(mono.cmap) == set()
    assert [c for c in [*BOX, *PROMPT] if ord(c) not in mono.cmap] == []


def test_vietnamese_looks_the_same_however_it_is_typed(mono):
    for letter in VIETNAMESE:
        typed = mono.shape(unicodedata.normalize("NFD", letter))
        assert typed == mono.shape(letter), letter


@pytest.mark.parametrize("weight", WEIGHTS)
@pytest.mark.parametrize(
    "pair",
    [
        "0O",
        "0o",
        "1l",
        "1I",
        "lI",
        "I|",
        "l|",
        "i1",
        "5S",
        "2Z",
        "8B",
        "6b",
        "9g",
        ".,",
        ":;",
        "'`",
        "-–",
        "({",
        "oơ",
        "uư",
        "dđ",
        "ơở",
    ],
)
def test_lookalikes_differ(mono_variable, pair, weight):
    one, two = (draw(mono_variable, c, weight) for c in pair)
    different = one.symmetric_difference(two).area / min(one.area, two.area)
    assert different > 0.08, pair


@pytest.mark.parametrize("path", MONO_VARIABLE, ids=lambda path: path.stem)
def test_openings_stay_open_in_every_weight(path):
    """A counter that fills in, or a stroke that breaks, changes the number of holes or parts."""
    font, broken = load(path), {}
    for character in map(chr, font.cmap):
        if character in BOX or unicodedata.category(character) in ("Zs", "Cc", "Cf", "Mn"):
            continue
        forms = {
            (len(parts(shape)), sum(len(p.interiors) for p in parts(shape)))
            for shape in (draw(font, character, weight) for weight in (100, 400, 600, 800))
        }
        if len(forms) > 1:
            broken[character] = forms
    assert broken == {}


# --- Aligned: heights, the axis of operators, lines that join ---


def test_line_is_the_same_everywhere(mono):
    hhea, os2 = mono.tt["hhea"], mono.tt["OS/2"]
    assert (hhea.ascent, hhea.descent, hhea.lineGap) == (UP, DOWN, 0)
    assert (os2.sTypoAscender, os2.sTypoDescender, os2.sTypoLineGap) == (UP, DOWN, 0)
    assert os2.fsSelection & (1 << 7), "USE_TYPO_METRICS"
    assert (os2.sCapHeight, os2.sxHeight) == (CAP, XH)
    assert mono.tt["head"].yMax <= os2.usWinAscent and -mono.tt["head"].yMin <= os2.usWinDescent


@pytest.mark.parametrize("weight", WEIGHTS)
def test_characters_stay_inside_their_cell(mono_variable, weight):
    for character in map(chr, mono_variable.cmap):
        if character in [*BOX, *PROMPT] or unicodedata.category(character) in (
            "Zs",
            "Cc",
            "Cf",
            "Mn",
        ):
            continue
        left, bottom, right, top = draw(mono_variable, character, weight).bounds
        assert DOWN <= bottom and top <= UP, character
        if not mono_variable.italic:
            assert -2 <= left and right <= CELL + 2, (character, left, right)


@pytest.mark.parametrize("weight", WEIGHTS)
def test_letters_and_figures_share_their_heights(mono_variable, weight):
    def edges(characters, side):
        return {c: draw(mono_variable, c, weight).bounds[side] for c in characters}

    for characters, height in (("vwxzı", XH), ("AEFHIKLMNTVWXYZ147", CAP), ("bdhkl", 750)):
        assert all(abs(top - height) <= 1 for top in edges(characters, 3).values()), height
    for characters, height in (("aceos", XH), ("CGOQS03689", CAP)):
        assert all(0 <= top - height <= 13 for top in edges(characters, 3).values()), height
    for bottom in edges("hiklmnrvwxzAEFHIKLMNPRTXZ12", 1).values():
        assert abs(bottom) <= 1
    for bottom in edges("abcdeostuCGOSU03568", 1).values():
        assert -13 <= bottom <= 0


@pytest.mark.parametrize("weight", WEIGHTS)
def test_operators_are_centred_on_one_axis(mono_variable, weight):
    for character in "+-−=×÷<>≡–—→←↔⇒⇐●■·•⋯*~≈":
        left, bottom, right, top = draw(mono_variable, character, weight).bounds
        assert (bottom + top) / 2 == pytest.approx(AXIS, abs=4), character
        if not mono_variable.italic:
            assert (left + right) / 2 == pytest.approx(CELL / 2, abs=15), character
    for group in ("+−=", "<>") if not mono_variable.italic else ():
        spans = [draw(mono_variable, c, weight).bounds for c in group]
        assert max(s[2] - s[0] for s in spans) - min(s[2] - s[0] for s in spans) <= 18


@pytest.mark.parametrize("weight", WEIGHTS)
def test_brackets_slashes_and_bars_share_top_and_bottom(mono_variable, weight):
    ends = {c: draw(mono_variable, c, weight).bounds[1::2] for c in "()[]{}/\\|"}
    assert all(e == pytest.approx((-110, 840), abs=1) for e in ends.values()), ends
    assert sum(ends["|"]) / 2 == pytest.approx(CAP / 2, abs=1)


def test_box_lines_reach_over_the_edge_of_the_cell():
    """Terminals round the cell to whole pixels; without this, lines break at 12 and 15 px."""
    left, bottom, right, top = draw(roman(), "┼").bounds
    assert left <= -20 and right >= CELL + 20 and bottom <= DOWN - 40 and top >= UP + 40


ARMS = {"LEFT": ("x", 0), "RIGHT": ("x", CELL), "UP": ("y", UP), "DOWN": ("y", DOWN)}


def arms(character) -> set[str]:
    name = (
        unicodedata.name(character)
        .replace("VERTICAL", "UP DOWN")
        .replace("HORIZONTAL", "LEFT RIGHT")
    )
    return {word for word in name.split() if word in ARMS}


@pytest.mark.parametrize("weight", [100, 400, 800])
def test_box_drawing_joins_across_cells(weight):
    """At the edge of the cell a line is where its neighbour is, and as thick."""
    font = roman()
    edges = {}
    for character in map(chr, range(0x2500, 0x2580)):
        name = unicodedata.name(character)
        if "DASH" in name or "DIAGONAL" in name:
            continue
        shape = draw(font, character, weight)
        for arm, (axis, at) in ARMS.items():
            found = tuple((round(a), round(b)) for a, b in cuts(shape, **{axis: at}))
            assert bool(found) == (arm in arms(character)), (character, arm)
            if found:
                edges.setdefault((axis, len(found), found[0][1] - found[0][0]), set()).add(found)
    # Along each edge: a light line, a heavy line and a double line, always in the same place.
    assert all(len(places) == 1 for places in edges.values()), edges
    assert len(edges) == 6, edges.keys()


def test_blocks_fill_the_cell():
    font = roman()
    left, bottom, right, top = draw(font, "█").bounds
    assert left <= 0 and right >= CELL and bottom <= DOWN and top >= UP
    halves = draw(font, "▌").bounds[2], draw(font, "▐").bounds[0]
    assert halves == (CELL / 2, CELL / 2)
    eighths = [draw(font, c).bounds[3] for c in "▁▂▃▄▅▆▇"]
    assert eighths == pytest.approx([DOWN + (UP - DOWN) * n / 8 for n in range(1, 8)], abs=1)


@pytest.mark.parametrize("weight", WEIGHTS)
def test_accents_sit_over_the_letter(weight):
    font = roman()
    small = "ắằẳẵặấầẩẫậếềểễệốồổỗộ"
    for letter in small + small.upper():
        base, _, *rest = unicodedata.normalize("NFD", letter)
        assert rest
        stem = draw(font, base, weight).bounds
        mark = draw(font, letter, weight)
        top = [p.bounds for p in parts(mark) if p.bounds[1] > XH - 5]
        assert top, letter
        # The tone may stand to one side; the circumflex or the breve below it stays over the letter.
        first = min(top, key=lambda b: b[1])
        assert abs((first[0] + first[2]) / 2 - (stem[0] + stem[2]) / 2) < 40, letter
        assert min(b[0] for b in top) >= 0 and max(b[2] for b in top) <= CELL, letter


@pytest.mark.parametrize("weight", WEIGHTS)
def test_tones_stay_apart(mono_variable, weight):
    """A tone never runs into the letter, the circumflex or the breve, even in ExtraBold."""
    for letter in VIETNAMESE:
        marks = unicodedata.normalize("NFD", letter)[1:]
        marks = [mark for mark in marks if mark != "\u031b"]
        if not marks or letter in "ĐđĂăÂâÊêÔô":
            continue
        shapes = parts(draw(mono_variable, letter, weight))
        dots = letter == "ị"  # keeps the dot of i
        assert len(shapes) == 1 + len(marks) + dots, letter
        apart = min(a.distance(b) for a, b in combinations(shapes, 2))
        assert apart > 14.9, (letter, apart)


# --- Consistent: one weight across characters, one design across styles ---


def stems(font, characters, weight, y):
    return {c: min(b - a for a, b in cuts(draw(font, c, weight), y=y)) for c in characters}


@pytest.mark.parametrize("weight", WEIGHTS)
def test_stems_are_equally_thick(mono_variable, weight):
    for characters, y in (("bdhinpqrul", 230), ("BDEFHILPRTU", 200)):
        widths = stems(mono_variable, characters, weight, y)
        typical = median(widths.values())
        uneven = {c: w for c, w in widths.items() if abs(w - typical) > max(4, typical * 0.06)}
        assert uneven == {}, typical
    small, capital = (median(stems(mono_variable, c, weight, 200).values()) for c in ("hnu", "HNU"))
    assert 1 <= capital / small <= 1.12


@pytest.mark.parametrize("weight", [300, 400, 500, 700])
def test_a_page_of_code_has_an_even_colour(mono_variable, weight):
    """No letter stands out as a dark or a pale spot; points weigh enough to be seen."""
    # JetBrains Mono, Fira Code, Roboto Mono, IBM Plex Mono and Source Code Pro spread by 0.12 to
    # 0.22 here; a letter that is too dark or too pale pushes this up.
    for group in (ascii_lowercase, ascii_uppercase, digits):
        areas = [draw(mono_variable, c, weight).area for c in group]
        assert pstdev(areas) / mean(areas) < 0.2, group
    stem = min(b - a for a, b in cuts(draw(mono_variable, "n", weight), y=230))
    left, bottom, right, top = draw(mono_variable, ".", weight).bounds
    assert right - left > 1.35 * stem and top - bottom > 1.35 * stem


@pytest.mark.parametrize("weight", [100, 400])
def test_bold_stands_out(mono_variable, weight):
    text = "constreturnif"
    plain, bold = (
        sum(draw(mono_variable, c, w).area for c in text) for w in (weight, weight + 300)
    )
    assert bold / plain > 1.35


@pytest.mark.parametrize("path", MONO_VARIABLE, ids=lambda path: path.stem)
def test_every_drawing_gets_heavier_with_the_weight(path):
    font, lighter = load(path), {}
    for character in map(chr, font.cmap):
        if character in [*BOX, *PROMPT] or unicodedata.category(character) in (
            "Zs",
            "Cc",
            "Cf",
        ):
            continue
        name = font.cmap[ord(character)]
        areas = [ink(font, name, weight).area for weight in WEIGHTS]
        if len(set(areas)) == 1:  # a solid shape has one size
            continue
        if areas != sorted(areas) or areas[-1] <= areas[0]:
            lighter[character] = [round(area) for area in areas]
    assert lighter == {}


def test_italic_is_the_roman_leaning(mono_variable):
    if not mono_variable.italic:
        return
    upright = roman()
    assert mono_variable.cmap == upright.cmap
    for character in "HnđẴ0{+":
        straight, leaning = (draw(f, character) for f in (upright, mono_variable))
        assert leaning.area == pytest.approx(straight.area, rel=0.01)
        assert leaning.bounds[3] == pytest.approx(straight.bounds[3], abs=1)
    for character in "─│┼█→✓":
        assert draw(mono_variable, character).equals_exact(draw(upright, character), 1)


# --- Features ---


def ligature_runs() -> list[str]:
    sys.path.insert(0, str(ROOT / "scripts"))
    import draw_mono

    return list(draw_mono.LIGATURES)


def test_code_ligatures_keep_the_grid(mono):
    runs = ligature_runs()
    assert len(runs) >= 139 and set(SIGNS) <= set(runs)
    for run in runs:
        plain = [mono.cmap[ord(c)] for c in run]
        assert mono.names(f"a {run} b", calt=False)[2:-2] == plain
        shaped = mono.shape(f"a {run} b")[2:-2]
        assert [glyph[0] for glyph in shaped[:-1]] == ["LIG"] * (len(run) - 1), run
        assert shaped[-1][0] not in plain and {glyph[1] for glyph in shaped} == {CELL}, run


@pytest.mark.parametrize("run", ["=====", "!====", "//////", "------", "#####", "<<<<", "&&&&"])
def test_longer_runs_keep_their_characters(mono, run):
    assert mono.names(run) == mono.names(run, calt=False)


@pytest.mark.parametrize("text", ["https://a.vn", "a<b>c", "x=-1", "a|b", "1/2", "a-b", "c:d"])
def test_ordinary_text_has_no_surprises(mono, text):
    drawn = [name for name in mono.names(text) if name.endswith(".calt")]
    assert drawn == (["r2F2F.calt"] if "//" in text else [])


def test_alternate_letters(mono):
    for letter in "aắậąă":
        assert mono.names(letter, ss01=True) == [f"{mono.names(letter)[0]}.ss01"] or (
            mono.names(letter, ss01=True) != mono.names(letter)
        )
    assert mono.names("0", ss02=True) != mono.names("0")


# --- Files ---


def test_styles_and_names():
    assert len(MONO_VARIABLE) == 2 and len(MONO_STATIC) == 16
    for path in MONO_VARIABLE + MONO_STATIC:
        name = load(path).tt["name"]
        assert (name.getDebugName(16) or name.getDebugName(1)) == "Vietnam UI Mono"
        assert "2021 The Be Vietnam Pro Project Authors" in name.getDebugName(0)
        assert "2026 The Vietnam UI Mono Project Authors" in name.getDebugName(0)
        assert "SIL Open Font License" in name.getDebugName(13)
    axis = load(MONO_VARIABLE[0]).tt["fvar"].axes[0]
    assert (axis.minValue, axis.defaultValue, axis.maxValue) == (100, 400, 800)


def test_web_package():
    package = ROOT / "packages" / "mono"
    css = (package / "index.css").read_text()
    faces = re.findall(
        r"font-style: (\w+);\s+font-weight: 100 800;.*?url\('\./(.+?)'\)", css, re.DOTALL
    )
    assert [style for style, _ in faces] == ["normal", "italic"]
    for _, file in faces:
        assert TTFont(package / file).getBestCmap() == load(MONO_VARIABLE[0]).cmap
    version = json.loads((package / "package.json").read_text())["version"]
    assert version == tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"]


def test_sources_are_the_output_of_the_script(tmp_path):
    code = (
        "import sys, pathlib; sys.path.insert(0, 'scripts'); import draw_mono as d; "
        f"d.TARGET = pathlib.Path({str(tmp_path)!r}); d.build(False); d.build(True)"
    )
    subprocess.run([sys.executable, "-c", code], cwd=ROOT, check=True, capture_output=True)
    for name in ("VietnamUIMono.glyphs", "VietnamUIMono-Italic.glyphs"):
        assert (tmp_path / name).read_text() == (ROOT / "sources" / name).read_text(), (
            "run `uv run scripts/draw_mono.py`"
        )
