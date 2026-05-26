"""Deepgram Nova-2 transcriber. Requires DEEPGRAM_API_KEY. Uses deepgram-sdk>=3."""
from __future__ import annotations

import argparse
import logging
import os
import time
import wave
from pathlib import Path
from tempfile import TemporaryDirectory

from dotenv import load_dotenv
from deepgram import DeepgramClient, PrerecordedOptions

from .base import TranscriptionResult

log = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parents[2]


class DeepgramTranscriber:
    def __init__(
        self,
        api_key: str | None = None,
        model: str = "nova-2",
        language: str = "multi",
        keywords: list[str] | None = None,
    ) -> None:
        key = api_key or os.environ.get("DEEPGRAM_API_KEY")
        if not key:
            raise RuntimeError("DEEPGRAM_API_KEY is not set")
        self.client = DeepgramClient(key)
        self.model = model
        self.language = language
        self.keywords = keywords
        suffix = "_biased" if keywords else ""
        self.name = f"deepgram_{model.replace('-', '_')}{suffix}"

    def transcribe(
        self, wav_path: Path, language_hint: str | None = None
    ) -> TranscriptionResult:
        request_language = language_hint or self.language
        options = PrerecordedOptions(
            model=self.model,
            language=request_language,
            smart_format=True,
            punctuate=True,
            detect_language=request_language == "multi",
            keywords=self.keywords,
        )
        with open(wav_path, "rb") as f:
            payload = {"buffer": f.read()}

        t0 = time.perf_counter()
        try:
            response = self.client.listen.rest.v("1").transcribe_file(payload, options)
            latency = (time.perf_counter() - t0) * 1000
            raw = response.to_dict() if hasattr(response, "to_dict") else dict(response)
            channel = raw["results"]["channels"][0]
            text = channel["alternatives"][0]["transcript"]
            detected = channel.get("detected_language")
            return TranscriptionResult(
                text=text,
                latency_ms=latency,
                raw_response=raw,
                detected_language=detected,
            )
        except Exception as e:
            latency = (time.perf_counter() - t0) * 1000
            log.exception("Deepgram failed for %s", wav_path)
            return TranscriptionResult(
                text="",
                latency_ms=latency,
                raw_response={"error": str(e)},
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
    parser = argparse.ArgumentParser(description="Probe Deepgram STT with a local WAV file.")
    parser.add_argument("wav_path", nargs="?", help="Path to a local WAV file. Defaults to a temp silence WAV.")
    parser.add_argument("--model", default="nova-2", help="Deepgram model ID.")
    parser.add_argument("--language", default="multi", help="Deepgram language option.")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    load_dotenv(ROOT / ".env", override=True)

    try:
        with TemporaryDirectory() as tmp_dir:
            wav_path = Path(args.wav_path) if args.wav_path else Path(tmp_dir) / "silence.wav"
            if not wav_path.exists():
                _write_silence_wav(wav_path)

            result = DeepgramTranscriber(model=args.model, language=args.language).transcribe(wav_path)
            if result.error:
                log.error("Deepgram probe failed: %s", result.error)
                return 1

            print(result.text)
            print(f"latency_ms={result.latency_ms:.2f}")
            return 0
    except Exception as exc:
        log.error("Deepgram probe could not run: %s", exc)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
