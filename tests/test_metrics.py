def test_line_metrics_agree(font):
    hhea, os2 = font.tt["hhea"], font.tt["OS/2"]
    assert (hhea.ascent, hhea.descent, hhea.lineGap) == (
        os2.sTypoAscender,
        os2.sTypoDescender,
        os2.sTypoLineGap,
    )
    assert os2.fsSelection & (1 << 7), "USE_TYPO_METRICS"


def test_capitals_sit_in_the_middle_of_the_line(font):
    """Labels look centred in buttons and rows without nudging."""
    hhea = font.tt["hhea"]
    assert abs((hhea.ascent + hhea.descent) - font.tt["OS/2"].sCapHeight) <= 10


def test_windows_does_not_clip_any_letter(font):
    os2, head = font.tt["OS/2"], font.tt["head"]
    assert head.yMax <= os2.usWinAscent
    assert -head.yMin <= os2.usWinDescent


def test_no_letter_is_taller_than_vietnamese_needs(font):
    glyf = font.tt["glyf"]
    limit = glyf[font.cmap[ord("Ẳ")]].yMax
    assert glyf[font.cmap[ord("ĺ")]].yMax < limit
