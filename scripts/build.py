"""Build every font from sources/*.glyphs into fonts/ (variable, ttf, webfonts, web).

uv run scripts/build.py              everything
uv run scripts/build.py --variable   only the variable fonts (seconds)
"""

import argparse
import io
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from fontTools.otlLib.builder import buildStatTable
from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables._g_l_y_f import flagOverlapSimple
from fontTools.ttLib.tables.ttProgram import Program
from fontTools.varLib.instancer import instantiateVariableFont

ROOT = Path(__file__).resolve().parent.parent
SOURCES = ROOT / "sources"
FONTS = ROOT / "fonts"
FAMILIES = {
    "VietnamUISans": "Vietnam UI Sans",
    "VietnamUIMono": "Vietnam UI Mono",
    "VietnamUISerif": "Vietnam UI Serif",
}
STYLES = [(family, italic) for family in FAMILIES for italic in (False, True)]
PACKAGES = {
    "VietnamUIMono": ROOT / "packages" / "mono",
    "VietnamUISerif": ROOT / "packages" / "serif",
    "VietnamUISign": ROOT / "packages" / "sign",
}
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
WIDTHS = [(100, "Regular"), (125, "Expanded"), (150, "Wide")]  # of the Sign


FACE = """@font-face {{
  font-family: '{family}';
  font-style: {style};
  font-weight: {weights};
  font-display: swap;
  src: url('./files/{file}') format('woff2');{unicodes}
}}
"""
GREEK_CYRILLIC = [(0x0370, 0x03FF), (0x0400, 0x052F), (0x1C80, 0x1C8F), (0x1F00, 0x1FFF)]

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
# The same for the serif, over Georgia.
GEORGIA, GEORGIA_BOLD = ("Georgia",), ("Georgia Bold", "Georgia-Bold")
SERIF_FALLBACKS = [
    (200, GEORGIA, 1.043),
    (300, GEORGIA, 1.078),
    (400, GEORGIA, 1.111),
    (500, GEORGIA, 1.135),
    (600, GEORGIA_BOLD, 0.994),
    (700, GEORGIA_BOLD, 1.021),
    (800, GEORGIA_BOLD, 1.060),
    (900, GEORGIA_BOLD, 1.086),
]
FALLBACK_FACE = """@font-face {{
  font-family: '{family} Fallback';
  font-weight: {weight};
  src: {local};
  size-adjust: {scale:.1%};
  ascent-override: {ascent:.2%};
  descent-override: {descent:.2%};
  line-gap-override: 0%;
}}
"""


def source_of(family: str, italic: bool) -> str:
    return f"{family}-Italic" if italic else family


def axes_of(family: str) -> str:
    return "opsz,wght" if family == "VietnamUISerif" else "wght"


def weight_axis(font: TTFont):
    return next(axis for axis in font["fvar"].axes if axis.axisTag == "wght")


def fontmake(source: str, *args: str) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        command = [
            sys.executable, "-m", "fontmake", "-g", str(SOURCES / f"{source}.glyphs"),
            "--master-dir", tmp, "--verbose", "ERROR", "--flatten-components",
            "--filter", "DecomposeTransformedComponentsFilter", "--filter", "...", *args,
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
    axis = weight_axis(font)
    for value, name in WEIGHTS:
        if not axis.minValue <= value <= axis.maxValue:
            continue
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
    if len(font["fvar"].axes) == 2:
        sizes = [{"value": size, "name": f"{size}pt"} for size in (7, 12, 36, 72)]
        sizes[1]["flags"] = 0x2
        axes.insert(0, {"tag": "opsz", "name": "Optical Size", "ordering": 0, "values": sizes})
        for order, axis in enumerate(axes):
            axis["ordering"] = order
    buildStatTable(font, axes, elidedFallbackName=2, macNames=False)


def build_variable(family: str, italic: bool) -> None:
    source = source_of(family, italic)
    path = FONTS / "variable" / f"{source}[{axes_of(family)}].ttf"
    fontmake(source, "-o", "variable", "--output-path", str(path))
    font = TTFont(path)
    smooth_unhinted(font)
    add_stat(font, italic)
    # The prefix macOS and PDF tools use to name each instance.
    prefix = family + ("Italic" if italic else "Roman")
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


def build_sign() -> None:
    """Vietnam UI Sign: one weight, an axis of width."""
    path = FONTS / "variable" / "VietnamUISign[wdth].ttf"
    fontmake("VietnamUISign", "-o", "variable", "--output-path", str(path))
    font = TTFont(path)
    smooth_unhinted(font)
    widths = [{"value": value, "name": name} for value, name in WIDTHS]
    widths[0] |= {"name": "Normal", "flags": 0x2}
    weight = {"value": 400, "name": "Regular", "flags": 0x2}
    axes = [
        {"tag": "wdth", "name": "Width", "values": widths},
        {"tag": "wght", "name": "Weight", "values": [weight]},
    ]
    buildStatTable(font, axes, macNames=False)
    names = font["name"]
    names.setName("VietnamUISignRoman", 25, 3, 1, 0x409)
    for instance, (_, style) in zip(font["fvar"].instances, WIDTHS):
        instance.postscriptNameID = (
            6
            if style == "Regular"  # the default must have the name of the font
            else names.addMultilingualName(
                {"en": f"VietnamUISignRoman-{style}"}, ttFont=font, mac=False
            )
        )
    for glyph in font["glyf"].glyphs.values():  # strokes lie across each other
        glyph.expand(font["glyf"])
        if glyph.numberOfContours > 1:
            glyph.flags[0] |= flagOverlapSimple
    font.save(path)
    to_woff2(path)


def build_sign_package(folder: Path) -> None:
    source = FONTS / "webfonts" / "VietnamUISign[wdth].woff2"
    shutil.copy(source, folder / "files" / "vietnam-ui-sign.woff2")
    css = FACE.format(
        family="Vietnam UI Sign",
        style="normal",
        weights="1 1000",  # one weight for all, or browsers embolden headings themselves
        file="vietnam-ui-sign.woff2",
        unicodes="",
    )
    width = f"  font-stretch: {WIDTHS[0][0]}% {WIDTHS[-1][0]}%;\n"
    (folder / "index.css").write_text(css.replace("  font-display", f"{width}  font-display"))


def build_static(family: str, italic: bool) -> list[Path]:
    out = FONTS / "ttf" / source_of(family, italic)
    fontmake(source_of(family, italic), "-o", "ttf", "-i", "--output-dir", str(out))
    return sorted(out.glob("*.ttf"))


def finish_static(path: Path) -> None:
    from ttfautohint import ttfautohint

    target = FONTS / "ttf" / path.name
    if path.name.startswith("VietnamUISign"):  # hinting flattens its low tilde into a macron
        font = TTFont(path)
        smooth_unhinted(font)
    else:
        ttfautohint(in_file=str(path), out_file=str(target), no_info=True)
        font = TTFont(target)
        font["head"].flags |= 1 << 3  # integer ppem, needed by the hinting
    font.save(target)
    to_woff2(target)


def to_woff2(path: Path) -> None:
    font = TTFont(path)
    font.flavor = "woff2"
    font.save(FONTS / "webfonts" / f"{path.stem}.woff2")


def build_web(family: str, italic: bool, folder: Path, suffix: str = "") -> str:
    """Copy the variable font of one slope for the web and return its CSS.

    One file, not a file per script: with the letters of a script in another file, browsers
    build them from a base letter and a combining mark, which draws the wrong ď, ť and ľ.
    """
    name = FAMILIES[family]
    stem = f"{name.lower().replace(' ', '-')}{suffix}{'-italic' if italic else ''}"
    source = FONTS / "webfonts" / f"{source_of(family, italic)}[{axes_of(family)}].woff2"
    axis = weight_axis(TTFont(source))

    shutil.copy(source, folder / "files" / f"{stem}.woff2")
    return FACE.format(
        family=name,
        style="italic" if italic else "normal",
        weights=f"{int(axis.minValue)} {int(axis.maxValue)}",
        file=f"{stem}.woff2",
        unicodes="",
    )


# The serif has an axis of size, which doubles its file. Most pages set text at one size and
# headings at another, so the web gets each on its own: {name in CSS: size in points}.
SERIF_WEB = {"Vietnam UI Serif": 12, "Vietnam UI Serif Display": 36}


def build_serif_web(name: str, italic: bool, folder: Path) -> str:
    """The Latin part at one size, and Greek and Cyrillic in a file that loads when needed."""
    font = instantiateVariableFont(
        TTFont(FONTS / "variable" / f"{source_of('VietnamUISerif', italic)}[opsz,wght].ttf"),
        {"opsz": SERIF_WEB[name]},
    )
    data = io.BytesIO()
    font.save(data)
    everything = set(font.getBestCmap())
    apart = {c for c in everything if any(a <= c <= b for a, b in GREEK_CYRILLIC)}
    apart -= {ord(c) for c in "ΔΩμπ"}  # Latin text uses these as signs
    stem = f"{name.lower().replace(' ', '-')}{'-italic' if italic else ''}"
    css = []
    for suffix, characters in (("-greek-cyrillic", apart), ("", everything - apart)):
        file = f"{stem}{suffix}.woff2"
        subset_to(io.BytesIO(data.getvalue()), folder / "files" / file, characters)
        span = ", ".join(f"U+{a:X}-{b:X}" for a, b in GREEK_CYRILLIC)
        css.append(
            FACE.format(
                family=name,
                style="italic" if italic else "normal",
                weights="200 900",
                file=file,
                unicodes=f"\n  unicode-range: {span};" if suffix else "",
            )
        )
    return "\n".join(css)


def subset_to(source: io.BytesIO, target: Path, characters: set[int]) -> None:
    """Without small capitals and vertical metrics: they are in the full file."""
    font = TTFont(source)
    tables = (font[tag].table.FeatureList for tag in ("GSUB", "GPOS"))
    features = {record.FeatureTag for table in tables for record in table.FeatureRecord}
    options = Options()
    options.layout_features = sorted(features - {"aalt", "smcp", "c2sc"})
    options.name_IDs = ["*"]
    options.notdef_outline = True
    options.glyph_names = False
    options.drop_tables += ["vhea", "vmtx", "VVAR"]
    subsetter = Subsetter(options)
    subsetter.populate(unicodes=characters)
    subsetter.subset(font)
    font.flavor = "woff2"
    font.save(target)


def fallback_css(family: str, fallbacks: list) -> str:
    font = TTFont(FONTS / "variable" / f"{family}[{axes_of(family)}].ttf")
    em, hhea = font["head"].unitsPerEm, font["hhea"]
    return "\n".join(
        FALLBACK_FACE.format(
            family=FAMILIES[family],
            weight=weight,
            local=", ".join(f"local('{name}')" for name in names),
            scale=scale,
            ascent=hhea.ascent / em / scale,
            descent=-hhea.descent / em / scale,
        )
        for weight, names, scale in fallbacks
    )


def build_serif_package(folder: Path) -> None:
    text, display = (
        [build_serif_web(name, italic, folder) for italic in (False, True)] for name in SERIF_WEB
    )
    text.append(fallback_css("VietnamUISerif", SERIF_FALLBACKS))
    (folder / "index.css").write_text("\n".join(text))
    (folder / "display.css").write_text("\n".join(display))
    # Every size, script and small capital, for those who set books.
    full = [build_web("VietnamUISerif", italic, folder, "-full") for italic in (False, True)]
    (folder / "full.css").write_text("\n".join(full))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--variable", action="store_true", help="skip the static fonts")
    options = parser.parse_args()

    if FONTS.exists():
        shutil.rmtree(FONTS)
    for folder in ("variable", "ttf", "webfonts", "web/files"):
        (FONTS / folder).mkdir(parents=True)

    for package in PACKAGES.values():
        if (package / "files").exists():
            shutil.rmtree(package / "files")
        (package / "files").mkdir()

    with ProcessPoolExecutor(6) as pool:
        jobs = [pool.submit(build_variable, *style) for style in STYLES]
        jobs.append(pool.submit(build_sign))
        if not options.variable:
            static = [pool.submit(build_static, *style) for style in STYLES]
            static.append(pool.submit(build_static, "VietnamUISign", False))
            jobs += [pool.submit(finish_static, path) for job in static for path in job.result()]
        for job in jobs:
            job.result()
    slopes = (False, True)
    sans = [build_web("VietnamUISans", italic, FONTS / "web") for italic in slopes]
    sans.append(fallback_css("VietnamUISans", FALLBACKS))
    (FONTS / "web" / "index.css").write_text("\n".join(sans))
    mono = PACKAGES["VietnamUIMono"]
    css = [build_web("VietnamUIMono", italic, mono) for italic in slopes]
    (mono / "index.css").write_text("\n".join(css))
    build_serif_package(PACKAGES["VietnamUISerif"])
    build_sign_package(PACKAGES["VietnamUISign"])
    for style in [*STYLES, ("VietnamUISign", False)]:
        if (FONTS / "ttf" / source_of(*style)).exists():
            shutil.rmtree(FONTS / "ttf" / source_of(*style))
    print(f"{len(list(FONTS.rglob('*.[tw]*')))} fonts in {FONTS.relative_to(ROOT)}/")


if __name__ == "__main__":
    main()
