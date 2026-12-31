# /// script
# requires-python = ">=3.12"
# dependencies = ["brotli", "fonttools", "numpy", "pillow", "uharfbuzz"]
# ///
"""Measure Vietnam UI Mono against other coding fonts.

uv run scripts/build.py --variable     first, the font to measure
uv run scripts/benchmark.py            print the results (about a minute)
uv run scripts/benchmark.py --write    also write documentation/benchmark.md and benchmark.json
uv run scripts/benchmark.py --check    fail when it falls behind JetBrains Mono anywhere
uv run scripts/benchmark.py --font my.ttf [--font other.ttf]    add fonts of your own

The other fonts are downloaded once, at a fixed commit of google/fonts, into .cache/fonts. What
each number means, and which way is better, is in MEASURES.
"""

import argparse
import io
import json
import string
import sys
import unicodedata
import urllib.request
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / ".cache" / "fonts"
OURS, RIVAL = "Vietnam UI Mono", "JetBrains Mono"
SOURCE = (
    "https://raw.githubusercontent.com/google/fonts/d50d12f162efc7bde4ce60f64b03949c56c9f317/ofl/"
)
OTHERS = {
    RIVAL: ("jetbrainsmono/JetBrainsMono%5Bwght%5D.ttf",),
    "Fira Code": ("firacode/FiraCode%5Bwght%5D.ttf",),
    "Roboto Mono": ("robotomono/RobotoMono%5Bwght%5D.ttf",),
    "Source Code Pro": ("sourcecodepro/SourceCodePro%5Bwght%5D.ttf",),
    "Geist Mono": ("geistmono/GeistMono%5Bwght%5D.ttf",),
    "IBM Plex Mono": ("ibmplexmono/IBMPlexMono-Regular.ttf", "ibmplexmono/IBMPlexMono-Bold.ttf"),
}
SIZES = (11, 12, 13, 14)
FINE = 16  # a screen pixel is drawn as 16 × 16, then averaged
TONES = ["", "\u0300", "\u0301", "\u0303", "\u0309", "\u0323"]
BASES = ["aăâ", "eê", "oôơ", "uư", "i", "y"]
CODE = [[chr(code) for code in range(33, 127)]]
LOOKALIKES = [
    "0O",
    "1l",
    "1I",
    "lI",
    "I|",
    "l|",
    "5S",
    "2Z",
    "8B",
    "6b",
    "9g",
    "rn",
    "cl",
    "vy",
    "uv",
    "nh",
    "ce",
    "oe",
    "DO",
    "QO",
    "CG",
    "EF",
    ".,",
    ":;",
    "({",
    "[(",
    "'`",
    "\"'",
    "-~",
    "!|",
    "i1",
    "ij",
]
# The 139 runs of signs JetBrains Mono joins.
RUNS = [
    r"--",
    r"---",
    r"-->",
    r"-|",
    r"->",
    r"->>",
    r"-<",
    r"-<<",
    r"-~",
    r"{|",
    r"[|",
    r"[||]",
    r"[<",
    r"]#",
    r"..",
    r"...",
    r"..<",
    r".?",
    r".=",
    r"::",
    r":::",
    r"::=",
    r":?",
    r":?>",
    r":=",
    r":>",
    r":<",
    r";;",
    r"!!",
    r"!=",
    r"!==",
    r"?.",
    r"?:",
    r"??",
    r"?=",
    r"***",
    r"*>",
    r"*/",
    r"#(",
    r"#{",
    r"#[",
    r"#:",
    r"#!",
    r"#?",
    r"##",
    r"###",
    r"####",
    r"#=",
    r"#_",
    r"#_(",
    r"/*",
    r"/=",
    r"/==",
    r"/>",
    r"//",
    r"//=",
    r"///",
    r"_|_",
    r"__",
    r"@_",
    r"&&",
    r"&&&",
    r"&=",
    r"|-",
    r"|->",
    r"|}",
    r"|]",
    r"||",
    r"||-",
    r"|||",
    r"|||>",
    r"||=",
    r"||>",
    r"|=",
    r"|=>",
    r"|>",
    r"$>",
    r"++",
    r"+++",
    r"+>",
    r"=:=",
    r"=!=",
    r"==",
    r"===",
    r"==>",
    r"=>",
    r"=>>",
    r"=<<",
    r"=/=",
    r">-",
    r">->",
    r">]",
    r">:",
    r">=",
    r">=>",
    r">>",
    r">>-",
    r">>=",
    r">>>",
    r"<-",
    r"<--",
    r"<-|",
    r"<->",
    r"<-<",
    r"<:",
    r"<!--",
    r"<*",
    r"<*>",
    r"<|",
    r"<||",
    r"<|||",
    r"<|>",
    r"<$",
    r"<$>",
    r"<#--",
    r"<+",
    r"<+>",
    r"<=",
    r"<=|",
    r"<==",
    r"<==>",
    r"<=>",
    r"<=<",
    r"<>",
    r"<<",
    r"<<-",
    r"<<=",
    r"<<<",
    r"<~",
    r"<~>",
    r"<~~",
    r"</",
    r"</>",
    r"~-",
    r"~@",
    r"~>",
    r"~~",
    r"~~>",
    r"^=",
]


@dataclass
class Measure:
    title: str
    unit: str
    better: str  # "more", "less" or "" when neither is
    digits: int = 0


MEASURES = {
    "vietnamese": Measure("Vietnamese letters in the font, of 147", "", "more"),
    "characters": Measure("Characters in the font", "", "more"),
    "ligatures": Measure("Code ligatures, of the 139 of JetBrains Mono", "", "more"),
    "weights": Measure("Weights", "", "more"),
    "x_height": Measure("Height of small letters", "‰ of the size", "more"),
    "cap_height": Measure("Height of capitals", "‰ of the size", "more"),
    "size": Measure("Variable web font, upright", "KB", "less", 1),
    "box": Measure("Box drawing without a gap, 11 to 18 px, of 16", "", "more"),
}
for weight, name in ((400, "Regular"), (700, "Bold")):
    for part, label in (("lower", "small letters"), ("upper", "capitals")):
        for size in SIZES:
            MEASURES[f"tones_{weight}_{part}_{size}"] = Measure(
                f"Vietnamese, {label}, {name}, {size} px", "pixels", "more", 2
            )
    for part, label in (("code", "Code characters"), ("pairs", "Look-alikes such as 0O 1lI")):
        for size in SIZES:
            MEASURES[f"{part}_{weight}_{size}"] = Measure(
                f"{label}, {name}, {size} px", "pixels", "more", 2
            )
for weight, name in ((300, "Light"), (400, "Regular"), (500, "Medium"), (700, "Bold")):
    for part, label in (("lower", "small letters"), ("upper", "capitals"), ("digits", "figures")):
        MEASURES[f"even_{weight}_{part}"] = Measure(
            f"Spread of darkness, {label}, {name}", "", "less", 3
        )


def fetch(path: str) -> Path:
    file = CACHE / urllib.request.unquote(path.split("/")[-1])
    if not file.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        # The address is a constant above.
        # nosemgrep: python.lang.security.audit.dynamic-urllib-use-detected.dynamic-urllib-use-detected
        with urllib.request.urlopen(SOURCE + path, timeout=60) as answer:
            file.write_bytes(answer.read())
    return file


def at_weight(paths: list[Path], weight: int) -> bytes | None:
    """The font file at one weight; None when the family has no such weight."""
    for path in paths:
        font = TTFont(path)
        if "fvar" in font:
            axis = next(a for a in font["fvar"].axes if a.axisTag == "wght")
            if not axis.minValue <= weight <= axis.maxValue:
                return None
            font = instantiateVariableFont(font, {"wght": weight})
        elif font["OS/2"].usWeightClass != weight:
            continue
        data = io.BytesIO()
        font.save(data)
        return data.getvalue()
    return None


def face(data: bytes, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(io.BytesIO(data), size, layout_engine=ImageFont.Layout.BASIC)


def pixels(font: ImageFont.FreeTypeFont, character: str, size: int) -> np.ndarray:
    """Grey pixels as a screen shows them, at nine places between two pixels."""
    image = Image.new("L", (size * FINE * 3 // 2, size * FINE * 2), 0)
    at = (size * FINE // 4, size * FINE * 3 // 2)
    ImageDraw.Draw(image).text(at, character, font=font, fill=255, anchor="ls")
    fine = np.asarray(image, np.float32) / 255
    shots = []
    for down in (0, 5, 11):
        for right in (0, 5, 11):
            moved = fine[down:, right:]
            rows, columns = moved.shape[0] // FINE, moved.shape[1] // FINE
            blocks = moved[: rows * FINE, : columns * FINE].reshape(rows, FINE, columns, FINE)
            shots.append(blocks.mean((1, 3)).ravel())
    return np.concatenate(shots) / len(shots)


def apart(data: bytes, size: int, groups: list[list[str]]) -> tuple[float, float, str]:
    """How far each character is from the one it is most like: mean, worst, and the worst pair."""
    font, found = face(data, size * FINE), []
    for group in groups:
        drawn = np.array([pixels(font, character, size) for character in group])
        for i, character in enumerate(group):
            differ = np.abs(drawn - drawn[i]).sum(1)
            differ[i] = np.inf
            closest = int(differ.argmin())
            found.append((float(differ[closest]), character + group[closest]))
    worst = min(found)
    return sum(score for score, _ in found) / len(found), worst[0], worst[1]


def pairs(data: bytes, size: int) -> float:
    font = face(data, size * FINE)
    drawn = {c: pixels(font, c, size) for c in set("".join(LOOKALIKES))}
    return float(np.mean([np.abs(drawn[a] - drawn[b]).sum() for a, b in LOOKALIKES]))


def spread(data: bytes, characters: str) -> float:
    """Of the ink of these characters: standard deviation over mean."""
    font, ink = face(data, 400), []
    for character in characters:
        image = Image.new("L", (400, 700), 0)
        ImageDraw.Draw(image).text((60, 500), character, font=font, fill=255, anchor="ls")
        ink.append(np.asarray(image, np.float64).sum())
    return float(np.std(ink) / np.mean(ink))


def unbroken(data: bytes, font: TTFont) -> int:
    """Rows of │ as a terminal stacks them, its cell rounded to whole pixels."""
    if ord("│") not in font.getBestCmap():
        return 0
    os2, hhea, em = font["OS/2"], font["hhea"], font["head"].unitsPerEm
    typo = os2.fsSelection & (1 << 7)
    ascent, descent = (
        (os2.sTypoAscender, os2.sTypoDescender) if typo else (hhea.ascent, hhea.descent)
    )
    whole = 0
    for size in range(11, 19):
        for ratio in (1, 2):
            fine = 8
            cell = round(size * (ascent - descent) / em) * ratio
            drawn = face(data, size * ratio * fine)
            image = Image.new("L", (size * ratio * fine, cell * fine * 6), 0)
            for row in range(6):
                base = row * cell + round(
                    (cell - size * ratio * (ascent - descent) / em) / 2 + size * ratio * ascent / em
                )
                ImageDraw.Draw(image).text((0, base * fine), "│", font=drawn, fill=255, anchor="ls")
            ink = np.asarray(image, np.float32)
            rows = ink.reshape(cell * 6, fine, -1).mean(1).max(1)
            middle = rows[cell : cell * 5]
            whole += bool(middle.min() >= 0.95 * middle.max())
    return whole


def joins(path: Path) -> int:
    shaper = hb.Font(hb.Face(hb.Blob.from_file_path(str(path))))

    def names(text: str, on: bool) -> list[int]:
        buffer = hb.Buffer()
        buffer.add_str(text)
        buffer.guess_segment_properties()
        hb.shape(shaper, buffer, {"calt": on, "liga": on})
        return [info.codepoint for info in buffer.glyph_infos]

    return sum(names(f"a {run} b", True) != names(f"a {run} b", False) for run in RUNS)


def measure(name: str, paths: list[Path]) -> tuple[str, dict]:
    font = TTFont(paths[0])
    cmap, em = font.getBestCmap(), font["head"].unitsPerEm
    vowels = BASES + [group.upper() for group in BASES]
    letters = [[unicodedata.normalize("NFC", b + t) for b in g for t in TONES] for g in vowels]
    present = [c for group in [*letters, list("đĐ₫")] for c in group if ord(c) in cmap]
    web = io.BytesIO()
    flavored = TTFont(paths[0])
    flavored.flavor = "woff2"
    flavored.save(web)
    regular = at_weight(paths, 400)
    result = {
        "vietnamese": len(present),
        "characters": len(cmap),
        "ligatures": joins(paths[0]),
        "x_height": round(font["OS/2"].sxHeight / em * 1000),
        "cap_height": round(font["OS/2"].sCapHeight / em * 1000),
        "box": unbroken(regular, font),
        "worst": {},
    }
    if "fvar" in font:
        axis = next(a for a in font["fvar"].axes if a.axisTag == "wght")
        result["weights"] = int(axis.maxValue - axis.minValue) // 100 + 1
        result["size"] = len(web.getvalue()) / 1024
    else:
        result["weights"] = 7  # IBM Plex Mono: seven files, no variable font
    for weight in (400, 700):
        if not (data := at_weight(paths, weight)):
            continue
        for part, groups in (("lower", letters[:6]), ("upper", letters[6:])):
            if len(present) < 146:
                break
            for size in SIZES:
                key = f"tones_{weight}_{part}_{size}"
                result[key], worst, pair = apart(data, size, groups)
                result["worst"][key] = [round(worst, 2), pair]
        for size in SIZES:
            key = f"code_{weight}_{size}"
            result[key], worst, pair = apart(data, size, CODE)
            result["worst"][key] = [round(worst, 2), pair]
            result[f"pairs_{weight}_{size}"] = pairs(data, size)
    for weight in (300, 400, 500, 700):
        if data := at_weight(paths, weight):
            result[f"even_{weight}_lower"] = spread(data, string.ascii_lowercase)
            result[f"even_{weight}_upper"] = spread(data, string.ascii_uppercase)
            result[f"even_{weight}_digits"] = spread(data, string.digits)
    for key, item in MEASURES.items():
        if key in result:
            result[key] = round(result[key], item.digits) if item.digits else round(result[key])
    return name, result


def shown(value: float | None, item: Measure) -> str:
    return "–" if value is None else f"{value:.{item.digits}f}"


def table(results: dict[str, dict], keys: list[str]) -> list[str]:
    """Markdown, the best of each row in bold."""
    lines = ["| | " + " | ".join(results) + " |", "| --- |" + " ---: |" * len(results)]
    for key in keys:
        item = MEASURES[key]
        values = [result.get(key) for result in results.values()]
        known = [v for v in values if v is not None]
        best = max(known) if item.better == "more" else min(known)
        cells = [f"**{shown(v, item)}**" if v == best else shown(v, item) for v in values]
        title = f"{item.title} ({item.unit})" if item.unit else item.title
        lines.append(f"| {title} | " + " | ".join(cells) + " |")
    return lines


SECTIONS = {
    "Vietnamese on screen": (
        "tones_",
        (
            "How much ink, in whole pixels, a letter differs from the one it is most like: `ấ` from"
            " `ắ`, `á` or `ẩ`. Mean over all letters; more is easier to read."
        ),
    ),
    "Code on screen": (
        ("code_", "pairs_"),
        "The same for the 94 characters of ASCII, then for pairs that are often confused.",
    ),
    "An even page": (
        "even_",
        "How much the darkness of characters varies: standard deviation over mean. Less is calmer.",
    ),
    "What is in the font": (
        tuple(k for k in MEASURES if not k.startswith(("tones_", "code_", "pairs_", "even_"))),
        "Box drawing is stacked as a terminal does, with cells of whole pixels, at 1x and 2x.",
    ),
}


def report(results: dict[str, dict]) -> str:
    text = [
        "# Benchmark",
        "",
        (
            "Written by `uv run scripts/benchmark.py --write`; the script says how each number is"
            " measured. Best in bold, `–`: the font has no such weight or letters."
        ),
    ]
    for title, (prefix, note) in SECTIONS.items():
        keys = [key for key in MEASURES if key.startswith(prefix)]
        text += ["", f"## {title}", "", note, "", *table(results, keys)]
    return "\n".join(text) + "\n"


def behind(results: dict[str, dict]) -> list[str]:
    lost = []
    for key, item in MEASURES.items():
        ours, theirs = results[OURS].get(key), results[RIVAL].get(key)
        if ours is None or theirs is None or not item.better:
            continue
        if ours < theirs if item.better == "more" else ours > theirs:
            lost.append(f"{item.title}: {shown(ours, item)}, {RIVAL} {shown(theirs, item)}")
    return lost


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--write", action="store_true", help="write documentation/benchmark.*")
    parser.add_argument("--check", action="store_true", help=f"fail when behind {RIVAL}")
    parser.add_argument("--font", type=Path, action="append", default=[], help="measure this too")
    options = parser.parse_args()

    built = ROOT / "fonts" / "variable" / "VietnamUIMono[wght].ttf"
    if not built.exists():
        sys.exit("No font to measure: run `uv run scripts/build.py --variable` first")
    families = {OURS: [built]}
    families |= {path.stem: [path] for path in options.font}
    rivals = {RIVAL: OTHERS[RIVAL]} if options.check and not options.write else OTHERS
    families |= {name: [fetch(path) for path in paths] for name, paths in rivals.items()}
    with ProcessPoolExecutor() as pool:
        results = dict(pool.map(measure, families, families.values()))

    text = report(results)
    print(text)
    if options.write:
        folder = ROOT / "documentation"
        (folder / "benchmark.md").write_text(text)
        (folder / "benchmark.json").write_text(
            json.dumps(results, ensure_ascii=False, indent=2) + "\n"
        )
    lost = behind(results)
    print(
        f"Behind {RIVAL} in {len(lost)} of {len(MEASURES)}"
        + "".join(f"\n  {line}" for line in lost)
    )
    if options.check and lost:
        sys.exit(1)


if __name__ == "__main__":
    main()
