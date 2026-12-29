"""Build every font from sources/*.glyphs into fonts/ (variable, ttf, webfonts, web).

    uv run scripts/build.py              everything
    uv run scripts/build.py --variable   only the variable fonts (seconds)
"""

import argparse
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from fontTools import subset
from fontTools.otlLib.builder import buildStatTable
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables.ttProgram import Program

ROOT = Path(__file__).resolve().parent.parent
SOURCES = ROOT / "sources"
FONTS = ROOT / "fonts"
STYLES = {False: "VietnamUISans", True: "VietnamUISans-Italic"}
WEIGHTS = [
    (100, "Thin"),
    (200, "ExtraLight"),
    (300, "Light"),
    (400, "Regular"),
    (500, "Medium"),
    (600, "SemiBold"),
    (700, "Bold"),
    (800, "ExtraBold"),
    (900, "Black"),
]

# The main web file: Latin, all of Vietnamese and interface symbols together, because
# kerning and combining marks don't work across files. The rest goes in the -ext file.
MAIN = {
    0x0D, *range(0x20, 0x7F), *range(0xA0, 0x100),  # Basic Latin, Latin-1
    0x102, 0x103, 0x110, 0x111, 0x128, 0x129, 0x168, 0x169, 0x1A0, 0x1A1, 0x1AF, 0x1B0,
    *range(0x1EA0, 0x1EFA), *range(0x300, 0x324), 0x20AB,  # Vietnamese
    0x131, 0x152, 0x153, 0x2C6, 0x2DA, 0x2DC, *range(0x2010, 0x2045),
    0x20AC, 0x2122, *range(0x2190, 0x2195), 0x2212, 0x2713,
}  # fmt: skip
FACE = """@font-face {{
  font-family: 'Vietnam UI Sans';
  font-style: {style};
  font-weight: 100 900;
  font-display: swap;
  src: url('./files/{file}') format('woff2');
  unicode-range: {ranges};
}}
"""


def fontmake(source: str, *args: str) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        command = [
            sys.executable, "-m", "fontmake", "-g", str(SOURCES / f"{source}.glyphs"),
            "--master-dir", tmp, "--verbose", "ERROR", *args,
        ]  # fmt: skip
        subprocess.run(command, check=True, cwd=tmp)


def smooth_unhinted(font: TTFont) -> None:
    """Ask rasterizers to antialias at every size and keep dropout control on."""
    gasp = font["gasp"] = newTable("gasp")
    gasp.version, gasp.gaspRange = 1, {0xFFFF: 15}
    prep = font["prep"] = newTable("prep")
    prep.program = Program()
    prep.program.fromAssembly(["PUSHW[]", "511", "SCANCTRL[]", "PUSHB[]", "4", "SCANTYPE[]"])


def add_stat(font: TTFont, italic: bool) -> None:
    weights = []
    for value, name in WEIGHTS:
        weight = {"value": value, "name": name}
        if value == 400:
            weight |= {"flags": 0x2, "linkedValue": 700}
        weights.append(weight)
    slope = (
        {"value": 1, "name": "Italic"}
        if italic
        else {"value": 0, "name": "Roman", "flags": 0x2, "linkedValue": 1}
    )
    axes = [
        {"tag": "wght", "name": "Weight", "ordering": 0, "values": weights},
        {"tag": "ital", "name": "Italic", "ordering": 1, "values": [slope]},
    ]
    buildStatTable(font, axes, elidedFallbackName=2, macNames=False)


def build_variable(italic: bool) -> None:
    source = STYLES[italic]
    path = FONTS / "variable" / f"{source}[wght].ttf"
    fontmake(source, "-o", "variable", "--output-path", str(path))
    font = TTFont(path)
    smooth_unhinted(font)
    add_stat(font, italic)
    font.save(path)
    to_woff2(path)


def build_static(italic: bool) -> list[Path]:
    out = FONTS / "ttf" / ("italic" if italic else "roman")
    fontmake(STYLES[italic], "-o", "ttf", "-i", "--output-dir", str(out))
    return sorted(out.glob("*.ttf"))


def finish_static(path: Path) -> None:
    from ttfautohint import ttfautohint

    target = FONTS / "ttf" / path.name
    ttfautohint(in_file=str(path), out_file=str(target), no_info=True)
    font = TTFont(target)
    font["head"].flags |= 1 << 3  # integer ppem, needed by the hinting
    font.save(target)
    to_woff2(target)


def to_woff2(path: Path) -> None:
    font = TTFont(path)
    font.flavor = "woff2"
    font.save(FONTS / "webfonts" / f"{path.stem}.woff2")


def unicode_range(codes: set[int]) -> str:
    runs: list[list[int]] = []
    for code in sorted(codes):
        if runs and code == runs[-1][1] + 1:
            runs[-1][1] = code
        else:
            runs.append([code, code])
    return ", ".join(f"U+{a:X}" if a == b else f"U+{a:X}-{b:X}" for a, b in runs)


def build_web(italic: bool) -> str:
    """Write the two web files of one slope and return their CSS."""
    path = FONTS / "variable" / f"{STYLES[italic]}[wght].ttf"
    codes = set(TTFont(path).getBestCmap())
    css = []
    for suffix, part in (("-ext", codes - MAIN), ("", codes & MAIN)):
        options = subset.Options()
        options.layout_features = ["*"]
        options.name_IDs = ["*"]
        font = TTFont(path)
        subsetter = subset.Subsetter(options)
        subsetter.populate(unicodes=part)
        subsetter.subset(font)
        font.flavor = "woff2"
        file = f"vietnam-ui-sans{'-italic' if italic else ''}{suffix}.woff2"
        font.save(FONTS / "web" / "files" / file)
        style = "italic" if italic else "normal"
        css.append(FACE.format(style=style, file=file, ranges=unicode_range(part)))
    return "\n".join(css)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--variable", action="store_true", help="skip the static fonts")
    options = parser.parse_args()

    if FONTS.exists():
        shutil.rmtree(FONTS)
    for folder in ("variable", "ttf", "webfonts", "web/files"):
        (FONTS / folder).mkdir(parents=True)

    with ProcessPoolExecutor(4) as pool:
        jobs = [pool.submit(build_variable, italic) for italic in STYLES]
        if not options.variable:
            static = [pool.submit(build_static, italic) for italic in STYLES]
            jobs += [pool.submit(finish_static, path) for job in static for path in job.result()]
        for job in jobs:
            job.result()
        css = "\n".join(pool.map(build_web, STYLES))
    (FONTS / "web" / "index.css").write_text(css)
    for folder in ("roman", "italic"):
        if (FONTS / "ttf" / folder).exists():
            shutil.rmtree(FONTS / "ttf" / folder)
    print(f"{len(list(FONTS.rglob('*.[tw]*')))} fonts in {FONTS.relative_to(ROOT)}/")


if __name__ == "__main__":
    main()
