"""Centralized text normalization for ASR evaluation."""
from __future__ import annotations

import re
import unicodedata

try:
    from indic_transliteration import sanscript
    from indic_transliteration.sanscript import transliterate
    _HAS_INDIC = True
except ImportError:
    _HAS_INDIC = False


_DEVANAGARI_RE = re.compile(r"[ऀ-ॿ]")
_PUNCT_RE = re.compile(r"[^\w\s]", flags=re.UNICODE)
_WS_RE = re.compile(r"\s+")


def _strip_diacritics(text: str) -> str:
    nfd = unicodedata.normalize("NFD", text)
    return "".join(c for c in nfd if not unicodedata.combining(c))


def _devanagari_to_latin(text: str) -> str:
    if not _HAS_INDIC:
        return text
    out = transliterate(text, sanscript.DEVANAGARI, sanscript.IAST)
    return _strip_diacritics(out)


def normalize(text: str | None) -> str:
    if not text:
        return ""
    text = unicodedata.normalize("NFKC", text)
    if _DEVANAGARI_RE.search(text):
        text = _devanagari_to_latin(text)
    text = text.lower()
    text = _PUNCT_RE.sub(" ", text)
    text = _WS_RE.sub(" ", text).strip()
    return text
