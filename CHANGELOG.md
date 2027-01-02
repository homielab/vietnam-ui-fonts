# Changelog

What changed in each version, newest first.

## [Unreleased]

## [1.6.0] - 2027-01-03

- **Added:** Vietnam UI Sign writes the other languages of the Sans: Polish, Czech, Slovak, Hungarian, Romanian, Turkish, Latvian, Lithuanian and Pinyin (`Ł Ą Ę Ő Ș Ş Ğ Ā Ǘ` and the rest), Welsh and Maltese too.
- **Added:** signs for notices and price boards in Vietnam UI Sign: arrows to the corners and both ways `↗ ↘ ↔ ↕`, `✓ ✕ ☑ ● ■ ▲ ★`, small figures above and below (`m²`, `CO₂`), more fractions, `℃ ℉`, `₩ ₱ ₹ ฿ ₭ ₽`, `Ω ∞`, `≠ ≤ ≥ ≈`, the figure dash and the fixed spaces.
- **Fixed:** wide Vietnam UI Sign closes the gaps in `TÂY`, `LÝ`, `AV` as the narrow one does; the `4` keeps clear of the letter before it at every width.

## [1.5.0] - 2027-01-02

- **Added:** Vietnam UI Sign, capitals after the blue street signs of Hanoi for signs, posters, menus and timetables: every Vietnamese letter, one weight, a width from 100 to 150; web package `@homielab/vietnam-ui-sign`.
- **Changed:** the install commands also install Vietnam UI Sign; `sign` installs only that one.

## [1.4.0] - 2027-01-02

- **Added:** `install.sh` (macOS, Linux) and `install.ps1` (Windows) install or update the fonts with one command.
- **Added:** Vietnam UI Mono NF, the Mono with the icons of Nerd Fonts 3.5.1 for terminals, in five weights, upright and italic; `mono-nerd` in the install commands.

## [1.3.1] - 2027-01-01

- **Fixed:** Vietnam UI Mono: in `ấ ầ ẩ`, `ế ề ể`, `ố ồ ổ` and their capitals the circumflex sits over the letter; it stood 8 to 9% of the font size to one side.
- **Fixed:** the same in Vietnam UI Serif, where it stood 3 to 4% to one side.

## [1.3.0] - 2026-12-31

- **Added:** Vietnam UI Serif, a reading and title serif based on Literata, in eight weights with a true italic: no Vietnamese accents that touch, letters as tall as in the Sans, light web files; web package `@homielab/vietnam-ui-serif`.
- **Added:** Vietnam UI Mono, a coding font in eight weights, upright and italic: Vietnamese that stays readable at 12 px, Latin, Greek and Cyrillic, 143 ligatures, box drawing for terminals; web package `@homielab/vietnam-ui-mono`.
- **Added:** `scripts/benchmark.py` measures the Mono against six other coding fonts, `scripts/benchmark_text.py` the Sans and the Serif against fonts of their kind.
- **Added:** shapes `▲ ▼ ◀ ▶ ● ○ ■ □ ◆ ◇`, boxes `☐ ☑ ☒ ✗`, menu dots `⋮ ⋯`, arrows `⇐ ⇒ ⇔`.
- **Added:** `℃ ℉ ⌀ ⅓ ⅔ ∅ ∂ ∫ ∏ ≡ ∈ ∉` and the currencies `₭ ฿ ₩ ₹ ₱ ₽`.
- **Added:** thin, hair, narrow no-break, figure, punctuation, en, em and zero-width spaces.
- **Added:** `case` also raises `- – — « » ‹ ›` to the middle of capitals, as in `TP-HCM`.
- **Fixed:** fractions such as `½` and `¾` no longer run into the next character.

## [1.2.0] - 2026-12-31

- **Added:** `ȷ ˝ Τ Φ`.
- **Fixed:** accents typed after `j` and `J` sit in place, as in Dutch `íj́` and `ÍJ́`.
- **Fixed:** with `ss02` on, `ł` no longer touches the letter after it, as in `żółty` and `łza`.
- **Fixed:** in the ExtraLight weight, `ąj`, `Ęj`, `ųj` and `Tī` no longer touch.

## [1.1.1] - 2026-12-29

- **Fixed:** accented letters of 12 more languages no longer touch the character beside them: `ąj`, `ľk`, `ď”`, `ï)`, `Yï`.
- **Fixed:** `(j` and `{j` no longer touch.
- **Fixed:** the comma below `ș ț ģ ķ ļ ņ ŗ` gets heavier in the bold weights.

## [1.1.0] - 2026-12-29

- **Added:** stylistic set `ss02`, where `I l 0 6 9` are easy to tell apart, and a slashed zero (`zero`).
- **Added:** keyboard keys `⌘ ⇧ ⌥ ⌃ ⌫ ↵`, arrows `↕ ↖ ↗ ↘ ↙`, and `✕ ★ ☆`.
- **Added:** `Vietnam UI Sans Fallback` in the web package, so text does not jump while the font loads.
- **Changed:** with `tabular-nums`, `+ − × ÷ =` and the other math signs are as wide as digits, so columns with signs line up.

## [1.0.1] - 2026-12-29

- **Fixed:** `import '@homielab/vietnam-ui-sans'` passes the type check in TypeScript projects such as Next.js.

## [1.0.0] - 2026-12-29

First version, based on Be Vietnam Pro 1.002.

- **Added:** tabular figures; `ǎ ǐ ǒ ǔ ǖ ǘ ǚ ǜ`, `ș ț ģ ķ ļ ņ ŗ`, `Ω Δ μ π τ φ ω ∑ √ ∞`, `← ↑ → ↓ ↔ ✓ ′ ″ ₿ №`; a web package, `@homielab/vietnam-ui-sans`.
- **Fixed:** Vietnamese accents touching the next character (`thứ?`, `thể)`); `Ľ`; italic `ĺ`, `¤`, dashes and comma accents.
- **Removed:** the `:be:` ligature, a company logo.
