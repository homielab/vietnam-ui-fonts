from conftest import STATIC, VARIABLE

FAMILY = "Vietnam UI Sans"


def test_family_name(font):
    name = font.tt["name"]
    assert (name.getDebugName(16) or name.getDebugName(1)) == FAMILY
    assert name.getDebugName(4).startswith(FAMILY)
    assert name.getDebugName(6).startswith("VietnamUISans")


def test_keeps_the_license_and_the_original_copyright(font):
    name = font.tt["name"]
    assert "2021 The Be Vietnam Pro Project Authors" in name.getDebugName(0)
    assert "SIL Open Font License" in name.getDebugName(13)
    assert font.tt["OS/2"].fsType == 0


def test_describes_where_it_comes_from(font):
    description = font.tt["name"].getDebugName(10)
    assert "https://github.com/homielab/vui" in description
    assert "https://github.com/bettergui/BeVietnamPro" in description


def test_variable_instances_have_their_own_postscript_prefix(variable):
    prefix = variable.tt["name"].getDebugName(25)
    assert prefix == ("VietnamUISansItalic" if variable.italic else "VietnamUISansRoman")


def test_italic_is_marked_italic(font):
    assert bool(font.tt["head"].macStyle & 2) == font.italic
    assert bool(font.tt["OS/2"].fsSelection & 1) == font.italic


def test_every_weight_is_built(variable):
    axis = variable.tt["fvar"].axes[0]
    assert (axis.axisTag, axis.minValue, axis.defaultValue, axis.maxValue) == (
        "wght",
        100,
        400,
        900,
    )
    assert len(variable.tt["fvar"].instances) == 9
    assert len(VARIABLE) == 2 and len(STATIC) == 18


def test_no_third_party_logo(font):
    assert len(font.names(":be:")) == 4
