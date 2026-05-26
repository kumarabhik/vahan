"""Shared helpers for manual transcript-entry review artifacts."""
from __future__ import annotations

import os
from pathlib import Path

import pandas as pd

from .audio_inventory import DEFAULT_AUDIO_ROOT, DEFAULT_MANIFEST, ROOT, build_inventory_frame
from .audio_qc import inspect_audio
from .import_recordings import DEFAULT_MAP_CSV
from .recording_batches import assign_batches


def display_path(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def playlist_path(from_path: Path, to_path: Path) -> str:
    return Path(os.path.relpath(to_path, start=from_path.parent)).as_posix()


def load_import_map(map_csv: Path) -> pd.DataFrame:
    if not map_csv.exists():
        return pd.DataFrame(columns=["target_file", "source_order", "source_name", "status", "notes"])

    mapping = pd.read_csv(map_csv).copy()
    required = ["target_file", "source_order", "source_name", "status", "notes"]
    missing = set(required) - set(mapping.columns)
    if missing:
        raise SystemExit(f"Recording import map is missing columns: {sorted(missing)}")

    mapping = mapping[required].copy()
    status_rank = {"use": 0, "skip_duplicate": 1, "skip_unused": 2}
    mapping["status_rank"] = mapping["status"].astype(str).map(status_rank).fillna(99)
    mapping = mapping.sort_values(["target_file", "status_rank", "source_order"]).drop_duplicates(
        subset=["target_file"],
        keep="first",
    )
    return mapping.drop(columns=["status_rank"]).sort_values("source_order").reset_index(drop=True)


def build_review_frame(manifest_path: Path, audio_root: Path, map_csv: Path) -> pd.DataFrame:
    review = build_inventory_frame(manifest_path, audio_root).reset_index(drop=True).copy()
    review.insert(0, "manifest_order", review.index + 1)
    review["ground_truth_transcript"] = review["ground_truth_transcript"].fillna("").astype(str)
    review["ground_truth_locality_canonical"] = (
        review["ground_truth_locality_canonical"].fillna("").astype(str)
    )
    review["audio_path"] = review["file"].astype(str).map(lambda value: display_path(audio_root / value))

    qc = inspect_audio(manifest_path, audio_root)[
        ["file", "status", "duration_s", "sample_rate", "channels"]
    ].rename(columns={"status": "audio_status"})
    review = review.merge(qc, on="file", how="left")

    mapping = load_import_map(map_csv).rename(columns={"status": "import_map_status"})
    review = review.merge(mapping, left_on="file", right_on="target_file", how="left").drop(
        columns=["target_file"], errors="ignore"
    )
    review["source_name"] = review["source_name"].fillna("").astype(str)
    review["import_map_status"] = review["import_map_status"].fillna("").astype(str)
    review["notes"] = review["notes"].fillna("").astype(str)
    review["source_order"] = pd.to_numeric(review["source_order"], errors="coerce").astype("Int64")
    review["needs_language_review"] = review["notes"].str.contains(
        "hinglish or hindi|update manifest language later if needed",
        case=False,
        na=False,
        regex=True,
    )
    return review


def build_entry_sheet_frame(
    review_df: pd.DataFrame,
    *,
    batch_size: int,
    pending_only: bool,
) -> pd.DataFrame:
    frame = assign_batches(review_df, batch_size)
    if pending_only:
        frame = frame.loc[~frame["ground_truth_filled"]].copy()

    export = frame[
        [
            "manifest_order",
            "batch",
            "file",
            "locality",
            "condition",
            "language",
            "source_order",
            "source_name",
            "duration_s",
            "audio_status",
            "audio_path",
            "ground_truth_transcript",
            "ground_truth_locality_canonical",
            "notes",
        ]
    ].copy()
    export = export.rename(
        columns={
            "language": "manifest_language",
            "ground_truth_transcript": "current_ground_truth",
            "ground_truth_locality_canonical": "canonical_locality",
            "notes": "import_notes",
        }
    )
    export["heard_transcript"] = ""
    export["language_confirmed"] = ""
    export["needs_manifest_edit"] = ""
    export["review_notes"] = ""
    return export


def total_duration_seconds(review_df: pd.DataFrame) -> float:
    return float(review_df["duration_s"].fillna(0).sum())
