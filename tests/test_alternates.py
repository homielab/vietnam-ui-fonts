import pytest
from conftest import VARIABLE, load
from fontTools.pens.recordingPen import RecordingPen


def drawing(font, text, **features):
    glyphs = font.tt.getGlyphSet()
    pen = RecordingPen()
    for name in font.names(text, **features):
        glyphs[name].draw(pen)
    return pen.value


@pytest.mark.parametrize("character", "IlÍỈĨỊļ069")
def test_easy_to_tell_apart_set_redraws(font, character):
    assert drawing(font, character, ss02=True) != drawing(font, character)


def test_i_and_l_differ_by_more_than_height(font):
    capital, small = (font.tt["hmtx"][font.names(c, ss02=True)[0]][0] for c in "Il")
    assert capital != small
    assert len(drawing(font, "I", ss02=True)) != len(drawing(font, "l", ss02=True))


def test_zero_can_be_slashed_alone(font):
    assert drawing(font, "0", zero=True) == drawing(font, "0", ss02=True)
    assert font.names("I6", zero=True) == font.names("I6")


@pytest.mark.parametrize("weight", [100, 330, 700, 900])
def test_works_with_tabular_figures(variable, weight):
    plain = {glyph[1] for glyph in variable.shape("0123456789", weight, tnum=True)}
    apart = variable.shape("0123456789", weight, tnum=True, ss02=True)
    assert {glyph[1] for glyph in apart} == plain and len(plain) == 1
    assert drawing(variable, "069", tnum=True, ss02=True) != drawing(variable, "069", tnum=True)


def test_set_has_a_name_for_design_tools():
    for path in VARIABLE:
        tt = load(path).tt
        records = tt["GSUB"].table.FeatureList.FeatureRecord
        names = {
            record.FeatureTag: tt["name"].getDebugName(record.Feature.FeatureParams.UINameID)
            for record in records
            if record.FeatureTag.startswith("ss")
        }
        assert names == {"ss01": "Double-storey a", "ss02": "Easy to tell apart: I l 0 6 9"}
