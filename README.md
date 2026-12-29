# Vietnam UI Sans

An open source sans serif for interfaces, with first-class Vietnamese. It is **part of the [Vietnam UI](https://github.com/homielab/vui) project** and **based on [Be Vietnam Pro](https://github.com/bettergui/BeVietnamPro)**, whose last update was in August 2021.

*Vietnam UI Sans là font chữ của dự án [Vietnam UI](https://vui.homielab.com), phát triển tiếp từ [Be Vietnam Pro](https://github.com/bettergui/BeVietnamPro).*

![Specimen: weights, Vietnamese accents, tabular figures and symbols](docs/specimen.png)

Nine weights from Thin to Black, upright and italic, as variable and static fonts. Besides Vietnamese it covers English, pinyin and most European languages written in Latin letters, from French and German to Polish, Czech and Romanian.

## Use

On the web, one variable font of about 65 KB holds all nine weights; the italic is a second file, loaded only by pages that use it.

```sh
bun add @homielab/vietnam-ui-sans
```

```css
@import '@homielab/vietnam-ui-sans';

body {
  font-family: 'Vietnam UI Sans', 'Be Vietnam Pro', system-ui, sans-serif;
}

table {
  font-variant-numeric: tabular-nums;
}
```

| Feature | CSS | What it does |
| --- | --- | --- |
| `tnum` | `font-variant-numeric: tabular-nums` | Digits of equal width |
| `frac` | `font-variant-numeric: diagonal-fractions` | `14/67` as a fraction |
| `case` | `font-feature-settings: 'case'` | Brackets and colons raised to match capitals |
| `ss01` | `font-feature-settings: 'ss01'` | Double-storey `a`, easier to tell from `o` |
| `liga` | on by default | `ff`, `fi` and `ffi`; also `:dd:` draws a `₫` and `:star:` a star |

For Figma, Office and apps, install the TTF files from the [releases](https://github.com/homielab/vietnam-ui-sans/releases).

## Changes from Be Vietnam Pro

- The `:be:` ligature, which drew a company logo, is gone.
- Tabular figures (`font-variant-numeric: tabular-nums`), so numbers line up in tables and don't jump when they change.
- The acute accent of italic `ĺ` is back at its place, next to the letter.
- The caron of `Ľ` sits to the right of the letter, as Slovak writes it.
- `¤`, the dashes and the comma accents now lean in the italic at every weight.
- New characters: `ǎ ǐ ǒ ǔ ǖ ǘ ǚ ǜ`, `Ω Δ μ π τ φ ω ∑ √ ∞`, `← ↑ → ↓ ↔`, `✓`, `′ ″`, `₿`, `№` and the non-breaking hyphen. Romanian `ș ț` and Latvian `ģ ķ ļ ņ ŗ`, drawn but left out of the original, are in.

Every other letter keeps its shape and spacing, so the font can replace Be Vietnam Pro without moving a line.

## Known issue

Excel on Windows may draw a cell higher when it contains a character outside ASCII, such as `ü` or `€` ([reported for Be Vietnam Pro](https://github.com/bettergui/BeVietnamPro/issues/13)). The line metrics are unchanged: raising them would push text off centre in buttons and change the line height of every page.

## Build

With [uv](https://docs.astral.sh/uv/):

```sh
uv run scripts/build.py    # fonts/variable, fonts/ttf, fonts/webfonts, fonts/web
uv run pytest              # checks the built fonts
```

The sources are `sources/*.glyphs`, one file per slope with three masters (Thin, Regular, Black). Edit them with Glyphs or with [glyphsLib](https://github.com/googlefonts/glyphsLib).

## Credits

Be Vietnam Pro was designed by Lâm Bảo, Tony Le and ViệtAnh Nguyễn of [Yellow Type Foundry](https://yellowtype.com/), and prepared for Google Fonts by Rosalie Wagner. This repository keeps their full commit history. They are not involved in Vietnam UI Sans and do not endorse it; please report problems with this font [here](https://github.com/homielab/vietnam-ui-sans/issues), not to them.

## License

[SIL Open Font License 1.1](OFL.txt). Use it freely, also commercially, in apps, sites, documents and logos. A modified version must stay under the same license, and the font cannot be sold on its own.
