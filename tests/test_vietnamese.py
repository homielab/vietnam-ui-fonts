import unicodedata

VOWELS = "aăâeêioôơuưyAĂÂEÊIOÔƠUƯY"
TONES = ["", "\u0300", "\u0301", "\u0303", "\u0309", "\u0323"]
LETTERS = [vowel + tone for vowel in VOWELS for tone in TONES]


def test_has_every_letter(font):
    letters = [unicodedata.normalize("NFC", letter) for letter in LETTERS] + list("đĐ₫")
    assert [letter for letter in letters if ord(letter) not in font.cmap] == []


def test_decomposed_text_looks_like_composed_text(font):
    for letter in LETTERS:
        composed = unicodedata.normalize("NFC", letter)
        decomposed = unicodedata.normalize("NFD", letter)
        assert font.shape(decomposed) == font.shape(composed), composed
