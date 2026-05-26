from src.normalize import normalize


def test_lowercase_and_strip_punct():
    assert normalize("Koramangala!") == "koramangala"


def test_whitespace_collapsed():
    assert normalize("  HSR   Layout  ") == "hsr layout"


def test_devanagari_to_latin():
    out = normalize("कोरमंगला")
    assert "koraman" in out or out.startswith("k")


def test_empty_and_none():
    assert normalize("") == ""
    assert normalize(None) == ""


def test_idempotent():
    assert normalize(normalize("HSR Layout.")) == normalize("HSR Layout.")
