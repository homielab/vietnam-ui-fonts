import json
import re
import tomllib

import pytest
from conftest import FONTS, VARIABLE, load
from fontTools.ttLib import TTFont

ROOT = FONTS.parent
CSS = (FONTS / "web" / "index.css").read_text()
FACES = dict(re.findall(r"font-style: (\w+);.*?url\('\./(.+?)'\)", CSS, re.DOTALL))


def test_each_slope_is_one_complete_file():
    """Split by script, browsers compose ď from d and a caron instead of using the letter."""
    assert set(FACES) == {"normal", "italic"}
    assert CSS.count("url(") == 2 and "unicode-range" not in CSS
    for path in VARIABLE:
        font = load(path)
        web = TTFont(FONTS / "web" / FACES["italic" if font.italic else "normal"])
        assert web.getBestCmap() == font.cmap


def test_fallback_has_the_line_height_of_the_font():
    faces = re.findall(r"@font-face \{[^}]*Fallback[^}]*\}", CSS)
    weights = [int(re.search(r"font-weight: (\d+);", face)[1]) for face in faces]
    assert weights == list(range(100, 1000, 100))
    hhea = load(VARIABLE[0]).tt["hhea"]
    for face in faces:
        assert "local('Arial" in face and "url(" not in face
        size, ascent, descent = (
            float(re.search(rf"{name}: ([\d.]+)%", face)[1]) / 100
            for name in ("size-adjust", "ascent-override", "descent-override")
        )
        assert size * ascent == pytest.approx(hhea.ascent / 1000, abs=0.002)
        assert size * descent == pytest.approx(-hhea.descent / 1000, abs=0.002)


def test_versions_match():
    version = json.loads((ROOT / "package.json").read_text())["version"]
    assert tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"] == version
    major, minor, patch = map(int, version.split("."))
    for path in VARIABLE:
        assert load(path).tt["name"].getDebugName(5) == f"Version {major}.{minor:02d}{patch}"
