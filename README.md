# Vietnam UI Sans

A sans serif for interfaces, made for Vietnamese. Part of the [Vietnam UI](https://github.com/homielab/vui) project, based on [Be Vietnam Pro](https://github.com/bettergui/BeVietnamPro).

*Font chữ của dự án [Vietnam UI](https://vui.homielab.com), phát triển từ [Be Vietnam Pro](https://github.com/bettergui/BeVietnamPro).*

![Specimen: weights, Vietnamese accents, tabular figures and symbols](documentation/specimen.png)

Nine weights, upright and italic, variable and static. Covers Vietnamese, pinyin and most European languages in Latin script.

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

For Figma, Office and apps, install the TTF files from the [releases](https://github.com/homielab/vietnam-ui-fonts/releases).

| Feature | What it does |
| --- | --- |
| `tnum` | Digits and math signs of equal width (`font-variant-numeric: tabular-nums`) |
| `frac` | Fractions: `14/67` |
| `case` | Brackets and colons aligned to capitals |
| `ss01` | Double-storey `a` |
| `ss02` | `I l 0 6 9` drawn to be told apart: codes, account numbers, plates |
| `zero` | Slashed zero |
| `liga` | On by default: `ff`, `fi`, `ffi`, and `:dd:` for `₫`, `:star:` for a star |

## Changes from Be Vietnam Pro

- Added tabular figures.
- Added `ǎ ǐ ǒ ǔ ǖ ǘ ǚ ǜ`, `ș ț ģ ķ ļ ņ ŗ`, `ȷ ˝`, `Ω Δ Τ Φ μ π τ φ ω ∑ √ ∞`, `← ↑ → ↓ ↔ ↕ ↖ ↗ ↘ ↙ ✓ ✕ ★ ☆`, `⌘ ⇧ ⌥ ⌃ ⌫ ↵`, `′ ″ ₿ №`.
- Fixed `Ľ`, italic `ĺ` and `¤`, italic dashes and comma accents.
- Fixed Vietnamese accents running into the next character, as in `thứ?`, `thể)` and `Tư”`, and a few tight italic pairs, as in `QA` and `XY`.
- Fixed accents of 12 more languages running into the next character, as in `ąj`, `ľk` and `ï)`, and `(j`.
- Removed the `:be:` ligature, a company logo.

Everything else keeps its shape and spacing. Changes in each version: [CHANGELOG](CHANGELOG.md).

Known issue: Excel on Windows may shift cells that contain characters such as `ü` or `€` ([original report](https://github.com/bettergui/BeVietnamPro/issues/13)).

## Build

With [uv](https://docs.astral.sh/uv/), from `sources/*.glyphs` to `fonts/`:

```sh
uv run scripts/build.py
uv run pytest
```

## Credits

Be Vietnam Pro is by Lâm Bảo, Tony Le and ViệtAnh Nguyễn of [Yellow Type Foundry](https://yellowtype.com/), with Rosalie Wagner. They are not involved in this font; report problems [here](https://github.com/homielab/vietnam-ui-fonts/issues).

## License

[SIL Open Font License 1.1](OFL.txt): free for any use, also commercial. Modified versions keep this license; the font cannot be sold on its own.
