"""Whisper transcriber via faster-whisper (CTranslate2, runs on CPU or GPU)."""
from __future__ import annotations

import logging
import time
from pathlib import Path

from .base import TranscriptionResult

log = logging.getLogger(__name__)


class FasterWhisperTranscriber:
    def __init__(
        self,
        model_size: str = "large-v3",
        device: str = "auto",
        compute_type: str = "int8",
        beam_size: int = 5,
    ):
        from faster_whisper import WhisperModel

        if device == "auto":
            try:
                import torch

                device = "cuda" if torch.cuda.is_available() else "cpu"
            except ImportError:
                device = "cpu"

        self.model = WhisperModel(model_size, device=device, compute_type=compute_type)
        self.beam_size = beam_size
        self.name = f"whisper_{model_size.replace('-', '_').replace('.', '_')}"

    def transcribe(
        self, wav_path: Path, language_hint: str | None = None
    ) -> TranscriptionResult:
        t0 = time.perf_counter()
        try:
            segments, info = self.model.transcribe(
                str(wav_path),
                language=language_hint,
                task="transcribe",
                beam_size=self.beam_size,
                vad_filter=False,
            )
            text = " ".join(seg.text.strip() for seg in segments).strip()
            latency = (time.perf_counter() - t0) * 1000
            return TranscriptionResult(
                text=text,
                latency_ms=latency,
                raw_response={
                    "language": info.language,
                    "language_probability": info.language_probability,
                    "duration": info.duration,
                },
                detected_language=info.language,
            )
        except Exception as e:
            latency = (time.perf_counter() - t0) * 1000
            log.exception("Whisper failed for %s", wav_path)
            return TranscriptionResult(
                text="",
                latency_ms=latency,
                raw_response={"error": str(e)},
                error=str(e),
            )
