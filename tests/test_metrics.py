from src.metrics import (
    cer,
    locality_fuzzy_hit,
    locality_hit,
    locality_phonetic_hit,
    wer,
)


def test_wer_perfect():
    assert wer("hello world", "hello world") == 0.0


def test_wer_one_sub_two_words():
    assert wer("hello world", "hello mars") == 0.5


def test_cer_perfect():
    assert cer("koramangala", "koramangala") == 0.0


def test_locality_hit_exact():
    assert locality_hit("I live in Koramangala now", "Koramangala")


def test_locality_hit_miss():
    assert not locality_hit("I live in Indiranagar", "Koramangala")


def test_locality_fuzzy_hit_minor_spelling():
    assert locality_fuzzy_hit("main koramangla mein rehta hoon", "Koramangala")


def test_locality_fuzzy_multiword():
    assert locality_fuzzy_hit("rehta hoon HSR layout pas", "HSR Layout")


def test_locality_phonetic_hit():
    assert locality_phonetic_hit("byatarayanpura mein hoon", "Byatarayanapura")
