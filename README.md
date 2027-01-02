# Vietnam UI Sans, Mono, Serif and Sign

Four typefaces made for Vietnamese: a sans serif for interfaces, a monospaced one for code, terminals and tables, a serif for reading and titles, and capitals for signs and posters. Part of the [Vietnam UI](https://github.com/homielab/vui) project. The Sans and the Mono are based on [Be Vietnam Pro](https://github.com/bettergui/BeVietnamPro), the Serif on [Literata](https://github.com/googlefonts/literata); the Sign is drawn from scratch.

*Font chữ của dự án [Vietnam UI](https://vui.homielab.com), Sans và Mono phát triển từ [Be Vietnam Pro](https://github.com/bettergui/BeVietnamPro), Serif từ [Literata](https://github.com/googlefonts/literata), Sign vẽ mới.*

![Specimen: weights, Vietnamese accents, tabular figures and symbols](documentation/specimen.png)

**Sans:** nine weights, upright and italic, variable and static. Covers Vietnamese, pinyin and most European languages in Latin script.

## Use

```sh
bun add @homielab/vietnam-ui-sans
```

```css
@import '@homielab/vietnam-ui-sans';

body {
  font-family: 'Vietnam UI Sans', 'Vietnam UI Sans Fallback', system-ui, sans-serif;
}
```

Without a build step, load it from jsDelivr in the `<head>`, then set `font-family` as above:

```html
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/@homielab/vietnam-ui-sans@1/fonts/web/index.css">
```

The fallback is Arial scaled to the same size, so text does not jump while the font loads.

Give Vietnamese text a line height of 1.5 or more: at less, `ệ` can touch an `Ẳ` on the line below.

### On your computer

For Figma, Office, editors and every other app. Installs all four fonts for your account, without administrator rights; run it again to update.

macOS, Linux:

```sh
curl -fsSL https://vui.homielab.com/fonts.sh | sh
```

Windows 10 (1809) or later, in PowerShell:

```powershell
irm https://vui.homielab.com/fonts.ps1 | iex
```

To pick fonts or uninstall, see the top of [install.sh](install.sh) and [install.ps1](install.ps1). By hand: install the files in `static` from the [releases](https://github.com/homielab/vietnam-ui-fonts/releases).

### Features

| Feature | What it does |
| --- | --- |
| `tnum` | Digits and math signs of equal width (`font-variant-numeric: tabular-nums`) |
| `frac` | Fractions: `14/67` |
| `case` | Brackets, colons, dashes and angle quotes aligned to capitals |
| `ss01` | Double-storey `a` |
| `ss02` | `I l 0 6 9` drawn to be told apart: codes, account numbers, plates |
| `zero` | Slashed zero |
| `liga` | On by default: `ff`, `fi`, `ffi`, and `:dd:` for `₫`, `:star:` for a star |

At 14 px, the ink between a marked letter and the one most like it, in pixels, higher is easier to tell apart: Vietnam UI Sans 3.40, Be Vietnam Pro 3.21, Noto Sans 2.50, Open Sans 2.24, Inter 2.21, Roboto 2.21. No two letters touch in Regular or Bold; in Roboto Bold 228 pairs do. All sizes are in the [benchmark](documentation/benchmark-sans.md) (at 12 px Be Vietnam Pro is ahead); run it with `uv run scripts/benchmark_text.py sans`.

## Vietnam UI Mono

![Vietnam UI Mono in two editor windows, with the themes Men Ngọc and Sơn Mài](documentation/mono-editor.png)

A coding font whose Vietnamese you can read at 12 px. Eight weights, 100 to 800, upright and italic.

```sh
bun add @homielab/vietnam-ui-mono
```

```css
@import '@homielab/vietnam-ui-mono';

code {
  font-family: 'Vietnam UI Mono', ui-monospace, monospace;
}
```

### Why this one

![Bars: at 12 px a Vietnamese letter differs from the one most like it by 2.81 pixels in Vietnam UI Mono, 2.00 in JetBrains Mono, 1.91 in Roboto Mono, 1.90 in Source Code Pro, 1.66 in IBM Plex Mono, 1.53 in Geist Mono; beside them the same words enlarged](documentation/mono-tones.png)

At the size of code, a tone is a few grey pixels, and `ẩ` easily passes for `ấ`. Here tones are larger, sit at the shoulder of the circumflex, and never touch it. Vietnamese letters are 28 to 48% further apart than in JetBrains Mono, at every size from 11 to 14 px, in Regular and Bold.

| | Vietnam UI Mono | JetBrains Mono | Fira Code | Source Code Pro | Roboto Mono | IBM Plex Mono | Geist Mono |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Vietnamese letters, of 147 | **147** | **147** | 54 | **147** | **147** | **147** | 146 |
| Vietnamese told apart, 12 px | **2.81** | 2.00 | – | 1.90 | 1.91 | 1.66 | 1.53 |
| Code told apart, 12 px | **8.52** | 8.16 | 7.96 | 7.31 | 7.82 | 7.44 | 8.02 |
| Spread of darkness, less is calmer | **0.144** | 0.150 | 0.194 | 0.213 | 0.185 | 0.174 | 0.177 |
| Ligatures, of the 139 of JetBrains Mono | **139** | 138 | 131 | 0 | 0 | 0 | 0 |
| Box drawing without gaps, of 16 tries | **16** | 8 | **16** | **16** | 0 | 8 | 11 |
| Characters | 1034 | 976 | **1551** | 1334 | 876 | 930 | 889 |
| Weights | 8 | 8 | 5 | 8 | 7 | 7 | **9** |
| Variable web font | **69 KB** | 70 KB | 104 KB | 88 KB | 103 KB | – | **69 KB** |

All 52 measures are in the [benchmark](documentation/benchmark.md). Run it yourself, also on a font of your own:

```sh
uv run scripts/build.py --variable
uv run scripts/benchmark.py --font my-font.ttf
```

**Choose another** if you write no Vietnamese and want more languages or signs (Fira Code, Source Code Pro), or an italic with letters of its own: this one is the upright, leaning.

### In your editor and terminal

![A report in a terminal: a table of sales in đồng, test results in a rounded box, a file tree](documentation/mono-terminal.png)

The pictures use the Vietnam UI themes, which take their colours from Vietnamese crafts: **Men Ngọc**, light, after Lý dynasty celadon, and **Sơn Mài**, dark, after lacquer and gold leaf. Every syntax colour has a contrast of at least 7:1.

```sh
code --install-extension homielab.vietnam-ui
```

```json
{
  "editor.fontFamily": "'Vietnam UI Mono', monospace",
  "editor.fontLigatures": true,
  "terminal.integrated.fontFamily": "'Vietnam UI Mono'",
  "workbench.colorTheme": "Vietnam UI Sơn Mài"
}
```

Install the font [on your computer](#on-your-computer) first. The themes are also made for [Zed, Neovim, Helix, tmux and nine terminals](https://vui.homielab.com/en/editor-themes/).

### Icons for terminals: Vietnam UI Mono NF

Prompts and tools such as Starship, Powerlevel10k, eza, lazygit and many Neovim setups draw the icons of [Nerd Fonts](https://www.nerdfonts.com). Vietnam UI Mono NF is the Mono with all of them, more than 10,000, in five weights, 300 to 700, upright and italic. Letters and ligatures are the same; separators fill the line without gaps.

```sh
curl -fsSL https://vui.homielab.com/fonts.sh | sh -s -- mono-nerd
```

Then choose `Vietnam UI Mono NF` in the terminal. Ghostty, Kitty and WezTerm bring these icons themselves: the plain Mono is enough there. The icons keep their own licenses, listed in [ICONS.txt](documentation/ICONS.txt).

### Details

- Every character is exactly 600 units wide, a mark over a letter takes no room, and there is no kerning.
- Vietnamese capitals with two accents, such as `Ẵ`, fit inside the line. Box drawing joins at a line height of 1.32 or less.
- Latin, Greek and Cyrillic, every character of JetBrains Mono among them.

| Feature | What it does |
| --- | --- |
| `calt` | Ligatures such as `->`, `!==`, `<=>`, keeping their width. On by default in browsers: `font-variant-ligatures: none` turns them off |
| `ss01` | Single-storey `a`, as in the Sans |
| `ss02` | Zero without a slash |
| `case` | Dashes and angle quotes aligned to capitals |

## Vietnam UI Serif

![An article and a ledger set in Vietnam UI Serif, with small labels in the Sans and code in the Mono](documentation/serif.png)

A serif for long reading and for titles, based on [Literata](https://github.com/googlefonts/literata). Eight weights, 200 to 900, with a true italic, small capitals, Greek and Cyrillic.

```sh
bun add @homielab/vietnam-ui-serif
```

```css
@import '@homielab/vietnam-ui-serif';
@import '@homielab/vietnam-ui-serif/display.css';

article {
  font-family: 'Vietnam UI Serif', 'Vietnam UI Serif Fallback', Georgia, serif;
}
h1 {
  font-family: 'Vietnam UI Serif Display', Georgia, serif;
}
```

| File | For |
| --- | --- |
| `index.css` | Text up to about 24 px: 116 KB a style |
| `display.css` | Titles, with finer strokes: 121 KB a style |
| `full.css` | Every size on one axis (`opsz`), with small capitals: 440 KB a style. Use it instead of the other two |

Greek and Cyrillic load only on pages that have them.

**Vietnamese reads better than in any serif we measured.** No accent touches its neighbour, as in `Sĩ`, `Tế` or `thể)`, and tones are easier to tell apart:

| | Vietnam UI Serif | Literata | Source Serif 4 | Noto Serif | EB Garamond | Alegreya |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Pairs that touch, Regular, of 5976 | **0** | 7 | 6 | 11 | 67 | 73 |
| Pairs that touch, Bold | **0** | 14 | 10 | 21 | 104 | 156 |
| Told apart, 16 px, Regular | **5.00** | 4.33 | 3.75 | 3.55 | 2.93 | 2.98 |
| Told apart, 16 px, Bold | **7.75** | 6.70 | 5.27 | 4.97 | 4.45 | 4.87 |

The numbers are in the [benchmark](documentation/benchmark-serif.md); run it with `uv run scripts/benchmark_text.py serif`.

Changes from Literata 3.103: 4.5% larger, so its letters and lines are as tall as those of the Sans; tones sit at the shoulder of the circumflex and are a little larger; about 2,800 new kerning pairs for accents; arrows, check boxes, keys and `₿ ฿ ℃ ⌀` from the Sans.

## Vietnam UI Sign

![Street names of Hanoi in white capitals on blue, beside a red and white pole](documentation/sign.png)

Capitals after the blue street signs of Hanoi: narrow, heavy, straight sides, flat marks. For signs, shop fronts, menus, tickets, timetables, posters and video titles.

```sh
bun add @homielab/vietnam-ui-sign
```

```css
@import '@homielab/vietnam-ui-sign';

.sign {
  font-family: 'Vietnam UI Sign', 'Arial Narrow', sans-serif;
  font-stretch: 100%; /* to 150% */
}
```

- One weight, and one axis of width (`wdth`, 100 to 150): set the street name narrow and the small word above it wide, as on the signs. Installed on a computer it has three widths: Regular, Expanded and Wide.
- Small letters come out as capitals, so text needs no retyping. Choose the Sans for paragraphs, passwords and codes.
- Every Vietnamese letter, with two accents inside the line too; the letters of the other languages the Sans covers (Polish, Czech, Hungarian, Romanian, Turkish, Baltic, Pinyin and more); currencies, fractions, and the arrows, ticks, stars and small figures of notices and price boards. `tnum` lines up figures in prices and timetables.
- The web file is 24 KB.

The drawing is made by `scripts/draw_sign.py`; nothing is traced from a sign or another font. `scripts/measure_sign.py` reads stems, clearances and white space back from the built font into `documentation/sign-measures.json`, the numbers behind the drawings in the docs.

## Changes from Be Vietnam Pro

- Added tabular figures.
- Added `ǎ ǐ ǒ ǔ ǖ ǘ ǚ ǜ`, `ș ț ģ ķ ļ ņ ŗ`, `ȷ ˝`, `Ω Δ Τ Φ μ π τ φ ω ∑ √ ∞`, `← ↑ → ↓ ↔ ↕ ↖ ↗ ↘ ↙ ✓ ✕ ★ ☆`, `⌘ ⇧ ⌥ ⌃ ⌫ ↵`, `′ ″ ₿ №`.
- Added shapes and boxes `▲ ▼ ◀ ▶ ● ○ ■ □ ◆ ◇ ☐ ☑ ☒ ✗ ⋮ ⋯`, `⇐ ⇒ ⇔`, `℃ ℉ ⌀ ⅓ ⅔ ∅ ∂ ∫ ∏ ≡ ∈ ∉`, `₭ ฿ ₩ ₹ ₱ ₽`, and spaces of fixed width.
- Fixed `Ľ`, italic `ĺ` and `¤`, italic dashes and comma accents.
- Fixed Vietnamese accents running into the next character, as in `thứ?`, `thể)` and `Tư”`, and a few tight italic pairs, as in `QA` and `XY`.
- Fixed accents of 12 more languages running into the next character, as in `ąj`, `ľk` and `ï)`, and `(j`.
- Fixed fractions such as `¾` running into the next character.
- Removed the `:be:` ligature, a company logo.

Everything else keeps its shape and spacing. Changes in each version: [CHANGELOG](CHANGELOG.md).

Known issue: Excel on Windows may shift cells that contain characters such as `ü` or `€` ([original report](https://github.com/bettergui/BeVietnamPro/issues/13)).

## Build

With [uv](https://docs.astral.sh/uv/), from `sources/*.glyphs` to `fonts/`:

```sh
uv run scripts/build.py
uv run pytest
```

`uv run scripts/build_nerd.py` then makes Vietnam UI Mono NF and its zip from the built Mono, in `fonts/nerd/`.

The sources of the Mono are drawn by `scripts/draw_mono.py` from those of the Sans. After a change to either, run `uv run scripts/draw_mono.py` first. Those of the Sign come from `scripts/draw_sign.py`.

## Credits

Literata is by Veronika Burian and José Scaglione, with Irene Vlachou (Greek) and Vera Evstafieva (Cyrillic), of [TypeTogether](https://www.type-together.com). Be Vietnam Pro is by Lâm Bảo, Tony Le and ViệtAnh Nguyễn of [Yellow Type Foundry](https://yellowtype.com/), with Rosalie Wagner. None of them is involved in these fonts; report problems [here](https://github.com/homielab/vietnam-ui-fonts/issues).

## License

[SIL Open Font License 1.1](OFL.txt): free for any use, also commercial. Modified versions keep this license; the font cannot be sold on its own.
