"""Generate a deterministic spot-check list for recorded rows."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

from .audio_inventory import DEFAULT_AUDIO_ROOT, DEFAULT_MANIFEST, ROOT, build_inventory_frame

DEFAULT_OUTPUT = ROOT / "results" / "ground_truth_spotcheck.md"


def _display_path(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def _resolve_audio_path(audio_root: Path, file_name: str) -> Path:
    candidate = audio_root / file_name
    return candidate if candidate.exists() else ROOT / file_name


def choose_rows(
    manifest_path: Path,
    audio_root: Path,
    sample_size: int,
    seed: int,
    require_ground_truth: bool,
) -> pd.DataFrame:
    inventory = build_inventory_frame(manifest_path, audio_root)
    eligible = inventory.loc[inventory["audio_exists"]].copy()
    if require_ground_truth:
        eligible = eligible.loc[eligible["ground_truth_filled"]].copy()

    if eligible.empty:
        return eligible

    sample_n = min(sample_size, len(eligible))
    sample = eligible.sample(n=sample_n, random_state=seed).copy()
    sample["audio_path"] = sample["file"].astype(str).apply(
        lambda value: _display_path(_resolve_audio_path(audio_root, value))
    )
    return sample.sort_values("file").reset_index(drop=True)


def render_markdown(
    sample: pd.DataFrame,
    manifest_path: Path,
    audio_root: Path,
    require_ground_truth: bool,
    seed: int,
) -> str:
    lines = [
        "# Ground Truth Spot Check",
        "",
        f"- Manifest: `{_display_path(manifest_path)}`",
        f"- Audio root: `{_display_path(audio_root)}`",
        f"- Seed: {seed}",
        f"- Require filled ground truth: {'yes' if require_ground_truth else 'no'}",
        "",
    ]

    if sample.empty:
        follow_up = (
            "If you already have audio but not text, rerun with `--allow-empty-ground-truth`."
            if require_ground_truth
            else "Record at least one WAV file first, then rerun this command."
        )
        lines.extend(
            [
                "No eligible rows were found.",
                "",
                f"To use this checklist, {follow_up}",
                "",
            ]
        )
        return "\n".join(lines)

    lines.extend(
        [
            "## Checklist",
            "",
            "- Listen to each file once without looking at the text.",
            "- Confirm the locality label matches what was actually spoken.",
            "- Confirm the ground-truth transcript is complete and not missing fillers or suffixes.",
            "- Re-record or fix the row immediately if anything feels ambiguous.",
            "",
            "## Sampled Rows",
            "",
            sample[
                [
                    "file",
                    "locality",
                    "condition",
                    "language",
                    "ground_truth_locality_canonical",
                    "ground_truth_transcript",
                    "audio_path",
                ]
            ].to_markdown(index=False),
            "",
        ]
    )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Create a manual spot-check list for recorded rows.")
    parser.add_argument(
        "--transcripts-csv",
        default=str(DEFAULT_MANIFEST),
        help="Manifest path. Defaults to audio/transcripts.csv.",
    )
    parser.add_argument(
        "--audio-root",
        default=str(DEFAULT_AUDIO_ROOT),
        help="Audio root path. Defaults to audio/raw.",
    )
    parser.add_argument(
        "--sample-size",
        type=int,
        default=3,
        help="Rows to sample. Defaults to 3.",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=7,
        help="Random seed for deterministic sampling. Defaults to 7.",
    )
    parser.add_argument(
        "--allow-empty-ground-truth",
        action="store_true",
        help="Sample recorded rows even when ground_truth_transcript is still blank.",
    )
    parser.add_argument(
        "--output",
        default=str(DEFAULT_OUTPUT),
        help="Markdown output path. Defaults to results/ground_truth_spotcheck.md.",
    )
    args = parser.parse_args(argv)

    if args.sample_size <= 0:
        raise SystemExit("--sample-size must be positive.")

    manifest_path = Path(args.transcripts_csv)
    audio_root = Path(args.audio_root)
    output_path = Path(args.output)
    if not manifest_path.is_absolute():
        manifest_path = ROOT / manifest_path
    if not audio_root.is_absolute():
        audio_root = ROOT / audio_root
    if not output_path.is_absolute():
        output_path = ROOT / output_path

    if not manifest_path.exists():
        raise SystemExit(f"Missing manifest: {manifest_path}")
    if not audio_root.exists():
        raise SystemExit(f"Missing audio root: {audio_root}")

    sample = choose_rows(
        manifest_path,
        audio_root,
        sample_size=args.sample_size,
        seed=args.seed,
        require_ground_truth=not args.allow_empty_ground_truth,
    )
    markdown = render_markdown(
        sample,
        manifest_path,
        audio_root,
        require_ground_truth=not args.allow_empty_ground_truth,
        seed=args.seed,
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(markdown, encoding="utf-8")
    sys.stdout.buffer.write(markdown.encode("utf-8", errors="replace"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
