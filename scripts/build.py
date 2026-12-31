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

FACE = """@font-face {{
  font-family: 'Vietnam UI Sans';
  font-style: {style};
  font-weight: 100 900;
  font-display: swap;
  src: url('./files/{file}') format('woff2');
}}
"""

# Arial sized like the font, so text does not move when the font arrives. Each weight has the
# width of Vietnamese and English text in the font over its width in Arial, halfway between the two.
ARIAL = ("Arial", "ArialMT", "Liberation Sans")
ARIAL_BOLD = ("Arial Bold", "Arial-BoldMT", "Liberation Sans Bold")
FALLBACKS = [
    (100, ARIAL, 1.041),
    (200, ARIAL, 1.055),
    (300, ARIAL, 1.070),
    (400, ARIAL, 1.085),
    (500, ARIAL, 1.097),
    (600, ARIAL_BOLD, 1.031),
    (700, ARIAL_BOLD, 1.042),
    (800, ARIAL_BOLD, 1.054),
    (900, ARIAL_BOLD, 1.065),
]
FALLBACK_FACE = """@font-face {{
  font-family: 'Vietnam UI Sans Fallback';
  font-weight: {weight};
  src: {local};
  size-adjust: {scale:.1%};
  ascent-override: {ascent:.2%};
  descent-override: {descent:.2%};
  line-gap-override: 0%;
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
    # The prefix macOS and PDF tools use to name each instance.
    prefix = "VietnamUISans" + ("Italic" if italic else "Roman")
    names = font["name"]
    names.setName(prefix, 25, 3, 1, 0x409)
    for instance in font["fvar"].instances:
        if instance.coordinates["wght"] == 400:  # the default must have the name of the font
            instance.postscriptNameID = 6
            continue
        style = names.getDebugName(instance.subfamilyNameID).replace(" ", "")
        instance.postscriptNameID = names.addMultilingualName(
            {"en": f"{prefix}-{style}"}, ttFont=font, mac=False
        )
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


def build_web(italic: bool) -> str:
    """Copy the variable font of one slope for the web and return its CSS.

    One file, not a file per script: with the letters of a script in another file, browsers
    build them from a base letter and a combining mark, which draws the wrong ď, ť and ľ.
    """
    file = f"vietnam-ui-sans{'-italic' if italic else ''}.woff2"
    shutil.copy(
        FONTS / "webfonts" / f"{STYLES[italic]}[wght].woff2", FONTS / "web" / "files" / file
    )
    return FACE.format(style="italic" if italic else "normal", file=file)


def fallback_css() -> str:
    font = TTFont(FONTS / "variable" / f"{STYLES[False]}[wght].ttf")
    em, hhea = font["head"].unitsPerEm, font["hhea"]
    return "\n".join(
        FALLBACK_FACE.format(
            weight=weight,
            local=", ".join(f"local('{name}')" for name in names),
            scale=scale,
            ascent=hhea.ascent / em / scale,
            descent=-hhea.descent / em / scale,
        )
        for weight, names, scale in FALLBACKS
    )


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
        css = "\n".join([*(build_web(italic) for italic in STYLES), fallback_css()])
    (FONTS / "web" / "index.css").write_text(css)
    for folder in ("roman", "italic"):
        if (FONTS / "ttf" / folder).exists():
            shutil.rmtree(FONTS / "ttf" / folder)
    print(f"{len(list(FONTS.rglob('*.[tw]*')))} fonts in {FONTS.relative_to(ROOT)}/")


if __name__ == "__main__":
    main()
