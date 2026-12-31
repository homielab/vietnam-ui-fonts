import pytest
from fontTools.pens.areaPen import AreaPen


@pytest.mark.parametrize(
    "characters",
    [
        "ǎǐǒǔǍǏǑǓ",
        "ǖǘǚǜǕǗǙǛ",
        "ΩΔΤΦπτφω\u03bc\u2126\u2206∑√∞",
        "←↑→↓↔↕↖↗↘↙✓✕★☆",
        "⌘⇧⌥⌃⌫↵⏎",
        "′″₿№\u2011",
    ],
    ids=["caron", "pinyin-u", "math", "arrows", "keys", "marks"],
)
def test_has_symbols(font, characters):
    assert [c for c in characters if ord(c) not in font.cmap] == []


def test_decomposed_carons_compose(font):
    for composed, decomposed in (("ǎ", "a\u030c"), ("ǐ", "i\u030c"), ("ǚ", "u\u0308\u030c")):
        assert font.shape(decomposed) == font.shape(composed)


def test_accents_attach_to_j(font):
    """The accent sits above the letter, whose dot gives way, and not after it."""
    assert font.names("j\u0301")[0] == font.cmap[0x0237]
    for text in ("j\u0301", "J\u0301"):
        (_, advance, _, _), (_, accent_advance, accent_x, _) = font.shape(text)
        assert accent_advance == 0
        assert -advance < accent_x < 0


def test_symbols_get_heavier_with_the_weight(variable):
    """Masters that don't match would fold the outline between them."""
    for character in "ΩΔΤΦπτφω∑√∞←↑→↓↔↕↗✓✕★☆⌘⇧⌥⌃⌫↵′″₿№":
        areas = []
        for weight in range(100, 901, 100):
            glyphs = variable.tt.getGlyphSet(location={"wght": weight})
            pen = AreaPen(glyphs)
            glyphs[variable.cmap[ord(character)]].draw(pen)
            areas.append(abs(pen.value))
        assert areas == sorted(areas), character
