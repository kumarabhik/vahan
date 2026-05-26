"""Flag manifest rows whose language label likely needs manual review."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

from .transcript_review import (
    DEFAULT_AUDIO_ROOT,
    DEFAULT_MANIFEST,
    DEFAULT_MAP_CSV,
    ROOT,
    build_review_frame,
    display_path,
)

DEFAULT_OUTPUT = ROOT / "results" / "language_review.md"


def build_language_review_rows(review_df: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for _, row in review_df.iterrows():
        reasons: list[str] = []
        notes = str(row.get("notes", ""))
        language = str(row.get("language", ""))
        lower_notes = notes.lower()
        if "hinglish or hindi" in lower_notes:
            reasons.append("import-map note says the spoken language may be Hinglish/Hindi")
        if "update manifest language later if needed" in lower_notes:
            reasons.append("import-map note explicitly asks for a manifest language review")
        if language.lower() == "kannada":
            reasons.append("planned manifest label is Kannada, so the spoken language should be confirmed")
        if not reasons:
            continue
        rows.append(
            {
                "manifest_order": int(row["manifest_order"]),
                "file": row["file"],
                "locality": row.get("locality", ""),
                "manifest_language": language,
                "source_order": row.get("source_order", pd.NA),
                "source_name": row.get("source_name", ""),
                "reason": " | ".join(dict.fromkeys(reasons)),
                "import_notes": notes,
            }
        )
    return pd.DataFrame(rows)


def render_markdown(review_rows: pd.DataFrame, review_df: pd.DataFrame, manifest_path: Path, map_csv: Path) -> str:
    language_counts = (
        review_df.groupby("language", dropna=False).size().reset_index(name="rows").sort_values("language")
    )
    lines = [
        "# Language Review",
        "",
        f"- Manifest: `{display_path(manifest_path)}`",
        f"- Import map: `{display_path(map_csv)}`",
        f"- Rows flagged for review: {len(review_rows)}",
        "",
        "## Current Manifest Language Counts",
        "",
        language_counts.to_markdown(index=False),
        "",
        "## Rows To Review",
        "",
    ]
    if review_rows.empty:
        lines.append("- None")
    else:
        lines.append(review_rows.to_markdown(index=False))
    lines.extend(
        [
            "",
            "## Review Rule",
            "",
            "- Confirm the actual spoken language by listening, then update `audio/transcripts.csv` manually before the benchmark run.",
            "",
        ]
    )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Flag manifest language rows that need manual listening review.")
    parser.add_argument("--transcripts-csv", default=str(DEFAULT_MANIFEST), help="Manifest CSV path.")
    parser.add_argument("--audio-root", default=str(DEFAULT_AUDIO_ROOT), help="Audio root path.")
    parser.add_argument("--map-csv", default=str(DEFAULT_MAP_CSV), help="Recording import map CSV path.")
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT), help="Markdown output path.")
    args = parser.parse_args(argv)

    manifest_path = Path(args.transcripts_csv)
    audio_root = Path(args.audio_root)
    map_csv = Path(args.map_csv)
    output_path = Path(args.output)
    if not manifest_path.is_absolute():
        manifest_path = ROOT / manifest_path
    if not audio_root.is_absolute():
        audio_root = ROOT / audio_root
    if not map_csv.is_absolute():
        map_csv = ROOT / map_csv
    if not output_path.is_absolute():
        output_path = ROOT / output_path

    if not manifest_path.exists():
        raise SystemExit(f"Missing manifest: {manifest_path}")
    if not audio_root.exists():
        raise SystemExit(f"Missing audio root: {audio_root}")

    review_df = build_review_frame(manifest_path, audio_root, map_csv)
    review_rows = build_language_review_rows(review_df)
    markdown = render_markdown(review_rows, review_df, manifest_path, map_csv)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(markdown, encoding="utf-8")
    sys.stdout.buffer.write(markdown.encode("utf-8", errors="replace"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
