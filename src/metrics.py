"""WER, CER, and locality-level metrics. Reference and hypothesis are normalized identically before scoring."""
from __future__ import annotations

from dataclasses import dataclass

import jiwer
from metaphone import doublemetaphone
from rapidfuzz.distance import Levenshtein

from .normalize import normalize


@dataclass(frozen=True)
class SampleMetrics:
    wer: float
    cer: float
    hit: bool
    fuzzy_hit: bool
    phonetic_hit: bool


def wer(reference: str, hypothesis: str) -> float:
    ref = normalize(reference)
    hyp = normalize(hypothesis)
    if not ref:
        return float("nan")
    return float(jiwer.wer(ref, hyp))


def cer(reference: str, hypothesis: str) -> float:
    ref = normalize(reference)
    hyp = normalize(hypothesis)
    if not ref:
        return float("nan")
    return float(jiwer.cer(ref, hyp))


def locality_hit(hypothesis: str, canonical: str) -> bool:
    hyp = normalize(hypothesis)
    target = normalize(canonical)
    if not target:
        return False
    return target in hyp


def locality_fuzzy_hit(hypothesis: str, canonical: str, max_edit: int | None = None) -> bool:
    hyp = normalize(hypothesis)
    target = normalize(canonical)
    if not target:
        return False
    if max_edit is None:
        max_edit = max(2, len(target) // 10)
    target_tokens = target.split()
    hyp_tokens = hyp.split()
    window = len(target_tokens)
    if len(hyp_tokens) < window:
        return Levenshtein.distance(hyp, target) <= max_edit
    for i in range(len(hyp_tokens) - window + 1):
        candidate = " ".join(hyp_tokens[i : i + window])
        if Levenshtein.distance(candidate, target) <= max_edit:
            return True
    return False


def locality_phonetic_hit(hypothesis: str, canonical: str) -> bool:
    hyp = normalize(hypothesis)
    target = normalize(canonical)
    if not target:
        return False
    target_collapsed = target.replace(" ", "")
    target_codes = {c for c in doublemetaphone(target_collapsed) if c}
    if not target_codes:
        return False
    hyp_tokens = hyp.split()
    window = len(target.split())
    for i in range(max(1, len(hyp_tokens) - window + 1)):
        candidate = "".join(hyp_tokens[i : i + window])
        codes = {c for c in doublemetaphone(candidate) if c}
        if codes & target_codes:
            return True
    return False


def compute(reference: str, hypothesis: str, canonical: str) -> SampleMetrics:
    return SampleMetrics(
        wer=wer(reference, hypothesis),
        cer=cer(reference, hypothesis),
        hit=locality_hit(hypothesis, canonical),
        fuzzy_hit=locality_fuzzy_hit(hypothesis, canonical),
        phonetic_hit=locality_phonetic_hit(hypothesis, canonical),
    )
