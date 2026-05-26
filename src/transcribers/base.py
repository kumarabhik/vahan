"""Common transcriber interface."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol


@dataclass
class TranscriptionResult:
    text: str
    latency_ms: float
    raw_response: dict[str, Any] = field(default_factory=dict)
    detected_language: str | None = None
    error: str | None = None


class Transcriber(Protocol):
    name: str

    def transcribe(
        self, wav_path: Path, language_hint: str | None = None
    ) -> TranscriptionResult: ...
