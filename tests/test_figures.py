import pytest

DIGITS = "0123456789"


@pytest.mark.parametrize("weight", [100, 250, 400, 533, 700, 900])
def test_tabular_figures_share_one_width(variable, weight):
    assert len({glyph[1] for glyph in variable.shape(DIGITS, weight, tnum=True)}) == 1


def test_static_tabular_figures_share_one_width(font):
    assert len({glyph[1] for glyph in font.shape(DIGITS, tnum=True)}) == 1


def test_tabular_math_signs_are_as_wide_as_figures(font):
    signs = "+−×÷=±<>≠≤≥≈"
    assert len({glyph[1] for glyph in font.shape("0" + signs, tnum=True)}) == 1
    assert font.shape(signs, tnum=True, pnum=True) == font.shape(signs)


def test_figures_stay_proportional_by_default(font):
    assert len({glyph[1] for glyph in font.shape(DIGITS)}) > 1
    assert font.shape(DIGITS, tnum=True, pnum=True) == font.shape(DIGITS)


def test_fractions_and_superiors_still_work(font):
    for features in ({}, {"tnum": True}):
        numerator, denominator = font.names("14", numr=True), font.names("67", dnom=True)
        assert font.names("14/67", frac=True, **features) == [*numerator, "fraction", *denominator]
        assert font.names("2", sups=True, **features) == [font.cmap[ord("²")]]
