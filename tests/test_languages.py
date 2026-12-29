import pytest

ALPHABETS = {
    "Czech": "áčďéěíňóřšťúůýž",
    "French": "àâæçéèêëîïôœùûüÿ",
    "German": "äöüß",
    "Hungarian": "áéíóöőúüű",
    "Latvian": "āčēģīķļņšūž",
    "Lithuanian": "ąčęėįšųūž",
    "Pinyin": "āáǎàēéěèīíǐìōóǒòūúǔùüǖǘǚǜ",
    "Polish": "ąćęłńóśźż",
    "Romanian": "ăâîșț",
    "Slovak": "áäčďéíĺľňóôŕšťúýž",
    "Spanish": "áéíñóúü¿¡",
    "Turkish": "çğıöşü",
}


@pytest.mark.parametrize("language", ALPHABETS)
def test_covers_the_alphabet(font, language):
    letters = ALPHABETS[language] + ALPHABETS[language].replace("ß", "").replace("ı", "İ").upper()
    assert [letter for letter in letters if ord(letter) not in font.cmap] == []
