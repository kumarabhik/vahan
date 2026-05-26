"""Sarvam AI Saaras transcriber. Endpoint shape verified against Sarvam docs before first run."""
from __future__ import annotations

import argparse
import logging
import os
import time
import wave
from pathlib import Path
from tempfile import TemporaryDirectory

import requests
from dotenv import load_dotenv

from .base import TranscriptionResult

log = logging.getLogger(__name__)

SARVAM_URL = "https://api.sarvam.ai/speech-to-text"
ROOT = Path(__file__).resolve().parents[2]


class SarvamTranscriber:
    def __init__(
        self,
        api_key: str | None = None,
        model: str = "saaras:v3",
        language_code: str = "unknown",
        mode: str = "transcribe",
    ) -> None:
        key = api_key or os.environ.get("SARVAM_API_KEY")
        if not key:
            raise RuntimeError("SARVAM_API_KEY is not set")
        self.api_key = key
        self.model = model
        self.language_code = language_code
        self.mode = mode
        self.name = f"sarvam_{model.replace(':', '_').replace('-', '_')}"

    def transcribe(
        self, wav_path: Path, language_hint: str | None = None
    ) -> TranscriptionResult:
        headers = {"api-subscription-key": self.api_key}
        data = {
            "model": self.model,
            "language_code": language_hint or self.language_code,
            "mode": self.mode,
        }
        t0 = time.perf_counter()
        try:
            with open(wav_path, "rb") as f:
                files = {"file": (wav_path.name, f, "audio/wav")}
                response = requests.post(
                    SARVAM_URL,
                    headers=headers,
                    data=data,
                    files=files,
                    timeout=60,
                )
            latency = (time.perf_counter() - t0) * 1000
            response.raise_for_status()
            raw = response.json()
            text = raw.get("transcript") or raw.get("text", "")
            return TranscriptionResult(
                text=text,
                latency_ms=latency,
                raw_response=raw,
                detected_language=raw.get("language_code"),
            )
        except Exception as e:
            latency = (time.perf_counter() - t0) * 1000
            log.exception("Sarvam failed for %s", wav_path)
            raw: dict[str, str] = {}
            if isinstance(e, requests.HTTPError) and e.response is not None:
                try:
                    raw = e.response.json()
                except ValueError:
                    raw = {"response_text": e.response.text}
            return TranscriptionResult(
                text="",
                latency_ms=latency,
                raw_response=raw or {"error": str(e)},
                error=str(e),
            )


def _write_silence_wav(path: Path, sample_rate: int = 16000, seconds: int = 1) -> None:
    frame_count = sample_rate * seconds
    with wave.open(str(path), "wb") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(b"\x00\x00" * frame_count)


def main() -> int:
    parser = argparse.ArgumentParser(description="Probe Sarvam STT with a local WAV file.")
    parser.add_argument("wav_path", nargs="?", help="Path to a local WAV file. Defaults to a temp silence WAV.")
    parser.add_argument("--model", default="saaras:v3", help="Sarvam model ID.")
    parser.add_argument("--language-code", default="unknown", help="BCP-47 language code.")
    parser.add_argument("--mode", default="transcribe", help="Sarvam STT mode.")
    parser.add_argument("--api-key", default=None, help="Override SARVAM_API_KEY for dry-runs.")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    load_dotenv(ROOT / ".env", override=True)

    try:
        with TemporaryDirectory() as tmp_dir:
            wav_path = Path(args.wav_path) if args.wav_path else Path(tmp_dir) / "silence.wav"
            if not wav_path.exists():
                _write_silence_wav(wav_path)

            result = SarvamTranscriber(
                api_key=args.api_key,
                model=args.model,
                language_code=args.language_code,
                mode=args.mode,
            ).transcribe(wav_path)
            print(result.raw_response)
            if result.error:
                log.error("Sarvam probe failed: %s", result.error)
                return 1
            print(result.text)
            print(f"latency_ms={result.latency_ms:.2f}")
            return 0
    except Exception as exc:
        log.error("Sarvam probe could not run: %s", exc)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
