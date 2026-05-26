"""Validate a transcript manifest and its referenced audio files."""
from __future__ import annotations

import argparse
import logging
from pathlib import Path

import pandas as pd
import soundfile as sf

log = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parent.parent
GT_CSV = ROOT / "audio" / "transcripts.csv"
RAW_DIR = ROOT / "audio" / "raw"

REQUIRED_COLUMNS = {
    "file",
    "locality",
    "condition",
    "language",
    "ground_truth_transcript",
    "ground_truth_locality_canonical",
}
ALLOWED_CONDITIONS = {"quiet", "noisy", "phone", "whisper", "rushed", "external"}
ALLOWED_LANGUAGES = {"hindi", "hinglish", "kannada", "unknown"}


def _resolve_manifest_path(path_arg: str | None) -> Path:
    return ROOT / path_arg if path_arg else GT_CSV


def _resolve_audio_root(path_arg: str | None) -> Path:
    return ROOT / path_arg if path_arg else RAW_DIR


def _check(condition: bool, message: str, errors: list[str]) -> None:
    if not condition:
        errors.append(message)


def _is_external_manifest(df: pd.DataFrame) -> bool:
    if "condition" not in df.columns or df.empty:
        return False
    conditions = {str(value).strip() for value in df["condition"].dropna()}
    return bool(conditions) and conditions == {"external"}


def validate_manifest(
    transcripts_csv: Path,
    audio_root: Path,
    *,
    allow_empty_ground_truth: bool,
    allow_empty_canonical: bool,
    allow_orphans: bool,
    min_rows: int,
    expected_sr: int,
) -> tuple[int, int, int]:
    errors: list[str] = []
    warnings: list[str] = []

    if not transcripts_csv.exists():
        log.error("missing %s", transcripts_csv)
        return 1, 0, 0
    if not audio_root.exists():
        log.error("missing %s", audio_root)
        return 1, 0, 0

    df = pd.read_csv(transcripts_csv)
    missing_columns = REQUIRED_COLUMNS - set(df.columns)
    _check(not missing_columns, f"manifest missing columns: {sorted(missing_columns)}", errors)
    if missing_columns:
        for error in errors:
            log.error(error)
        return len(df), len(errors), len(warnings)

    external_manifest = _is_external_manifest(df)
    if external_manifest:
        allow_empty_canonical = True

    _check(len(df) >= min_rows, f"only {len(df)} rows in manifest (need >= {min_rows})", errors)

    seen_files: set[str] = set()
    for index, row in df.iterrows():
        prefix = f"row {index + 2}"
        file_name = row["file"]
        if not isinstance(file_name, str) or not file_name.strip():
            errors.append(f"{prefix}: empty file column")
            continue
        if file_name in seen_files:
            errors.append(f"{prefix}: duplicate file {file_name}")
        seen_files.add(file_name)

        condition = str(row["condition"]).strip()
        language = str(row["language"]).strip()
        if condition not in ALLOWED_CONDITIONS:
            errors.append(f"{prefix}: condition '{condition}' not in {sorted(ALLOWED_CONDITIONS)}")
        if language not in ALLOWED_LANGUAGES:
            warnings.append(f"{prefix}: language '{language}' not in {sorted(ALLOWED_LANGUAGES)}")

        ground_truth = row["ground_truth_transcript"]
        if not allow_empty_ground_truth:
            if not isinstance(ground_truth, str) or not ground_truth.strip():
                errors.append(f"{prefix}: empty ground_truth_transcript for {file_name}")

        canonical = row["ground_truth_locality_canonical"]
        if not allow_empty_canonical:
            if not isinstance(canonical, str) or not canonical.strip():
                errors.append(f"{prefix}: empty ground_truth_locality_canonical for {file_name}")

        locality = row["locality"]
        if not isinstance(locality, str) or not locality.strip():
            warnings.append(f"{prefix}: empty locality for {file_name}")

        audio_path = audio_root / file_name
        if not audio_path.exists():
            warnings.append(f"{prefix}: audio file not found: {audio_path}")
            continue

        try:
            info = sf.info(str(audio_path))
        except Exception as exc:
            errors.append(f"{prefix}: cannot read {file_name}: {exc}")
            continue

        if info.samplerate != expected_sr:
            warnings.append(
                f"{prefix}: {file_name} sample rate is {info.samplerate} (expected {expected_sr})"
            )
        if info.channels != 1:
            warnings.append(f"{prefix}: {file_name} has {info.channels} channels (expected 1)")
        if info.frames == 0:
            errors.append(f"{prefix}: {file_name} has 0 frames")
        duration_s = info.frames / info.samplerate
        if duration_s < 0.3:
            warnings.append(f"{prefix}: {file_name} is shorter than 0.3s")
        if duration_s > 20.0:
            warnings.append(f"{prefix}: {file_name} is longer than 20s")

    orphan_files = sorted(path.name for path in audio_root.glob("*.wav") if path.name not in seen_files)
    if not allow_orphans:
        for orphan in orphan_files:
            warnings.append(f"orphan audio not in manifest: {orphan}")

    for warning in warnings:
        log.warning(warning)
    for error in errors:
        log.error(error)

    log.info(
        "rows: %d  errors: %d  warnings: %d  manifest=%s  audio_root=%s",
        len(df),
        len(errors),
        len(warnings),
        transcripts_csv,
        audio_root,
    )
    return len(df), len(errors), len(warnings)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate an audio manifest against local WAV files.")
    parser.add_argument(
        "--transcripts-csv",
        type=str,
        default=None,
        help="Alternate manifest path relative to repo root. Defaults to audio/transcripts.csv.",
    )
    parser.add_argument(
        "--audio-root",
        type=str,
        default=None,
        help="Alternate audio root relative to repo root. Defaults to audio/raw.",
    )
    parser.add_argument(
        "--allow-empty-ground-truth",
        action="store_true",
        help="Allow empty ground_truth_transcript cells. Useful before manual transcript entry is done.",
    )
    parser.add_argument(
        "--allow-empty-canonical",
        action="store_true",
        help="Allow empty ground_truth_locality_canonical cells. Useful for external datasets.",
    )
    parser.add_argument(
        "--allow-orphans",
        action="store_true",
        help="Do not warn about WAV files that are not listed in the manifest.",
    )
    parser.add_argument("--min-rows", type=int, default=20, help="Minimum expected row count.")
    parser.add_argument("--expected-sr", type=int, default=16000, help="Expected sample rate.")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    _, error_count, _ = validate_manifest(
        _resolve_manifest_path(args.transcripts_csv),
        _resolve_audio_root(args.audio_root),
        allow_empty_ground_truth=args.allow_empty_ground_truth,
        allow_empty_canonical=args.allow_empty_canonical,
        allow_orphans=args.allow_orphans,
        min_rows=args.min_rows,
        expected_sr=args.expected_sr,
    )
    return 1 if error_count else 0


if __name__ == "__main__":
    raise SystemExit(main())
