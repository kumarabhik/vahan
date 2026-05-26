"""Hosted Hugging Face ASR transcriber via huggingface_hub.InferenceClient."""
from __future__ import annotations

import argparse
import logging
import os
import time
import wave
from pathlib import Path
from tempfile import TemporaryDirectory

from dotenv import load_dotenv
from huggingface_hub import InferenceClient

from .base import TranscriptionResult

log = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_MODEL = "openai/whisper-large-v3"
DEFAULT_PROVIDER = "hf-inference"


def _serialize_response(response: object) -> tuple[str, dict[str, object], str | None]:
    if hasattr(response, "model_dump"):
        raw = response.model_dump()
    elif hasattr(response, "dict"):
        raw = response.dict()
    elif isinstance(response, dict):
        raw = response
    else:
        raw = {"text": getattr(response, "text", str(response))}

    text = str(raw.get("text") or getattr(response, "text", "")).strip()
    detected_language = raw.get("language") or raw.get("detected_language")
    return text, raw, detected_language if detected_language is None else str(detected_language)


class HuggingFaceASRTranscriber:
    def __init__(
        self,
        token: str | None = None,
        model: str = DEFAULT_MODEL,
        provider: str = DEFAULT_PROVIDER,
        timeout: float = 120.0,
    ) -> None:
        key = token or os.environ.get("HF_TOKEN")
        if not key:
            raise RuntimeError("HF_TOKEN is not set")
        self.client = InferenceClient(
            model=model,
            provider=provider,
            api_key=key,
            timeout=timeout,
        )
        self.model = model
        self.provider = provider
        self.name = f"hf_{model.split('/')[-1].replace('-', '_').replace('.', '_')}"

    def transcribe(
        self, wav_path: Path, language_hint: str | None = None
    ) -> TranscriptionResult:
        _ = language_hint
        t0 = time.perf_counter()
        try:
            response = self.client.automatic_speech_recognition(audio=wav_path)
            latency = (time.perf_counter() - t0) * 1000
            text, raw, detected_language = _serialize_response(response)
            return TranscriptionResult(
                text=text,
                latency_ms=latency,
                raw_response=raw,
                detected_language=detected_language,
            )
        except Exception as exc:
            latency = (time.perf_counter() - t0) * 1000
            log.exception("Hugging Face ASR failed for %s", wav_path)
            return TranscriptionResult(
                text="",
                latency_ms=latency,
                raw_response={"error": str(exc), "model": self.model, "provider": self.provider},
                error=str(exc),
            )


def _write_silence_wav(path: Path, sample_rate: int = 16000, seconds: int = 1) -> None:
    frame_count = sample_rate * seconds
    with wave.open(str(path), "wb") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(b"\x00\x00" * frame_count)


def main() -> int:
    parser = argparse.ArgumentParser(description="Probe hosted Hugging Face ASR with a local WAV file.")
    parser.add_argument("wav_path", nargs="?", help="Path to a local WAV file. Defaults to a temp silence WAV.")
    parser.add_argument("--model", default=DEFAULT_MODEL, help="Hugging Face model ID.")
    parser.add_argument("--provider", default=DEFAULT_PROVIDER, help="Inference provider name.")
    parser.add_argument("--token", default=None, help="Override HF_TOKEN for this probe.")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    load_dotenv(ROOT / ".env", override=True)

    try:
        with TemporaryDirectory() as tmp_dir:
            wav_path = Path(args.wav_path) if args.wav_path else Path(tmp_dir) / "silence.wav"
            if not wav_path.exists():
                _write_silence_wav(wav_path)

            result = HuggingFaceASRTranscriber(
                token=args.token,
                model=args.model,
                provider=args.provider,
            ).transcribe(wav_path)
            if result.error:
                log.error("Hugging Face probe failed: %s", result.error)
                return 1

            print(result.text)
            print(f"latency_ms={result.latency_ms:.2f}")
            return 0
    except Exception as exc:
        log.error("Hugging Face probe could not run: %s", exc)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
