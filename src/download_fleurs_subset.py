"""Download a small reproducible FLEURS subset into audio/external/fleurs/."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Iterable

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUTPUT_ROOT = ROOT / "audio" / "external" / "fleurs"
CONFIG_LANGUAGE_MAP = {
    "hi": "hindi",
    "kn": "kannada",
}


def _display_path(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def fetch_samples(dataset_name: str, config: str, split_expr: str) -> list[dict]:
    try:
        from datasets import Audio, load_dataset
    except ImportError as exc:
        raise SystemExit("Missing `datasets`. Install requirements.txt first.") from exc

    dataset = load_dataset(dataset_name, config, split=split_expr)
    dataset = dataset.cast_column("audio", Audio(decode=False))
    return [dataset[index] for index in range(len(dataset))]


def _extract_audio_bytes(sample: dict) -> bytes:
    audio_payload = sample.get("audio")
    if isinstance(audio_payload, dict):
        audio_bytes = audio_payload.get("bytes")
        if isinstance(audio_bytes, (bytes, bytearray)):
            return bytes(audio_bytes)
        audio_path = audio_payload.get("path")
        if isinstance(audio_path, str) and audio_path:
            return Path(audio_path).read_bytes()
    raise ValueError("Sample does not contain decodable audio bytes or a local audio path.")


def infer_language(config: str, sample: dict | None = None) -> str:
    if sample is not None:
        raw_language = str(sample.get("language") or "").strip().lower()
        if "kannada" in raw_language:
            return "kannada"
        if "hindi" in raw_language:
            return "hindi"

    prefix = config.split("_", 1)[0].lower()
    return CONFIG_LANGUAGE_MAP.get(prefix, "unknown")


def write_subset(
    samples: Iterable[dict],
    output_root: Path,
    *,
    dataset_name: str,
    config: str,
    split_name: str,
    prefix: str,
) -> Path:
    output_root.mkdir(parents=True, exist_ok=True)
    rows: list[dict[str, object]] = []
    for index, sample in enumerate(samples, start=1):
        file_name = f"{prefix}_{index:02d}.wav"
        (output_root / file_name).write_bytes(_extract_audio_bytes(sample))
        rows.append(
            {
                "file": file_name,
                "locality": "",
                "condition": "external",
                "language": infer_language(config, sample),
                "ground_truth_transcript": sample.get("transcription", ""),
                "ground_truth_locality_canonical": "",
                "dataset": dataset_name,
                "dataset_config": config,
                "dataset_split": split_name,
                "dataset_id": sample.get("id"),
            }
        )

    metadata_path = output_root / "metadata.csv"
    pd.DataFrame(rows).to_csv(metadata_path, index=False, encoding="utf-8")
    return metadata_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Download a small FLEURS subset for external smoke tests.")
    parser.add_argument("--dataset-name", default="google/fleurs", help="Dataset name. Defaults to google/fleurs.")
    parser.add_argument("--config", default="hi_in", help="Dataset config. Defaults to hi_in.")
    parser.add_argument("--split", default="test", help="Dataset split. Defaults to test.")
    parser.add_argument("--count", type=int, default=20, help="Number of samples to download.")
    parser.add_argument(
        "--output-root",
        type=str,
        default=str(DEFAULT_OUTPUT_ROOT),
        help="Output directory for WAVs plus metadata.csv.",
    )
    parser.add_argument(
        "--prefix",
        type=str,
        default=None,
        help="Filename prefix. Defaults to fleurs_<config>.",
    )
    args = parser.parse_args(argv)

    output_root = Path(args.output_root)
    if not output_root.is_absolute():
        output_root = ROOT / output_root

    prefix = args.prefix or f"fleurs_{args.config}"
    split_expr = f"{args.split}[:{args.count}]"
    samples = fetch_samples(args.dataset_name, args.config, split_expr)
    metadata_path = write_subset(
        samples,
        output_root,
        dataset_name=args.dataset_name,
        config=args.config,
        split_name=args.split,
        prefix=prefix,
    )

    summary = [
        "# FLEURS Subset",
        "",
        f"- Dataset: `{args.dataset_name}`",
        f"- Config: `{args.config}`",
        f"- Split: `{split_expr}`",
        f"- Output: `{_display_path(metadata_path)}`",
        f"- WAV files written: {len(samples)}",
        "",
    ]
    sys.stdout.buffer.write("\n".join(summary).encode("utf-8", errors="replace"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
