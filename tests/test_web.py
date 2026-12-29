import json
import re
import tomllib

from conftest import FONTS, VARIABLE, load
from fontTools.ttLib import TTFont

ROOT = FONTS.parent
CSS = (FONTS / "web" / "index.css").read_text()
FACES = dict(re.findall(r"font-style: (\w+);.*?url\('\./(.+?)'\)", CSS, re.DOTALL))


def test_each_slope_is_one_complete_file():
    """Split by script, browsers compose ď from d and a caron instead of using the letter."""
    assert set(FACES) == {"normal", "italic"}
    assert CSS.count("@font-face") == 2 and "unicode-range" not in CSS
    for path in VARIABLE:
        font = load(path)
        web = TTFont(FONTS / "web" / FACES["italic" if font.italic else "normal"])
        assert web.getBestCmap() == font.cmap


def test_versions_match():
    version = json.loads((ROOT / "package.json").read_text())["version"]
    assert tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"] == version
    major, minor, patch = map(int, version.split("."))
    for path in VARIABLE:
        assert load(path).tt["name"].getDebugName(5) == f"Version {major}.{minor:02d}{patch}"
