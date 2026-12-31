from math import atan, degrees

import pytest
from fontTools.pens.recordingPen import RecordingPen

# Round, or pointing somewhere: the same in both slopes.
UPRIGHT = set("←↑→↓↔↕↖↗↘↙↵⏎⌃⌘⌥⌫⇧✓✕★☆⇐⇒⇔✗▲▼◀▶●○■□◆◇☐☑☒⋮⋯")


def outline(font, glyph, weight):
    pen = RecordingPen()
    font.tt.getGlyphSet(location={"wght": weight})[glyph].draw(pen)
    return pen.value


@pytest.fixture
def pair():
    from conftest import VARIABLE, load

    fonts = [load(path) for path in VARIABLE]
    return next(f for f in fonts if not f.italic), next(f for f in fonts if f.italic)


@pytest.mark.parametrize("weight", [100, 400, 900])
def test_no_glyph_is_left_upright(pair, weight):
    roman, italic = pair
    same = {
        chr(code)
        for code, glyph in italic.cmap.items()
        if outline(italic, glyph, weight)
        and outline(italic, glyph, weight) == outline(roman, glyph, weight)
    }
    assert same <= UPRIGHT


@pytest.mark.parametrize("weight", [100, 250, 400, 650, 900])
@pytest.mark.parametrize("dash", "-–—_")
def test_dashes_lean_like_the_letters(pair, dash, weight):
    italic = pair[1]
    points = [args[0] for _, args in outline(italic, italic.cmap[ord(dash)], weight) if args]
    bottom, top = min(y for _, y in points), max(y for _, y in points)
    shift = max(x for x, y in points if y == top) - max(x for x, y in points if y == bottom)
    assert degrees(atan(shift / (top - bottom))) == pytest.approx(12, abs=1.5)
