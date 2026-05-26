"""Run configured transcribers across all audio files."""
from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

from .transcribers.base import Transcriber, TranscriptionResult

log = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parent.parent
TRANSCRIPTS_CSV = ROOT / "audio" / "transcripts.csv"
DEFAULT_RESULTS_RAW = ROOT / "results" / "raw"
DEFAULT_RESULTS_TRANSCRIPTS = ROOT / "results" / "transcripts.csv"


def load_transcriber(name: str, keywords: list[str] | None = None) -> Transcriber:
    if name == "deepgram":
        from .transcribers.deepgram_t import DeepgramTranscriber

        return DeepgramTranscriber(keywords=keywords)
    if name == "hf_whisper":
        from .transcribers.hf_t import HuggingFaceASRTranscriber

        return HuggingFaceASRTranscriber()
    if name == "hf_whisper_turbo":
        from .transcribers.hf_t import HuggingFaceASRTranscriber

        return HuggingFaceASRTranscriber(model="openai/whisper-large-v3-turbo")
    if name == "whisper":
        from .transcribers.whisper_t import FasterWhisperTranscriber

        return FasterWhisperTranscriber()
    if name == "indic_whisper":
        from .transcribers.indic_t import IndicWhisperTranscriber

        return IndicWhisperTranscriber()
    if name == "sarvam":
        from .transcribers.sarvam_t import SarvamTranscriber

        return SarvamTranscriber()
    raise ValueError(f"Unknown transcriber: {name}")


def resolve_results_raw_dir(path_arg: str | None) -> Path:
    if path_arg:
        path = Path(path_arg)
        return path if path.is_absolute() else ROOT / path
    return DEFAULT_RESULTS_RAW


def resolve_results_transcripts_csv(path_arg: str | None) -> Path:
    if path_arg:
        path = Path(path_arg)
        return path if path.is_absolute() else ROOT / path
    return DEFAULT_RESULTS_TRANSCRIPTS


def cache_path(model_name: str, file_stem: str, results_raw_dir: Path) -> Path:
    return results_raw_dir / f"{model_name}__{file_stem}.json"


def _serialize(result: TranscriptionResult) -> dict:
    return {
        "text": result.text,
        "latency_ms": result.latency_ms,
        "raw_response": result.raw_response,
        "detected_language": result.detected_language,
        "error": result.error,
    }


def load_deepgram_keywords(transcripts_csv: Path) -> list[str]:
    df = pd.read_csv(transcripts_csv)
    seen: set[str] = set()
    keywords: list[str] = []
    for value in df.get("ground_truth_locality_canonical", pd.Series(dtype=str)).dropna():
        text = str(value).strip()
        if text and text not in seen:
            seen.add(text)
            keywords.append(text)
    return keywords


def resolve_transcripts_csv(audio_root_arg: str, transcripts_csv_arg: str | None) -> Path:
    if transcripts_csv_arg:
        path = Path(transcripts_csv_arg)
        return path if path.is_absolute() else ROOT / path
    audio_root = Path(audio_root_arg)
    candidate_root = audio_root if audio_root.is_absolute() else ROOT / audio_root
    candidate = candidate_root / "metadata.csv"
    if candidate.exists():
        return candidate
    return TRANSCRIPTS_CSV


def run_one(
    transcriber: Transcriber,
    audio_path: Path,
    results_raw_dir: Path,
    force: bool,
) -> TranscriptionResult:
    cache = cache_path(transcriber.name, audio_path.stem, results_raw_dir)
    if cache.exists() and not force:
        data = json.loads(cache.read_text(encoding="utf-8"))
        return TranscriptionResult(**data)

    result = transcriber.transcribe(audio_path)
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(
        json.dumps(_serialize(result), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run ASR benchmark.")
    parser.add_argument(
        "--models",
        type=str,
        default="deepgram,whisper",
        help="Comma-separated transcribers: deepgram,hf_whisper,whisper,indic_whisper,sarvam",
    )
    parser.add_argument(
        "--keywords",
        action="store_true",
        help="For Deepgram only: load canonical localities from the manifest and pass them as keyword biasing. Cached under a separate *_biased model name.",
    )
    parser.add_argument("--force", action="store_true", help="Bust cache and re-run.")
    parser.add_argument("--limit", type=int, default=None, help="First N files only.")
    parser.add_argument(
        "--audio-root",
        type=str,
        default="audio/raw",
        help="Directory containing the WAV files referenced by the transcript manifest.",
    )
    parser.add_argument(
        "--transcripts-csv",
        type=str,
        default=None,
        help="Optional alternate transcript manifest. Defaults to audio/transcripts.csv, or to <audio-root>/metadata.csv when present.",
    )
    parser.add_argument(
        "--results-transcripts-csv",
        type=str,
        default=None,
        help="Output CSV path for flat transcript rows. Defaults to results/transcripts.csv.",
    )
    parser.add_argument(
        "--results-raw-dir",
        type=str,
        default=None,
        help="Output directory for cached raw JSON responses. Defaults to results/raw/.",
    )
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    load_dotenv(ROOT / ".env", override=True)

    transcripts_csv = resolve_transcripts_csv(args.audio_root, args.transcripts_csv)
    results_raw_dir = resolve_results_raw_dir(args.results_raw_dir)
    results_transcripts_csv = resolve_results_transcripts_csv(args.results_transcripts_csv)
    if not transcripts_csv.exists():
        log.error("Missing %s - record audio and author ground truth first.", transcripts_csv)
        return 1

    df = pd.read_csv(transcripts_csv)
    if args.limit:
        df = df.head(args.limit)

    audio_root = ROOT / args.audio_root
    transcriber_names = [name.strip() for name in args.models.split(",") if name.strip()]
    deepgram_keywords = load_deepgram_keywords(transcripts_csv) if args.keywords else None
    if args.keywords:
        log.info("Loaded %d Deepgram keywords from %s", len(deepgram_keywords or []), transcripts_csv)

    rows: list[dict] = []
    for transcriber_name in transcriber_names:
        log.info("Loading transcriber: %s", transcriber_name)
        transcriber = load_transcriber(
            transcriber_name,
            keywords=deepgram_keywords if transcriber_name == "deepgram" else None,
        )
        log.info("Running %s on %d files", transcriber.name, len(df))
        for _, row in df.iterrows():
            audio_path = audio_root / row["file"]
            if not audio_path.exists():
                audio_path = ROOT / row["file"]
            if not audio_path.exists():
                log.warning("missing audio: %s", row["file"])
                continue

            result = run_one(transcriber, audio_path, results_raw_dir, force=args.force)
            rows.append(
                {
                    "model": transcriber.name,
                    "file": row["file"],
                    "locality": row.get("locality"),
                    "condition": row.get("condition"),
                    "language": row.get("language"),
                    "hypothesis": result.text,
                    "latency_ms": result.latency_ms,
                    "detected_language": result.detected_language,
                    "error": result.error,
                }
            )
            if result.error:
                log.warning("%s failed on %s: %s", transcriber.name, row["file"], result.error)

    results_transcripts_csv.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(results_transcripts_csv, index=False, encoding="utf-8")
    log.info("wrote %d rows -> %s", len(rows), results_transcripts_csv)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
