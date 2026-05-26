from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

from src import evaluate
from src import failure_explorer
from src import run_benchmark


def test_evaluate_writes_summary_and_skips_error_rows(tmp_path: Path, monkeypatch) -> None:
    gt_csv = tmp_path / "audio" / "transcripts.csv"
    hyp_csv = tmp_path / "results" / "transcripts.csv"
    metrics_csv = tmp_path / "results" / "metrics.csv"
    summary_md = tmp_path / "results" / "summary.md"

    gt_csv.parent.mkdir(parents=True)
    hyp_csv.parent.mkdir(parents=True)

    pd.DataFrame(
        [
            {
                "file": "a.wav",
                "ground_truth_transcript": "main koramangala mein rehta hoon",
                "ground_truth_locality_canonical": "Koramangala",
            },
            {
                "file": "b.wav",
                "ground_truth_transcript": "indiranagar metro ke pass",
                "ground_truth_locality_canonical": "Indiranagar",
            },
        ]
    ).to_csv(gt_csv, index=False)
    pd.DataFrame(
        [
            {
                "model": "deepgram_nova_2",
                "file": "a.wav",
                "locality": "Koramangala",
                "condition": "quiet",
                "language": "hinglish",
                "hypothesis": "main koramangala mein rehta hoon",
                "latency_ms": 123.0,
                "detected_language": "hi",
                "error": pd.NA,
            },
            {
                "model": "deepgram_nova_2",
                "file": "b.wav",
                "locality": "Indiranagar",
                "condition": "noisy",
                "language": "hinglish",
                "hypothesis": "",
                "latency_ms": 456.0,
                "detected_language": pd.NA,
                "error": "403 forbidden",
            },
        ]
    ).to_csv(hyp_csv, index=False)

    monkeypatch.setattr(evaluate, "GT_CSV", gt_csv)
    monkeypatch.setattr(evaluate, "HYP_CSV", hyp_csv)
    monkeypatch.setattr(evaluate, "METRICS_CSV", metrics_csv)
    monkeypatch.setattr(evaluate, "SUMMARY_MD", summary_md)

    assert evaluate.main([]) == 0

    metrics = pd.read_csv(metrics_csv)
    assert len(metrics) == 2
    assert pd.notna(metrics.loc[0, "wer"])
    assert pd.isna(metrics.loc[1, "wer"])

    summary_text = summary_md.read_text(encoding="utf-8")
    assert "Per-model summary" in summary_text
    assert "Per-language breakdown" in summary_text


def test_failure_explorer_writes_grouped_markdown(tmp_path: Path, monkeypatch) -> None:
    gt_csv = tmp_path / "audio" / "transcripts.csv"
    hyp_csv = tmp_path / "results" / "transcripts.csv"
    metrics_csv = tmp_path / "results" / "metrics.csv"
    output_md = tmp_path / "results" / "failure_examples.md"

    gt_csv.parent.mkdir(parents=True)
    hyp_csv.parent.mkdir(parents=True)

    pd.DataFrame(
        [
            {
                "file": "a.wav",
                "ground_truth_transcript": "main koramangala mein rehta hoon",
                "ground_truth_locality_canonical": "Koramangala",
            },
            {
                "file": "b.wav",
                "ground_truth_transcript": "indiranagar metro ke pass",
                "ground_truth_locality_canonical": "Indiranagar",
            },
        ]
    ).to_csv(gt_csv, index=False)
    pd.DataFrame(
        [
            {"model": "deepgram_nova_2", "file": "a.wav", "hypothesis": "koramangala"},
            {"model": "whisper_large_v3", "file": "b.wav", "hypothesis": "wrong locality"},
        ]
    ).to_csv(hyp_csv, index=False)
    pd.DataFrame(
        [
            {
                "model": "deepgram_nova_2",
                "file": "a.wav",
                "locality": "Koramangala",
                "condition": "quiet",
                "language": "hinglish",
                "wer": 0.5,
                "cer": 0.3,
                "hit": True,
                "fuzzy_hit": True,
                "phonetic_hit": True,
                "latency_ms": 100.0,
                "error": pd.NA,
            },
            {
                "model": "whisper_large_v3",
                "file": "b.wav",
                "locality": "Indiranagar",
                "condition": "phone",
                "language": "hindi",
                "wer": 1.0,
                "cer": 0.9,
                "hit": False,
                "fuzzy_hit": False,
                "phonetic_hit": False,
                "latency_ms": 200.0,
                "error": pd.NA,
            },
        ]
    ).to_csv(metrics_csv, index=False)

    monkeypatch.setattr(failure_explorer, "GT_CSV", gt_csv)
    monkeypatch.setattr(failure_explorer, "HYP_CSV", hyp_csv)
    monkeypatch.setattr(failure_explorer, "METRICS_CSV", metrics_csv)
    monkeypatch.setattr(failure_explorer, "DEFAULT_OUTPUT", output_md)

    monkeypatch.setattr(
        sys,
        "argv",
        [
            "failure_explorer",
            "--top",
            "1",
            "--grouped-by",
            "model",
            "--output",
            str(output_md),
        ],
    )
    assert failure_explorer.main() == 0

    output_text = output_md.read_text(encoding="utf-8")
    assert "Failure Examples" in output_text
    assert "deepgram_nova_2" in output_text
    assert "whisper_large_v3" in output_text


def test_run_benchmark_prefers_metadata_manifest(tmp_path: Path, monkeypatch) -> None:
    root = tmp_path
    default_manifest = root / "audio" / "transcripts.csv"
    metadata_manifest = root / "audio" / "external" / "fleurs" / "metadata.csv"
    default_manifest.parent.mkdir(parents=True)
    metadata_manifest.parent.mkdir(parents=True)
    default_manifest.write_text("file\n", encoding="utf-8")
    metadata_manifest.write_text("file\n", encoding="utf-8")

    monkeypatch.setattr(run_benchmark, "ROOT", root)
    monkeypatch.setattr(run_benchmark, "TRANSCRIPTS_CSV", default_manifest)

    resolved = run_benchmark.resolve_transcripts_csv("audio/external/fleurs", None)
    assert resolved == metadata_manifest
