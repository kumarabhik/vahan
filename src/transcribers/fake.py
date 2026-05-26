"""Fake transcribers used for smoke-testing the pipeline + metrics without burning API credits."""
from __future__ import annotations

import random
from pathlib import Path

from .base import TranscriptionResult


class EchoTranscriber:
    name = "fake_echo"

    def __init__(self, ground_truth_by_filename: dict[str, str]):
        self._map = ground_truth_by_filename

    def transcribe(
        self, wav_path: Path, language_hint: str | None = None
    ) -> TranscriptionResult:
        return TranscriptionResult(
            text=self._map.get(wav_path.name, ""),
            latency_ms=0.1,
        )


class NoiseTranscriber:
    name = "fake_noise"

    def __init__(self, seed: int = 0):
        self._rng = random.Random(seed)
        self._vocab = ["foo", "bar", "baz", "qux", "lorem", "ipsum", "alpha", "beta"]

    def transcribe(
        self, wav_path: Path, language_hint: str | None = None
    ) -> TranscriptionResult:
        n = self._rng.randint(3, 10)
        text = " ".join(self._rng.choice(self._vocab) for _ in range(n))
        return TranscriptionResult(text=text, latency_ms=0.1)
