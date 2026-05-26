"""Split the recording manifest into manageable progress batches."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

from .audio_inventory import DEFAULT_AUDIO_ROOT, DEFAULT_MANIFEST, ROOT, build_inventory_frame

DEFAULT_OUTPUT = ROOT / "results" / "recording_batches.md"


def assign_batches(df: pd.DataFrame, batch_size: int) -> pd.DataFrame:
    frame = df.reset_index(drop=True).copy()
    frame["batch"] = (frame.index // batch_size) + 1
    frame["ready"] = frame["audio_exists"] & frame["ground_truth_filled"]
    return frame


def build_batch_summary(df: pd.DataFrame) -> pd.DataFrame:
    return (
        df.groupby("batch")
        .agg(
            rows=("file", "count"),
            recorded=("audio_exists", "sum"),
            ground_truth=("ground_truth_filled", "sum"),
            ready=("ready", "sum"),
        )
        .reset_index()
    )


def render_markdown(
    df: pd.DataFrame,
    summary: pd.DataFrame,
    batch_size: int,
    selected_batch: int | None,
    manifest_path: Path,
    audio_root: Path,
) -> str:
    max_batch = int(df["batch"].max()) if not df.empty else 0
    lines = [
        "# Recording Batches",
        "",
        f"- Manifest: `{manifest_path}`",
        f"- Audio root: `{audio_root}`",
        f"- Batch size: {batch_size}",
        f"- Total batches: {max_batch}",
        "",
        "## Batch Summary",
        "",
        summary.to_markdown(index=False) if not summary.empty else "- No rows in manifest.",
        "",
    ]

    batches = [selected_batch] if selected_batch is not None else summary["batch"].astype(int).tolist()
    for batch_number in batches:
        batch_rows = df.loc[
            df["batch"] == batch_number,
            [
                "file",
                "locality",
                "condition",
                "language",
                "audio_exists",
                "ground_truth_filled",
                "ready",
            ],
        ].copy()
        lines.extend([f"## Batch {batch_number}", ""])
        if batch_rows.empty:
            lines.append("- No rows in this batch.")
        else:
            batch_rows["audio_exists"] = batch_rows["audio_exists"].map({True: "yes", False: "no"})
            batch_rows["ground_truth_filled"] = batch_rows["ground_truth_filled"].map(
                {True: "yes", False: "no"}
            )
            batch_rows["ready"] = batch_rows["ready"].map({True: "yes", False: "no"})
            lines.append(batch_rows.to_markdown(index=False))
        lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Group the recording manifest into progress batches.")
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
        "--batch-size",
        type=int,
        default=10,
        help="Number of rows per batch. Defaults to 10.",
    )
    parser.add_argument(
        "--batch",
        type=int,
        default=None,
        help="Optional specific batch number to show.",
    )
    parser.add_argument(
        "--output",
        default=str(DEFAULT_OUTPUT),
        help="Markdown output path. Defaults to results/recording_batches.md.",
    )
    args = parser.parse_args(argv)

    if args.batch_size <= 0:
        raise SystemExit("--batch-size must be positive.")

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

    inventory = build_inventory_frame(manifest_path, audio_root)
    batched = assign_batches(inventory, args.batch_size)
    summary = build_batch_summary(batched)
    if args.batch is not None and args.batch not in set(summary["batch"].astype(int)):
        raise SystemExit(f"Batch {args.batch} is out of range.")

    markdown = render_markdown(
        batched,
        summary,
        args.batch_size,
        args.batch,
        manifest_path,
        audio_root,
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(markdown, encoding="utf-8")
    sys.stdout.buffer.write(markdown.encode("utf-8", errors="replace"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
