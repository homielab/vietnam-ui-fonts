# Vietnam UI Sans

An open source sans serif for interfaces, with first-class Vietnamese. It is **part of the [Vietnam UI](https://github.com/homielab/vui) project** and **based on [Be Vietnam Pro](https://github.com/bettergui/BeVietnamPro)**, whose last update was in August 2021.

*Vietnam UI Sans là font chữ của dự án [Vietnam UI](https://vui.homielab.com), phát triển tiếp từ [Be Vietnam Pro](https://github.com/bettergui/BeVietnamPro).*

Nine weights from Thin to Black, upright and italic, as variable and static fonts.

## Changes from Be Vietnam Pro

- The `:be:` ligature, which drew a company logo, is gone.
- Tabular figures (`font-variant-numeric: tabular-nums`), so numbers line up in tables and don't jump when they change.
- The acute accent of italic `ĺ` is back at its place, next to the letter.
- `¤`, the dashes and the comma accents now lean in the italic at every weight.
- New characters: `ǎ ǐ ǒ ǔ ǖ ǘ ǚ ǜ`, `Ω Δ π ∑ √ ∞`, `← ↑ → ↓ ↔`, `✓`, `′ ″`, `₿`, `№` and the non-breaking hyphen.

Everything else, letter shapes and spacing included, stays as it was drawn.

## Build

With [uv](https://docs.astral.sh/uv/):

```sh
uv run scripts/build.py    # fonts/variable, fonts/ttf, fonts/webfonts
uv run pytest              # checks the built fonts
```

The sources are `sources/*.glyphs`, one file per slope with three masters (Thin, Regular, Black). Edit them with Glyphs or with [glyphsLib](https://github.com/googlefonts/glyphsLib).

## Credits

Be Vietnam Pro was designed by Lâm Bảo, Tony Le and Vietanh Nguyen of [Yellow Type Foundry](https://yellowtype.com/), and prepared for Google Fonts by Rosalie Wagner. This repository keeps their full commit history. They are not involved in Vietnam UI Sans and do not endorse it; please report problems with this font [here](https://github.com/homielab/vietnam-ui-sans/issues), not to them.

## License

[SIL Open Font License 1.1](OFL.txt). Use it freely, also commercially, in apps, sites, documents and logos. A modified version must stay under the same license, and the font cannot be sold on its own.
