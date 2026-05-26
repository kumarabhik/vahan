"""IndicWhisper transcriber — Hindi-finetuned Whisper via HuggingFace transformers."""
from __future__ import annotations

import logging
import time
from pathlib import Path

from .base import TranscriptionResult

log = logging.getLogger(__name__)


class IndicWhisperTranscriber:
    def __init__(self, model_id: str = "vasista22/whisper-hindi-large-v2"):
        from transformers import pipeline

        try:
            import torch

            device = 0 if torch.cuda.is_available() else -1
        except ImportError:
            device = -1

        self.pipe = pipeline(
            "automatic-speech-recognition",
            model=model_id,
            device=device,
            chunk_length_s=30,
        )
        self.name = f"indic_{model_id.split('/')[-1].replace('-', '_')}"

    def transcribe(
        self, wav_path: Path, language_hint: str | None = None
    ) -> TranscriptionResult:
        t0 = time.perf_counter()
        try:
            result = self.pipe(str(wav_path))
            text = result.get("text", "") if isinstance(result, dict) else str(result)
            latency = (time.perf_counter() - t0) * 1000
            return TranscriptionResult(
                text=text.strip(),
                latency_ms=latency,
                raw_response={"text": text},
            )
        except Exception as e:
            latency = (time.perf_counter() - t0) * 1000
            log.exception("IndicWhisper failed for %s", wav_path)
            return TranscriptionResult(
                text="",
                latency_ms=latency,
                raw_response={"error": str(e)},
                error=str(e),
            )
