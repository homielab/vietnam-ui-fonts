# Changelog

What changed in each version, newest first.

## [Unreleased]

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
