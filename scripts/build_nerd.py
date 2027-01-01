"""Build Vietnam UI Mono NF: the Mono with the 10,000 icons of Nerd Fonts, for terminals.

uv run scripts/build.py && uv run scripts/build_nerd.py

Reads fonts/ttf, writes fonts/nerd and the zip of a release. Letters, ligatures and the cell of
600 units stay as they are; characters the Mono already has are kept.
"""

import hashlib
import io
import json
import urllib.request
import zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._c_m_a_p import CmapSubtable

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "fonts"
OUT = FONTS / "nerd"
VERSION = "3.5.1"
SHA256 = "fdca3682534f6f65e1ccb2345b0362ccf67d9b8eca7c8025330946e93e2473bc"
URL = (
    f"https://github.com/ryanoasis/nerd-fonts/releases/download/v{VERSION}/NerdFontsSymbolsOnly.zip"
)
STYLES = ["Regular", "Italic"] + [
    weight + slope for weight in ("Light", "Medium", "SemiBold", "Bold") for slope in ("", "Italic")
]

CELL = 600
MIDDLE = 360  # of the line, 1020 to -300
BOTTOM, TOP, OVERLAP = -348, 1068, 24  # as the box drawing of the Mono: no gaps between cells
EM, EM_MIDDLE = 2048, 614  # of the icon font
ICON = 1000  # an icon stands in two cells, with air on both sides
SMALL = 600  # a sign of Unicode, or a spinner, stays in one

# Separators fill the line: {character: (side it grows from, widest, overlap)}
SEPARATORS = {
    **dict.fromkeys((0xE0B4, 0xE0B8, 0xE0BC, 0xE0D2, 0xE0D6), ("left", CELL, OVERLAP)),
    **dict.fromkeys((0xE0B5, 0xE0B9, 0xE0BD), ("left", CELL, 0)),
    **dict.fromkeys((0xE0B6, 0xE0BA, 0xE0BE, 0xE0D4, 0xE0D7), ("right", CELL, OVERLAP)),
    **dict.fromkeys((0xE0B7, 0xE0BB, 0xE0BF), ("right", CELL, 0)),
    **dict.fromkeys((0xE0C0, 0xE0C8), ("left", 2 * CELL, OVERLAP)),
    0xE0C1: ("left", 2 * CELL, 0),
    **dict.fromkeys((0xE0C2, 0xE0CA), ("right", 2 * CELL, OVERLAP)),
    0xE0C3: ("right", 2 * CELL, 0),
    0xE0C4: ("left", 1135, 0),
    0xE0C5: ("right", 1135, 0),
    0xE0C6: ("left", 1030, 0),
    0xE0C7: ("right", 1030, 0),
    0xE0CC: ("left", 1122, OVERLAP),
    0xE0CD: ("left", 1122, 0),
    # Progress bars: an end, a middle and an end, empty and full
    **dict.fromkeys((0xEE00, 0xEE03), ("right", CELL, OVERLAP)),
    **dict.fromkeys((0xEE01, 0xEE04), ("both", CELL, OVERLAP)),
    **dict.fromkeys((0xEE02, 0xEE05), ("left", CELL, OVERLAP)),
}
LEGOS = {0xE0CE, 0xE0CF, 0xE0D0, 0xE0D1}
SPINNERS = set(range(0xEE06, 0xEE0C))


def symbols() -> TTFont:
    path = ROOT / ".cache" / "nerd-fonts" / f"{VERSION}.zip"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(URL) as response:
            path.write_bytes(response.read())
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != SHA256:
        raise SystemExit(f"{path} is not the file this script was written for")
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        return TTFont(io.BytesIO(archive.read("SymbolsNerdFontMono-Regular.ttf")))


def placement(code: int, box: tuple[int, int, int, int]) -> tuple[float, ...]:
    """The transformation that puts an icon in the cell: (xx, xy, yx, yy, dx, dy)."""
    left, bottom, right, top = box
    if code in SEPARATORS:
        side, width, overlap = SEPARATORS[code]
        start = -overlap if side in ("left", "both") else CELL - width
        end = width if side == "left" else CELL + overlap
        x, y = (end - start) / (right - left), (TOP - BOTTOM) / (top - bottom)
        return (x, 0, 0, y, start - left * x, BOTTOM - bottom * y)
    if code in LEGOS:
        scale = min(2 * CELL / (right - left), (TOP - BOTTOM) / (top - bottom))
        return (scale, 0, 0, scale, -left * scale, MIDDLE - (top + bottom) / 2 * scale)
    if 0xE000 <= code and code not in SPINNERS and code != 0xE0A3:
        scale, width = ICON / EM, 2 * CELL
    else:
        scale, width = SMALL / EM, CELL
    return (scale, 0, 0, scale, width / 2 - EM / 2 * scale, MIDDLE - EM_MIDDLE * scale)


def draw_icons() -> dict[int, object]:
    """Every icon at the size of the Mono: {character: glyph}."""
    font = symbols()
    glyphs, outlines = font.getGlyphSet(), font["glyf"]
    icons = {}
    for code, name in font.getBestCmap().items():
        outline = outlines[name]
        if not outline.numberOfContours:
            continue
        pen = TTGlyphPen(None)
        box = (outline.xMin, outline.yMin, outline.xMax, outline.yMax)
        glyphs[name].draw(TransformPen(pen, placement(code, box)))
        icons[code] = pen.glyph()
        icons[code].recalcBounds(None)
    return icons


def rename(font: TTFont) -> None:
    for record in font["name"].names:
        text = record.toUnicode()
        if record.nameID in (1, 3, 4, 6, 16):
            text = text.replace("Vietnam UI Mono", "Vietnam UI Mono NF")
            text = text.replace("VietnamUIMono", "VietnamUIMonoNF")
        elif record.nameID == 10:
            text += f" With the icons of Nerd Fonts {VERSION} (https://www.nerdfonts.com), resized; their authors and licenses are in ICONS.txt."
        record.string = text


def build(style: str, icons: dict[int, object]) -> None:
    font = TTFont(FONTS / "ttf" / f"VietnamUIMono-{style}.ttf")
    known = font.getBestCmap()
    added = {code: f"icon{code:X}" for code in icons if code not in known}
    outlines, metrics = font["glyf"], font["hmtx"]
    for code, name in added.items():
        outlines[name] = icons[code]
        metrics[name] = (CELL, icons[code].xMin)
    font.setGlyphOrder(outlines.glyphOrder)
    for table in font["cmap"].tables:
        table.cmap.update({c: n for c, n in added.items() if c <= 0xFFFF})
    for platform, encoding in ((0, 4), (3, 10)):  # the icons past U+FFFF
        full = CmapSubtable.newSubtable(12)
        full.platformID, full.platEncID, full.language = platform, encoding, 0
        full.cmap = {**known, **added}
        font["cmap"].tables.append(full)
    font["post"].formatType = 3.0  # without the names of 10,000 glyphs
    font["OS/2"].recalcUnicodeRanges(font)
    rename(font)
    font.save(OUT / f"VietnamUIMonoNF-{style}.ttf")


def pack() -> Path:
    version = json.loads((ROOT / "package.json").read_text())["version"]
    folder = f"VietnamUIMonoNF-{version}"
    path = OUT / f"{folder}.zip"
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for font in sorted(OUT.glob("*.ttf")):
            archive.write(font, f"{folder}/static/{font.name}")
        for name in ("README.md", "CHANGELOG.md", "documentation/ICONS.txt"):
            archive.write(ROOT / name, f"{folder}/{Path(name).name}")
        archive.write(ROOT / "packages" / "mono" / "OFL.txt", f"{folder}/OFL.txt")
    return path


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.iterdir():
        old.unlink()
    icons = draw_icons()
    with ProcessPoolExecutor(6) as pool:
        for job in [pool.submit(build, style, icons) for style in STYLES]:
            job.result()
    path = pack()
    print(f"{len(STYLES)} fonts with {len(icons)} icons, {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
