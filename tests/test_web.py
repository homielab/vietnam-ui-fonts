import json
import re
import tomllib

import pytest
from conftest import FONTS, VARIABLE, load
from fontTools.ttLib import TTFont

ROOT = FONTS.parent
FACES = re.findall(
    r"font-style: (\w+);.*?url\('\./(.+?)'\).*?unicode-range: (.+?);",
    (FONTS / "web" / "index.css").read_text(),
    re.DOTALL,
)


def codes(ranges: str) -> list[int]:
    found = []
    for item in ranges.split(", "):
        first, _, last = item.removeprefix("U+").partition("-")
        found += range(int(first, 16), int(last or first, 16) + 1)
    return found


@pytest.mark.parametrize("style", ["normal", "italic"])
def test_every_character_is_in_exactly_one_file(style):
    font = next(f for f in map(load, VARIABLE) if f.italic == (style == "italic"))
    listed = [code for face in FACES if face[0] == style for code in codes(face[2])]
    assert sorted(listed) == sorted(font.cmap)


@pytest.mark.parametrize("face", FACES, ids=lambda face: face[1])
def test_files_hold_what_the_css_says(face):
    font = TTFont(FONTS / "web" / face[1])
    assert sorted(font.getBestCmap()) == codes(face[2])
    assert "The Be Vietnam Pro Project Authors" in font["name"].getDebugName(0)


def test_vietnamese_needs_a_single_file():
    main = next(face for face in FACES if face[1] == "files/vietnam-ui-sans.woff2")
    text = "Từ Vườn Phở đến Huế: 1.250.000 ₫ ← “Ẵm” → ✓\u0309\u0323"
    assert {ord(c) for c in text} <= set(codes(main[2]))


def test_versions_match():
    version = json.loads((ROOT / "package.json").read_text())["version"]
    assert tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"] == version
    major, minor, patch = map(int, version.split("."))
    for path in VARIABLE:
        assert load(path).tt["name"].getDebugName(5) == f"Version {major}.{minor:02d}{patch}"
