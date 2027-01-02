from pathlib import Path

import pytest
import uharfbuzz as hb
from fontTools.ttLib import TTFont

FONTS = Path(__file__).resolve().parent.parent / "fonts"
VARIABLE = sorted((FONTS / "variable").glob("VietnamUISans*.ttf"))
STATIC = sorted((FONTS / "ttf").glob("VietnamUISans-*.ttf"))
MONO_VARIABLE = sorted((FONTS / "variable").glob("VietnamUIMono*.ttf"))
MONO_STATIC = sorted((FONTS / "ttf").glob("VietnamUIMono-*.ttf"))
SERIF_VARIABLE = sorted((FONTS / "variable").glob("VietnamUISerif*.ttf"))
SERIF_STATIC = sorted((FONTS / "ttf").glob("VietnamUISerif-*.ttf"))
SIGN_VARIABLE = sorted((FONTS / "variable").glob("VietnamUISign*.ttf"))
SIGN_STATIC = sorted((FONTS / "ttf").glob("VietnamUISign-*.ttf"))
ALL = (VARIABLE, STATIC, MONO_VARIABLE, MONO_STATIC)
ALL += (SERIF_VARIABLE, SERIF_STATIC, SIGN_VARIABLE, SIGN_STATIC)


def pytest_configure():
    if not all(ALL):
        pytest.exit("No fonts to test: run `uv run scripts/build.py` first", returncode=2)


class Font:
    """A built font with a shaper, at one weight for the variable ones."""

    def __init__(self, path: Path):
        self.path = path
        self.tt = TTFont(path)
        self.cmap = self.tt.getBestCmap()
        self.italic = "Italic" in path.stem
        self.hb = hb.Font(hb.Face(hb.Blob.from_file_path(str(path))))

    def shape(self, text: str, weight: int | None = None, **features: bool):
        """[(glyph name, advance, x offset, y offset), ...]"""
        if weight is not None:
            self.hb.set_variations({"wght": weight})
        buffer = hb.Buffer()
        buffer.add_str(text)
        buffer.guess_segment_properties()
        hb.shape(self.hb, buffer, features)
        return [
            (self.hb.glyph_to_string(info.codepoint), pos.x_advance, pos.x_offset, pos.y_offset)
            for info, pos in zip(buffer.glyph_infos, buffer.glyph_positions)
        ]

    def names(self, text: str, **features: bool) -> list[str]:
        return [glyph[0] for glyph in self.shape(text, **features)]


_fonts: dict[Path, Font] = {}


def load(path: Path) -> Font:
    if path not in _fonts:
        _fonts[path] = Font(path)
    return _fonts[path]


@pytest.fixture(params=VARIABLE + STATIC, ids=lambda path: path.stem)
def font(request) -> Font:
    return load(request.param)


@pytest.fixture(params=VARIABLE, ids=lambda path: path.stem)
def variable(request) -> Font:
    return load(request.param)


@pytest.fixture(params=MONO_VARIABLE + MONO_STATIC, ids=lambda path: path.stem)
def mono(request) -> Font:
    return load(request.param)


@pytest.fixture(params=MONO_VARIABLE, ids=lambda path: path.stem)
def mono_variable(request) -> Font:
    return load(request.param)


@pytest.fixture(params=SERIF_VARIABLE + SERIF_STATIC, ids=lambda path: path.stem)
def serif(request) -> Font:
    return load(request.param)


@pytest.fixture(params=SERIF_VARIABLE, ids=lambda path: path.stem)
def serif_variable(request) -> Font:
    return load(request.param)
