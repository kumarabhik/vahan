from __future__ import annotations

import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import soundfile as sf

from src import audio_inventory
from src import audio_qc
from src import benchmark_matrix
from src import cache_audit
from src import compare_runs
from src import cost_scenarios
from src import download_fleurs_subset
from src import env_status
from src import evaluate
from src import external_dataset_index
from src import final_check
from src import failure_explorer
from src import failure_summary
from src import ground_truth_spotcheck
from src import import_recordings
from src import insight_finder
from src import language_review
from src import listening_queue
from src import locality_only_summary
from src import make_charts
from src import next_actions
from src import package_colab_inputs
from src import package_submission
from src import preprocess
from src import probe_models
from src import recommend
from src import recording_batches
from src import report_draft
from src import report_context
from src import report_snippets
from src import results_index
from src import run_benchmark
from src import transcript_entry_sheet
from src import transcript_candidates
from src import transcript_matrix_check
from src import transcript_packets
from src import validate
from src import walkthrough_draft
from src import walkthrough_notes
from src.transcribers import hf_t
from src.failure_explorer import classify_failure
from src.transcribers.base import TranscriptionResult


def _write_silence(path: Path, sr: int = 16000, seconds: float = 1.0) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(path), np.zeros(int(sr * seconds), dtype=np.float32), sr, subtype="PCM_16")


def test_validate_manifest_allows_planning_rows(tmp_path: Path) -> None:
    manifest = tmp_path / "audio" / "transcripts.csv"
    audio_root = tmp_path / "audio" / "raw"
    _write_silence(audio_root / "a.wav")
    pd.DataFrame(
        [
            {
                "file": "a.wav",
                "locality": "Koramangala",
                "condition": "quiet",
                "language": "hinglish",
                "ground_truth_transcript": "",
                "ground_truth_locality_canonical": "Koramangala",
            }
        ]
    ).to_csv(manifest, index=False)

    _, error_count, _ = validate.validate_manifest(
        manifest,
        audio_root,
        allow_empty_ground_truth=True,
        allow_empty_canonical=False,
        allow_orphans=False,
        min_rows=1,
        expected_sr=16000,
    )
    assert error_count == 0


def test_validate_manifest_allows_external_blank_canonical(tmp_path: Path) -> None:
    manifest = tmp_path / "audio" / "external" / "fleurs" / "metadata.csv"
    audio_root = tmp_path / "audio" / "external" / "fleurs"
    _write_silence(audio_root / "fleurs.wav")
    pd.DataFrame(
        [
            {
                "file": "fleurs.wav",
                "locality": "",
                "condition": "external",
                "language": "hindi",
                "ground_truth_transcript": "namaste duniya",
                "ground_truth_locality_canonical": "",
            }
        ]
    ).to_csv(manifest, index=False)

    _, error_count, _ = validate.validate_manifest(
        manifest,
        audio_root,
        allow_empty_ground_truth=False,
        allow_empty_canonical=False,
        allow_orphans=True,
        min_rows=1,
        expected_sr=16000,
    )
    assert error_count == 0


def test_failure_classification_prefers_condition_then_hard_locality() -> None:
    noisy_row = pd.Series(
        {
            "condition": "noisy",
            "language": "hinglish",
            "ref": "main koramangala mein rehta hoon",
            "locality": "Koramangala",
            "fuzzy_hit": False,
            "phonetic_hit": False,
            "wer": 0.8,
        }
    )
    hard_row = pd.Series(
        {
            "condition": "quiet",
            "language": "hinglish",
            "ref": "rajarajeshwarinagar mein rehta hoon",
            "locality": "Rajarajeshwarinagar",
            "fuzzy_hit": False,
            "phonetic_hit": False,
            "wer": 0.8,
        }
    )
    assert classify_failure(noisy_row) == "noisy"
    assert classify_failure(hard_row) == "hard-locality"


def test_recommend_writes_markdown(tmp_path: Path) -> None:
    metrics_csv = tmp_path / "metrics.csv"
    output_md = tmp_path / "recommendation.md"
    pd.DataFrame(
        [
            {
                "model": "deepgram_nova_2",
                "wer": 0.2,
                "cer": 0.1,
                "hit": 0.9,
                "fuzzy_hit": 1.0,
                "phonetic_hit": 1.0,
                "latency_ms": 300.0,
            },
            {
                "model": "whisper_large_v3",
                "wer": 0.4,
                "cer": 0.2,
                "hit": 0.8,
                "fuzzy_hit": 0.9,
                "phonetic_hit": 0.9,
                "latency_ms": 200.0,
            },
        ]
    ).to_csv(metrics_csv, index=False)

    assert recommend.main(["--metrics-csv", str(metrics_csv), "--output", str(output_md)]) == 0
    text = output_md.read_text(encoding="utf-8")
    assert "Recommendation Draft" in text
    assert "deepgram_nova_2" in text


def test_probe_models_handles_unknown_model(tmp_path: Path) -> None:
    manifest = tmp_path / "manifest.csv"
    audio_root = tmp_path / "audio"
    _write_silence(audio_root / "a.wav")
    pd.DataFrame(
        [
            {
                "file": "a.wav",
                "locality": "Koramangala",
                "condition": "quiet",
                "language": "hinglish",
                "ground_truth_transcript": "main koramangala mein rehta hoon",
                "ground_truth_locality_canonical": "Koramangala",
            }
        ]
    ).to_csv(manifest, index=False)
    output_md = tmp_path / "probe.md"

    assert (
        probe_models.main(
            [
                "--models",
                "unknown_model",
                "--transcripts-csv",
                str(manifest),
                "--audio-root",
                str(audio_root),
                "--output",
                str(output_md),
            ]
        )
        == 0
    )
    assert "Unknown transcriber" in output_md.read_text(encoding="utf-8")


def test_hf_transcriber_serializes_inference_response(tmp_path: Path, monkeypatch) -> None:
    wav_path = tmp_path / "audio" / "a.wav"
    _write_silence(wav_path)

    class DummyResponse:
        def model_dump(self) -> dict[str, object]:
            return {"text": "hello from hf", "language": "hi"}

    class DummyClient:
        def __init__(self, *, model: str, provider: str, api_key: str, timeout: float) -> None:
            self.model = model
            self.provider = provider
            self.api_key = api_key
            self.timeout = timeout

        def automatic_speech_recognition(self, audio: Path) -> DummyResponse:
            assert audio == wav_path
            return DummyResponse()

    monkeypatch.setenv("HF_TOKEN", "hf_test_token")
    monkeypatch.setattr(hf_t, "InferenceClient", DummyClient)

    transcriber = hf_t.HuggingFaceASRTranscriber()
    result = transcriber.transcribe(wav_path)

    assert transcriber.name == "hf_whisper_large_v3"
    assert result.text == "hello from hf"
    assert result.detected_language == "hi"
    assert result.error is None


def test_make_charts_handles_blank_localities(tmp_path: Path) -> None:
    metrics_csv = tmp_path / "metrics.csv"
    charts_dir = tmp_path / "charts"
    pd.DataFrame(
        [
            {
                "model": "whisper_large_v3",
                "condition": "external",
                "language": "hindi",
                "locality": "",
                "wer": 0.3,
                "hit": 0.0,
                "fuzzy_hit": 0.0,
                "phonetic_hit": 0.0,
                "latency_ms": 100.0,
            }
        ]
    ).to_csv(metrics_csv, index=False)

    assert make_charts.main(["--metrics-csv", str(metrics_csv), "--charts-dir", str(charts_dir)]) == 0
    assert (charts_dir / "wer_by_model.png").exists()
    assert (charts_dir / "latency_by_model.png").exists()


def test_final_check_reports_placeholders_as_warnings(tmp_path: Path, monkeypatch) -> None:
    repo = tmp_path
    (repo / "audio" / "raw").mkdir(parents=True)
    (repo / "charts").mkdir()
    (repo / "results").mkdir()
    (repo / "README.md").write_text("readme", encoding="utf-8")
    (repo / "report.md").write_text("Fill this later", encoding="utf-8")
    (repo / "walkthrough.md").write_text("Placeholder:\n", encoding="utf-8")
    pd.DataFrame(
        [
            {
                "file": "a.wav",
                "locality": "Koramangala",
                "condition": "quiet",
                "language": "hinglish",
                "ground_truth_transcript": "",
                "ground_truth_locality_canonical": "Koramangala",
            }
        ]
    ).to_csv(repo / "audio" / "transcripts.csv", index=False)
    for path in [
        repo / "results" / "transcripts.csv",
        repo / "results" / "metrics.csv",
        repo / "results" / "summary.md",
        repo / "results" / "failure_examples.md",
        repo / "charts" / "wer_by_model.png",
        repo / "charts" / "locality_hit_by_model.png",
        repo / "charts" / "wer_by_condition.png",
        repo / "charts" / "locality_difficulty.png",
    ]:
        path.write_text("x", encoding="utf-8")

    monkeypatch.setattr(final_check, "ROOT", repo)
    monkeypatch.setattr(final_check, "DEFAULT_OUTPUT", repo / "results" / "final_check.md")
    monkeypatch.setattr(
        final_check,
        "CORE_PATHS",
        [repo / "README.md", repo / "report.md", repo / "walkthrough.md", repo / "audio" / "transcripts.csv"],
    )
    monkeypatch.setattr(
        final_check,
        "CORE_CHARTS",
        [
            repo / "charts" / "wer_by_model.png",
            repo / "charts" / "locality_hit_by_model.png",
            repo / "charts" / "wer_by_condition.png",
            repo / "charts" / "locality_difficulty.png",
        ],
    )
    monkeypatch.setattr(
        final_check,
        "RESULT_ARTIFACTS",
        [
            repo / "results" / "transcripts.csv",
            repo / "results" / "metrics.csv",
            repo / "results" / "summary.md",
            repo / "results" / "failure_examples.md",
        ],
    )

    result = final_check.main(
        [
            "--output",
            str(repo / "results" / "final_check.md"),
            "--min-rows",
            "1",
            "--min-audio-files",
            "0",
        ]
    )
    assert result == 0
    output = (repo / "results" / "final_check.md").read_text(encoding="utf-8")
    assert "Warnings" in output
    assert "placeholder marker" in output


def test_audio_inventory_writes_progress_markdown(tmp_path: Path) -> None:
    manifest = tmp_path / "audio" / "transcripts.csv"
    audio_root = tmp_path / "audio" / "raw"
    output_md = tmp_path / "results" / "audio_inventory.md"
    _write_silence(audio_root / "done.wav")
    pd.DataFrame(
        [
            {
                "file": "done.wav",
                "locality": "Koramangala",
                "condition": "quiet",
                "language": "hinglish",
                "ground_truth_transcript": "main koramangala mein rehta hoon",
                "ground_truth_locality_canonical": "Koramangala",
            },
            {
                "file": "todo.wav",
                "locality": "Indiranagar",
                "condition": "noisy",
                "language": "hindi",
                "ground_truth_transcript": "",
                "ground_truth_locality_canonical": "Indiranagar",
            },
        ]
    ).to_csv(manifest, index=False)

    assert (
        audio_inventory.main(
            [
                "--transcripts-csv",
                str(manifest),
                "--audio-root",
                str(audio_root),
                "--output",
                str(output_md),
                "--top-pending",
                "5",
            ]
        )
        == 0
    )
    text = output_md.read_text(encoding="utf-8")
    assert "Rows fully ready for scoring: 1" in text
    assert "todo.wav" in text


def test_import_recordings_creates_wav_outputs_from_map(tmp_path: Path, monkeypatch) -> None:
    source_dir = tmp_path / "source"
    output_dir = tmp_path / "audio" / "raw"
    report_md = tmp_path / "results" / "recording_import_report.md"
    map_csv = tmp_path / "audio" / "recording_import_map.csv"
    source_dir.mkdir(parents=True)
    map_csv.parent.mkdir(parents=True)

    for name in ["Recording.m4a", "Recording (2).m4a", "Recording (3).m4a"]:
        (source_dir / name).write_bytes(b"demo")

    pd.DataFrame(
        [
            {
                "source_order": 1,
                "source_name": "Recording.m4a",
                "target_file": "a.wav",
                "status": "use",
                "notes": "",
            },
            {
                "source_order": 2,
                "source_name": "Recording (2).m4a",
                "target_file": "b.wav",
                "status": "use",
                "notes": "",
            },
            {
                "source_order": 3,
                "source_name": "Recording (3).m4a",
                "target_file": "b.wav",
                "status": "skip_duplicate",
                "notes": "duplicate",
            },
        ]
    ).to_csv(map_csv, index=False)

    def _fake_convert(source_path: Path, output_path: Path, *, ffmpeg_bin: str, force: bool) -> None:
        _write_silence(output_path)

    monkeypatch.setattr(import_recordings, "convert_with_ffmpeg", _fake_convert)

    assert (
        import_recordings.main(
            [
                "--map-csv",
                str(map_csv),
                "--source-dir",
                str(source_dir),
                "--output-dir",
                str(output_dir),
                "--report",
                str(report_md),
            ]
        )
        == 0
    )
    assert (output_dir / "a.wav").exists()
    assert (output_dir / "b.wav").exists()
    text = report_md.read_text(encoding="utf-8")
    assert "Imported WAV files: 2" in text
    assert "skip_duplicate" in text


def test_audio_qc_reports_missing_and_ok_rows(tmp_path: Path) -> None:
    manifest = tmp_path / "audio" / "transcripts.csv"
    audio_root = tmp_path / "audio" / "raw"
    output_md = tmp_path / "results" / "audio_qc.md"
    _write_silence(audio_root / "ok.wav")
    pd.DataFrame(
        [
            {
                "file": "ok.wav",
                "locality": "Koramangala",
                "condition": "quiet",
                "language": "hinglish",
            },
            {
                "file": "missing.wav",
                "locality": "Hebbal",
                "condition": "phone",
                "language": "hindi",
            },
        ]
    ).to_csv(manifest, index=False)

    assert (
        audio_qc.main(
            [
                "--transcripts-csv",
                str(manifest),
                "--audio-root",
                str(audio_root),
                "--output",
                str(output_md),
            ]
        )
        == 0
    )
    text = output_md.read_text(encoding="utf-8")
    assert "Status Summary" in text
    assert "missing.wav" in text


def test_transcript_entry_sheet_writes_markdown_and_csv(tmp_path: Path) -> None:
    manifest = tmp_path / "audio" / "transcripts.csv"
    audio_root = tmp_path / "audio" / "raw"
    map_csv = tmp_path / "audio" / "recording_import_map.csv"
    output_md = tmp_path / "results" / "transcript_entry_sheet.md"
    output_csv = tmp_path / "results" / "transcript_entry_sheet.csv"
    _write_silence(audio_root / "a.wav")
    pd.DataFrame(
        [
            {
                "file": "a.wav",
                "locality": "Koramangala",
                "condition": "quiet",
                "language": "hinglish",
                "ground_truth_transcript": "",
                "ground_truth_locality_canonical": "Koramangala",
            }
        ]
    ).to_csv(manifest, index=False)
    pd.DataFrame(
        [
            {
                "source_order": 1,
                "source_name": "Recording.m4a",
                "target_file": "a.wav",
                "status": "use",
                "notes": "demo note",
            }
        ]
    ).to_csv(map_csv, index=False)

    assert (
        transcript_entry_sheet.main(
            [
                "--transcripts-csv",
                str(manifest),
                "--audio-root",
                str(audio_root),
                "--map-csv",
                str(map_csv),
                "--output-md",
                str(output_md),
                "--output-csv",
                str(output_csv),
            ]
        )
        == 0
    )
    assert "Transcript Entry Sheet" in output_md.read_text(encoding="utf-8")
    csv_text = output_csv.read_text(encoding="utf-8")
    assert "heard_transcript" in csv_text
    assert "Recording.m4a" in csv_text


def test_language_review_flags_rows_from_import_notes(tmp_path: Path) -> None:
    manifest = tmp_path / "audio" / "transcripts.csv"
    audio_root = tmp_path / "audio" / "raw"
    map_csv = tmp_path / "audio" / "recording_import_map.csv"
    output_md = tmp_path / "results" / "language_review.md"
    _write_silence(audio_root / "a.wav")
    pd.DataFrame(
        [
            {
                "file": "a.wav",
                "locality": "Jayanagar",
                "condition": "quiet",
                "language": "kannada",
                "ground_truth_transcript": "",
                "ground_truth_locality_canonical": "Jayanagar",
            }
        ]
    ).to_csv(manifest, index=False)
    pd.DataFrame(
        [
            {
                "source_order": 6,
                "source_name": "Recording (6).m4a",
                "target_file": "a.wav",
                "status": "use",
                "notes": "Speaker used Hinglish or Hindi for some planned Kannada rows; filename is preserved.",
            }
        ]
    ).to_csv(map_csv, index=False)

    assert (
        language_review.main(
            [
                "--transcripts-csv",
                str(manifest),
                "--audio-root",
                str(audio_root),
                "--map-csv",
                str(map_csv),
                "--output",
                str(output_md),
            ]
        )
        == 0
    )
    text = output_md.read_text(encoding="utf-8")
    assert "Rows flagged for review: 1" in text
    assert "spoken language may be Hinglish/Hindi" in text


def test_listening_queue_writes_markdown_and_playlist(tmp_path: Path) -> None:
    manifest = tmp_path / "audio" / "transcripts.csv"
    audio_root = tmp_path / "audio" / "raw"
    map_csv = tmp_path / "audio" / "recording_import_map.csv"
    output_md = tmp_path / "results" / "listening_queue.md"
    playlist = tmp_path / "results" / "listening_queue.m3u8"
    _write_silence(audio_root / "a.wav", seconds=1.2)
    pd.DataFrame(
        [
            {
                "file": "a.wav",
                "locality": "Koramangala",
                "condition": "quiet",
                "language": "hinglish",
                "ground_truth_transcript": "",
                "ground_truth_locality_canonical": "Koramangala",
            }
        ]
    ).to_csv(manifest, index=False)
    pd.DataFrame(
        [
            {
                "source_order": 1,
                "source_name": "Recording.m4a",
                "target_file": "a.wav",
                "status": "use",
                "notes": "",
            }
        ]
    ).to_csv(map_csv, index=False)

    assert (
        listening_queue.main(
            [
                "--transcripts-csv",
                str(manifest),
                "--audio-root",
                str(audio_root),
                "--map-csv",
                str(map_csv),
                "--output-md",
                str(output_md),
                "--playlist",
                str(playlist),
            ]
        )
        == 0
    )
    playlist_text = playlist.read_text(encoding="utf-8")
    assert "#EXTM3U" in playlist_text
    assert "../audio/raw/a.wav" in playlist_text
    assert "Rows in queue: 1" in output_md.read_text(encoding="utf-8")


def test_transcript_packets_writes_batch_files(tmp_path: Path) -> None:
    manifest = tmp_path / "audio" / "transcripts.csv"
    audio_root = tmp_path / "audio" / "raw"
    map_csv = tmp_path / "audio" / "recording_import_map.csv"
    output_dir = tmp_path / "results" / "transcript_packets"
    _write_silence(audio_root / "a.wav")
    _write_silence(audio_root / "b.wav")
    pd.DataFrame(
        [
            {
                "file": "a.wav",
                "locality": "Koramangala",
                "condition": "quiet",
                "language": "hinglish",
                "ground_truth_transcript": "",
                "ground_truth_locality_canonical": "Koramangala",
            },
            {
                "file": "b.wav",
                "locality": "Indiranagar",
                "condition": "noisy",
                "language": "hindi",
                "ground_truth_transcript": "",
                "ground_truth_locality_canonical": "Indiranagar",
            },
        ]
    ).to_csv(manifest, index=False)
    pd.DataFrame(
        [
            {
                "source_order": 1,
                "source_name": "Recording.m4a",
                "target_file": "a.wav",
                "status": "use",
                "notes": "",
            },
            {
                "source_order": 2,
                "source_name": "Recording (2).m4a",
                "target_file": "b.wav",
                "status": "use",
                "notes": "",
            },
        ]
    ).to_csv(map_csv, index=False)
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "batch_9.md").write_text("stale", encoding="utf-8")
    (output_dir / "batch_9.csv").write_text("stale", encoding="utf-8")

    assert (
        transcript_packets.main(
            [
                "--transcripts-csv",
                str(manifest),
                "--audio-root",
                str(audio_root),
                "--map-csv",
                str(map_csv),
                "--batch-size",
                "1",
                "--output-dir",
                str(output_dir),
            ]
        )
        == 0
    )
    assert (output_dir / "index.md").exists()
    assert (output_dir / "batch_1.md").exists()
    assert (output_dir / "batch_1.csv").exists()
    assert not (output_dir / "batch_9.md").exists()
    assert not (output_dir / "batch_9.csv").exists()
    assert "Batch 1" in (output_dir / "index.md").read_text(encoding="utf-8")


def test_transcript_candidates_writes_review_outputs(tmp_path: Path) -> None:
    manifest = tmp_path / "audio" / "transcripts.csv"
    hyp_csv = tmp_path / "results" / "transcripts.csv"
    output_md = tmp_path / "results" / "transcript_candidates.md"
    output_csv = tmp_path / "results" / "transcript_candidates.csv"
    manifest.parent.mkdir(parents=True, exist_ok=True)
    hyp_csv.parent.mkdir(parents=True, exist_ok=True)

    pd.DataFrame(
        [
            {
                "file": "a.wav",
                "locality": "Koramangala",
                "condition": "quiet",
                "language": "hinglish",
                "ground_truth_transcript": "",
                "ground_truth_locality_canonical": "Koramangala",
            }
        ]
    ).to_csv(manifest, index=False)
    pd.DataFrame(
        [
            {
                "model": "hf_whisper_large_v3",
                "file": "a.wav",
                "locality": "Koramangala",
                "condition": "quiet",
                "language": "hinglish",
                "hypothesis": "haan main koramangala mein rehta hoon",
                "latency_ms": 1234.5,
                "detected_language": "",
                "error": pd.NA,
            },
            {
                "model": "deepgram_nova_2",
                "file": "a.wav",
                "locality": "Koramangala",
                "condition": "quiet",
                "language": "hinglish",
                "hypothesis": "",
                "latency_ms": 300.0,
                "detected_language": "hi",
                "error": "",
            },
        ]
    ).to_csv(hyp_csv, index=False)

    assert (
        transcript_candidates.main(
            [
                "--transcripts-csv",
                str(manifest),
                "--hyp-csv",
                str(hyp_csv),
                "--output-md",
                str(output_md),
                "--output-csv",
                str(output_csv),
            ]
        )
        == 0
    )
    text = output_md.read_text(encoding="utf-8")
    assert "Transcript Candidates" in text
    csv_text = output_csv.read_text(encoding="utf-8")
    assert "candidate_model" in csv_text
    assert "hf_whisper_large_v3" in csv_text
    assert "haan main koramangala mein rehta hoon" in csv_text


def test_locality_only_summary_writes_markdown_and_csv(tmp_path: Path) -> None:
    manifest = tmp_path / "audio" / "transcripts.csv"
    hyp_csv = tmp_path / "results" / "transcripts.csv"
    output_md = tmp_path / "results" / "locality_only_summary.md"
    output_csv = tmp_path / "results" / "locality_only_scores.csv"
    manifest.parent.mkdir(parents=True, exist_ok=True)
    hyp_csv.parent.mkdir(parents=True, exist_ok=True)

    pd.DataFrame(
        [
            {
                "file": "a.wav",
                "locality": "Koramangala",
                "condition": "quiet",
                "language": "hinglish",
                "ground_truth_transcript": "",
                "ground_truth_locality_canonical": "Koramangala",
            },
            {
                "file": "b.wav",
                "locality": "Indiranagar",
                "condition": "phone",
                "language": "hindi",
                "ground_truth_transcript": "",
                "ground_truth_locality_canonical": "Indiranagar",
            },
        ]
    ).to_csv(manifest, index=False)
    pd.DataFrame(
        [
            {
                "model": "hf_whisper_large_v3",
                "file": "a.wav",
                "locality": "Koramangala",
                "condition": "quiet",
                "language": "hinglish",
                "hypothesis": "main koramangala mein rehta hoon",
                "latency_ms": 1000.0,
                "detected_language": "hi",
                "error": pd.NA,
            },
            {
                "model": "deepgram_nova_2",
                "file": "b.wav",
                "locality": "Indiranagar",
                "condition": "phone",
                "language": "hindi",
                "hypothesis": "",
                "latency_ms": 500.0,
                "detected_language": "",
                "error": "401",
            },
        ]
    ).to_csv(hyp_csv, index=False)

    assert (
        locality_only_summary.main(
            [
                "--transcripts-csv",
                str(manifest),
                "--hyp-csv",
                str(hyp_csv),
                "--output-md",
                str(output_md),
                "--output-csv",
                str(output_csv),
            ]
        )
        == 0
    )
    assert "Locality-Only Summary" in output_md.read_text(encoding="utf-8")
    csv_text = output_csv.read_text(encoding="utf-8")
    assert "canonical_locality" in csv_text
    assert "Koramangala" in csv_text


def test_recording_batches_writes_batch_summary(tmp_path: Path) -> None:
    manifest = tmp_path / "audio" / "transcripts.csv"
    audio_root = tmp_path / "audio" / "raw"
    output_md = tmp_path / "results" / "recording_batches.md"
    _write_silence(audio_root / "a.wav")
    pd.DataFrame(
        [
            {
                "file": "a.wav",
                "locality": "Koramangala",
                "condition": "quiet",
                "language": "hinglish",
                "ground_truth_transcript": "main koramangala mein rehta hoon",
                "ground_truth_locality_canonical": "Koramangala",
            },
            {
                "file": "b.wav",
                "locality": "Indiranagar",
                "condition": "phone",
                "language": "hindi",
                "ground_truth_transcript": "",
                "ground_truth_locality_canonical": "Indiranagar",
            },
        ]
    ).to_csv(manifest, index=False)

    assert (
        recording_batches.main(
            [
                "--transcripts-csv",
                str(manifest),
                "--audio-root",
                str(audio_root),
                "--batch-size",
                "1",
                "--output",
                str(output_md),
            ]
        )
        == 0
    )
    text = output_md.read_text(encoding="utf-8")
    assert "Batch 1" in text
    assert "a.wav" in text


def test_ground_truth_spotcheck_writes_sampled_rows(tmp_path: Path) -> None:
    manifest = tmp_path / "audio" / "transcripts.csv"
    audio_root = tmp_path / "audio" / "raw"
    output_md = tmp_path / "results" / "ground_truth_spotcheck.md"
    _write_silence(audio_root / "a.wav")
    pd.DataFrame(
        [
            {
                "file": "a.wav",
                "locality": "Koramangala",
                "condition": "quiet",
                "language": "hinglish",
                "ground_truth_transcript": "main koramangala mein rehta hoon",
                "ground_truth_locality_canonical": "Koramangala",
            }
        ]
    ).to_csv(manifest, index=False)

    assert (
        ground_truth_spotcheck.main(
            [
                "--transcripts-csv",
                str(manifest),
                "--audio-root",
                str(audio_root),
                "--sample-size",
                "1",
                "--output",
                str(output_md),
            ]
        )
        == 0
    )
    text = output_md.read_text(encoding="utf-8")
    assert "Sampled Rows" in text
    assert "a.wav" in text


def test_env_status_strict_fails_when_required_keys_missing(tmp_path: Path, monkeypatch) -> None:
    output_md = tmp_path / "env_status.md"
    monkeypatch.delenv("DEEPGRAM_API_KEY", raising=False)
    monkeypatch.delenv("SARVAM_API_KEY", raising=False)
    monkeypatch.setattr(env_status, "_module_present", lambda _: True)

    assert env_status.main(["--output", str(output_md), "--strict"]) == 1
    text = output_md.read_text(encoding="utf-8")
    assert "DEEPGRAM_API_KEY" in text
    assert "missing" in text


def test_package_colab_inputs_writes_expected_zip_contents(tmp_path: Path, monkeypatch) -> None:
    repo = tmp_path / "repo"
    (repo / "src").mkdir(parents=True)
    (repo / "tests").mkdir(parents=True)
    (repo / "audio" / "raw").mkdir(parents=True)
    (repo / "notebooks").mkdir()
    for relative, content in {
        "README.md": "readme",
        "agents.md": "agents",
        "design_doc.md": "design",
        "prompts.md": "prompts",
        "recording_plan.md": "plan",
        "report.md": "report",
        "requirements.txt": "requirements",
        "roadmap.md": "roadmap",
        "run.ps1": "run",
        "system.md": "system",
        "walkthrough.md": "walkthrough",
        ".env.example": "DEEPGRAM_API_KEY=",
        "audio/transcripts.csv": "file\nsample.wav\n",
        "src/example.py": "print('x')\n",
        "tests/test_example.py": "def test_x():\n    assert True\n",
        "notebooks/colab_runner.ipynb": "{}",
    }.items():
        path = repo / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    _write_silence(repo / "audio" / "raw" / "sample.wav")

    monkeypatch.setattr(package_colab_inputs, "ROOT", repo)
    repo_zip = repo / "results" / "repo.zip"
    audio_zip = repo / "results" / "audio.zip"

    assert (
        package_colab_inputs.main(
            [
                "--repo-zip",
                str(repo_zip),
                "--audio-zip",
                str(audio_zip),
                "--audio-root",
                str(repo / "audio" / "raw"),
                "--transcripts-csv",
                str(repo / "audio" / "transcripts.csv"),
            ]
        )
        == 0
    )
    with zipfile.ZipFile(repo_zip) as archive:
        names = set(archive.namelist())
        assert "src/example.py" in names
        assert "audio/transcripts.csv" in names
    with zipfile.ZipFile(audio_zip) as archive:
        names = set(archive.namelist())
        assert "audio/raw/sample.wav" in names
        assert "audio/transcripts.csv" in names


def test_download_fleurs_subset_writes_metadata_and_audio(tmp_path: Path) -> None:
    output_root = tmp_path / "fleurs"
    metadata_path = download_fleurs_subset.write_subset(
        [
            {
                "id": 123,
                "transcription": "namaste duniya",
                "audio": {"bytes": b"RIFFdemo", "path": None},
            }
        ],
        output_root,
        dataset_name="google/fleurs",
        config="hi_in",
        split_name="test",
        prefix="fleurs_hi_in",
    )

    assert metadata_path.exists()
    assert (output_root / "fleurs_hi_in_01.wav").read_bytes() == b"RIFFdemo"
    metadata = pd.read_csv(metadata_path)
    assert metadata.loc[0, "ground_truth_transcript"] == "namaste duniya"
    assert metadata.loc[0, "dataset_id"] == 123


def test_report_context_and_walkthrough_notes_write_markdown(tmp_path: Path) -> None:
    gt_csv = tmp_path / "audio" / "transcripts.csv"
    hyp_csv = tmp_path / "results" / "transcripts.csv"
    metrics_csv = tmp_path / "results" / "metrics.csv"
    charts_dir = tmp_path / "charts"
    report_md = tmp_path / "results" / "report_context.md"
    walkthrough_md = tmp_path / "results" / "walkthrough_notes.md"

    gt_csv.parent.mkdir(parents=True)
    hyp_csv.parent.mkdir(parents=True)
    charts_dir.mkdir()
    (charts_dir / "wer_by_model.png").write_text("x", encoding="utf-8")
    (charts_dir / "locality_hit_by_model.png").write_text("x", encoding="utf-8")
    (charts_dir / "wer_by_condition.png").write_text("x", encoding="utf-8")
    (charts_dir / "latency_by_model.png").write_text("x", encoding="utf-8")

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
            {"model": "deepgram_nova_2", "file": "a.wav", "hypothesis": "main koramangala mein rehta hoon"},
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
                "wer": 0.0,
                "cer": 0.0,
                "hit": 1.0,
                "fuzzy_hit": 1.0,
                "phonetic_hit": 1.0,
                "latency_ms": 120.0,
                "error": pd.NA,
            },
            {
                "model": "whisper_large_v3",
                "file": "b.wav",
                "locality": "Indiranagar",
                "condition": "phone",
                "language": "hindi",
                "wer": 1.0,
                "cer": 0.8,
                "hit": 0.0,
                "fuzzy_hit": 0.0,
                "phonetic_hit": 0.0,
                "latency_ms": 80.0,
                "error": pd.NA,
            },
        ]
    ).to_csv(metrics_csv, index=False)

    assert (
        report_context.main(
            [
                "--metrics-csv",
                str(metrics_csv),
                "--hyp-csv",
                str(hyp_csv),
                "--ground-truth-csv",
                str(gt_csv),
                "--output",
                str(report_md),
            ]
        )
        == 0
    )
    assert (
        walkthrough_notes.main(
            [
                "--metrics-csv",
                str(metrics_csv),
                "--hyp-csv",
                str(hyp_csv),
                "--ground-truth-csv",
                str(gt_csv),
                "--charts-dir",
                str(charts_dir),
                "--output",
                str(walkthrough_md),
            ]
        )
        == 0
    )

    report_text = report_md.read_text(encoding="utf-8")
    walkthrough_text = walkthrough_md.read_text(encoding="utf-8")
    assert "Recommendation anchor" in report_text
    assert "deepgram_nova_2" in report_text
    assert "Slide 9 - Recommendation" in walkthrough_text
    assert "whisper_large_v3" in walkthrough_text


def test_report_draft_and_walkthrough_draft_write_markdown(tmp_path: Path) -> None:
    gt_csv = tmp_path / "audio" / "transcripts.csv"
    hyp_csv = tmp_path / "results" / "transcripts.csv"
    metrics_csv = tmp_path / "results" / "metrics.csv"
    charts_dir = tmp_path / "charts"
    report_md = tmp_path / "results" / "report_draft.md"
    walkthrough_md = tmp_path / "results" / "walkthrough_draft.md"

    gt_csv.parent.mkdir(parents=True)
    hyp_csv.parent.mkdir(parents=True)
    charts_dir.mkdir()
    for chart_name in [
        "wer_by_model.png",
        "locality_hit_by_model.png",
        "wer_by_condition.png",
        "latency_by_model.png",
    ]:
        (charts_dir / chart_name).write_text("x", encoding="utf-8")

    pd.DataFrame(
        [
            {
                "file": "a.wav",
                "ground_truth_transcript": "main koramangala mein rehta hoon",
                "ground_truth_locality_canonical": "Koramangala",
            }
        ]
    ).to_csv(gt_csv, index=False)
    pd.DataFrame(
        [{"model": "deepgram_nova_2", "file": "a.wav", "hypothesis": "main koramangala mein rehta hoon"}]
    ).to_csv(hyp_csv, index=False)
    pd.DataFrame(
        [
            {
                "model": "deepgram_nova_2",
                "file": "a.wav",
                "locality": "Koramangala",
                "condition": "quiet",
                "language": "hinglish",
                "wer": 0.0,
                "cer": 0.0,
                "hit": 1.0,
                "fuzzy_hit": 1.0,
                "phonetic_hit": 1.0,
                "latency_ms": 10.0,
                "error": pd.NA,
            }
        ]
    ).to_csv(metrics_csv, index=False)

    assert (
        report_draft.main(
            [
                "--metrics-csv",
                str(metrics_csv),
                "--hyp-csv",
                str(hyp_csv),
                "--ground-truth-csv",
                str(gt_csv),
                "--charts-dir",
                str(charts_dir),
                "--output",
                str(report_md),
            ]
        )
        == 0
    )
    assert (
        walkthrough_draft.main(
            [
                "--metrics-csv",
                str(metrics_csv),
                "--hyp-csv",
                str(hyp_csv),
                "--ground-truth-csv",
                str(gt_csv),
                "--charts-dir",
                str(charts_dir),
                "--output",
                str(walkthrough_md),
            ]
        )
        == 0
    )
    assert "Report Draft" in report_md.read_text(encoding="utf-8")
    assert "Slide 9 - Recommendation" in walkthrough_md.read_text(encoding="utf-8")


def test_insight_finder_and_failure_summary_write_outputs(tmp_path: Path) -> None:
    gt_csv = tmp_path / "audio" / "transcripts.csv"
    hyp_csv = tmp_path / "results" / "transcripts.csv"
    metrics_csv = tmp_path / "results" / "metrics.csv"
    insight_md = tmp_path / "results" / "insights.md"
    failure_md = tmp_path / "results" / "failure_summary.md"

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
            {"model": "deepgram_nova_2", "file": "a.wav", "hypothesis": "main koramangala mein rehta hoon"},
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
                "wer": 0.0,
                "cer": 0.0,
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

    assert insight_finder.main(["--metrics-csv", str(metrics_csv), "--output", str(insight_md)]) == 0
    assert (
        failure_summary.main(
            [
                "--ground-truth-csv",
                str(gt_csv),
                "--hyp-csv",
                str(hyp_csv),
                "--metrics-csv",
                str(metrics_csv),
                "--output",
                str(failure_md),
            ]
        )
        == 0
    )
    assert "Headline Bullets" in insight_md.read_text(encoding="utf-8")
    assert "By Model and Category" in failure_md.read_text(encoding="utf-8")


def test_preprocess_filters_manifest_condition(tmp_path: Path) -> None:
    src_dir = tmp_path / "audio" / "raw"
    dst_dir = tmp_path / "audio" / "phone"
    manifest = tmp_path / "audio" / "transcripts.csv"
    _write_silence(src_dir / "a.wav")
    _write_silence(src_dir / "b.wav")
    pd.DataFrame(
        [
            {"file": "a.wav", "condition": "phone"},
            {"file": "b.wav", "condition": "quiet"},
        ]
    ).to_csv(manifest, index=False)

    file_names = preprocess.load_manifest_file_names(manifest, "phone")
    count = preprocess.batch_make_phone_versions(src_dir, dst_dir, file_names=file_names)

    assert count == 1
    assert (dst_dir / "a.wav").exists()
    assert not (dst_dir / "b.wav").exists()


def test_download_fleurs_subset_infers_kannada_language() -> None:
    assert download_fleurs_subset.infer_language("kn_in") == "kannada"
    assert download_fleurs_subset.infer_language("hi_in") == "hindi"


def test_run_benchmark_evaluate_and_failure_support_alt_outputs(tmp_path: Path, monkeypatch) -> None:
    manifest = tmp_path / "audio" / "external" / "kn" / "metadata.csv"
    audio_root = tmp_path / "audio" / "external" / "kn"
    results_dir = tmp_path / "results" / "kn"
    hyp_csv = results_dir / "transcripts.csv"
    metrics_csv = results_dir / "metrics.csv"
    summary_md = results_dir / "summary.md"
    failure_md = results_dir / "failure_examples.md"
    raw_dir = results_dir / "raw"

    _write_silence(audio_root / "a.wav")
    pd.DataFrame(
        [
            {
                "file": "a.wav",
                "locality": "",
                "condition": "external",
                "language": "kannada",
                "ground_truth_transcript": "namma ooru",
                "ground_truth_locality_canonical": "",
            }
        ]
    ).to_csv(manifest, index=False)

    class DummyTranscriber:
        name = "dummy_model"

        def transcribe(self, wav_path: Path) -> TranscriptionResult:
            return TranscriptionResult(text="namma ooru", latency_ms=12.0, raw_response={"ok": True})

    monkeypatch.setattr(run_benchmark, "ROOT", tmp_path)
    monkeypatch.setattr(run_benchmark, "TRANSCRIPTS_CSV", manifest)
    monkeypatch.setattr(run_benchmark, "DEFAULT_RESULTS_RAW", raw_dir)
    monkeypatch.setattr(run_benchmark, "DEFAULT_RESULTS_TRANSCRIPTS", hyp_csv)
    monkeypatch.setattr(run_benchmark, "load_transcriber", lambda name, keywords=None: DummyTranscriber())

    assert (
        run_benchmark.main(
            [
                "--models",
                "dummy",
                "--audio-root",
                "audio/external/kn",
                "--transcripts-csv",
                "audio/external/kn/metadata.csv",
                "--results-transcripts-csv",
                str(hyp_csv),
                "--results-raw-dir",
                str(raw_dir),
            ]
        )
        == 0
    )
    assert hyp_csv.exists()
    assert any(raw_dir.glob("*.json"))

    monkeypatch.setattr(evaluate, "ROOT", tmp_path)
    assert (
        evaluate.main(
            [
                "--ground-truth-csv",
                str(manifest),
                "--hyp-csv",
                str(hyp_csv),
                "--metrics-csv",
                str(metrics_csv),
                "--summary-md",
                str(summary_md),
            ]
        )
        == 0
    )
    assert metrics_csv.exists()
    assert summary_md.exists()

    monkeypatch.setattr(failure_explorer, "ROOT", tmp_path)
    assert (
        failure_explorer.main(
            [
                "--ground-truth-csv",
                str(manifest),
                "--hyp-csv",
                str(hyp_csv),
                "--metrics-csv",
                str(metrics_csv),
                "--output",
                str(failure_md),
            ]
        )
        == 0
    )
    assert failure_md.exists()


def test_benchmark_matrix_cache_audit_and_report_snippets_write_outputs(tmp_path: Path) -> None:
    manifest = tmp_path / "audio" / "transcripts.csv"
    hyp_csv = tmp_path / "results" / "transcripts.csv"
    metrics_csv = tmp_path / "results" / "metrics.csv"
    raw_dir = tmp_path / "results" / "raw"
    matrix_md = tmp_path / "results" / "benchmark_matrix.md"
    audit_md = tmp_path / "results" / "cache_audit.md"
    snippets_md = tmp_path / "results" / "report_snippets.md"
    manifest.parent.mkdir(parents=True)
    raw_dir.mkdir(parents=True)

    pd.DataFrame(
        [
            {
                "file": "a.wav",
                "locality": "Koramangala",
                "condition": "quiet",
                "language": "hinglish",
                "ground_truth_transcript": "main koramangala mein rehta hoon",
                "ground_truth_locality_canonical": "Koramangala",
            }
        ]
    ).to_csv(manifest, index=False)
    pd.DataFrame(
        [
            {
                "model": "deepgram_nova_2",
                "file": "a.wav",
                "locality": "Koramangala",
                "condition": "quiet",
                "language": "hinglish",
                "hypothesis": "main koramangala mein rehta hoon",
                "latency_ms": 10.0,
                "detected_language": "hi",
                "error": "",
            }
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
                "wer": 0.0,
                "cer": 0.0,
                "hit": 1.0,
                "fuzzy_hit": 1.0,
                "phonetic_hit": 1.0,
                "latency_ms": 10.0,
                "error": "",
            }
        ]
    ).to_csv(metrics_csv, index=False)
    (raw_dir / "deepgram_nova_2__a.json").write_text('{"text":"ok","error":""}', encoding="utf-8")

    assert (
        benchmark_matrix.main(
            [
                "--transcripts-csv",
                str(manifest),
                "--hyp-csv",
                str(hyp_csv),
                "--metrics-csv",
                str(metrics_csv),
                "--raw-dir",
                str(raw_dir),
                "--output",
                str(matrix_md),
            ]
        )
        == 0
    )
    assert (
        cache_audit.main(
            [
                "--hyp-csv",
                str(hyp_csv),
                "--raw-dir",
                str(raw_dir),
                "--output",
                str(audit_md),
            ]
        )
        == 0
    )
    assert (
        report_snippets.main(
            [
                "--metrics-csv",
                str(metrics_csv),
                "--hyp-csv",
                str(hyp_csv),
                "--ground-truth-csv",
                str(manifest),
                "--output",
                str(snippets_md),
            ]
        )
        == 0
    )

    assert "Coverage summary" in matrix_md.read_text(encoding="utf-8")
    assert "OK rows: 1" in audit_md.read_text(encoding="utf-8")
    assert "TL;DR candidate" in snippets_md.read_text(encoding="utf-8")


def test_results_index_and_compare_runs_write_outputs(tmp_path: Path) -> None:
    results_root = tmp_path / "results"
    charts_root = tmp_path / "charts"
    output_index = results_root / "results_index.md"
    output_compare = results_root / "compare_runs.md"
    main_metrics = results_root / "metrics.csv"
    external_dir = results_root / "external_hi"
    external_metrics = external_dir / "metrics.csv"

    results_root.mkdir(parents=True)
    external_dir.mkdir()
    (results_root / "raw").mkdir()
    (external_dir / "raw").mkdir()
    charts_root.mkdir()
    (charts_root / "wer_by_model.png").write_text("x", encoding="utf-8")
    (charts_root / "external_hi").mkdir()
    (charts_root / "external_hi" / "wer_by_model.png").write_text("x", encoding="utf-8")

    pd.DataFrame(
        [
            {
                "model": "deepgram_nova_2",
                "file": "a.wav",
                "wer": 0.2,
                "cer": 0.1,
                "hit": 0.8,
                "fuzzy_hit": 0.9,
                "phonetic_hit": 0.9,
                "latency_ms": 100.0,
            }
        ]
    ).to_csv(main_metrics, index=False)
    pd.DataFrame(
        [
            {
                "model": "deepgram_nova_2",
                "file": "a.wav",
                "wer": 0.1,
                "cer": 0.05,
                "hit": 1.0,
                "fuzzy_hit": 1.0,
                "phonetic_hit": 1.0,
                "latency_ms": 90.0,
            }
        ]
    ).to_csv(external_metrics, index=False)
    (results_root / "transcripts.csv").write_text("x", encoding="utf-8")
    (external_dir / "summary.md").write_text("x", encoding="utf-8")
    (results_root / "raw" / "main.json").write_text("{}", encoding="utf-8")
    (external_dir / "raw" / "external.json").write_text("{}", encoding="utf-8")

    assert (
        results_index.main(
            [
                "--results-root",
                str(results_root),
                "--charts-root",
                str(charts_root),
                "--output",
                str(output_index),
            ]
        )
        == 0
    )
    assert (
        compare_runs.main(
            [
                "--left-metrics-csv",
                str(main_metrics),
                "--right-metrics-csv",
                str(external_metrics),
                "--left-label",
                "main",
                "--right-label",
                "external",
                "--output",
                str(output_compare),
            ]
        )
        == 0
    )

    assert "Bundle Table" in output_index.read_text(encoding="utf-8")
    assert "delta_right_minus_left" in output_compare.read_text(encoding="utf-8")


def test_cost_scenarios_transcript_matrix_external_index_and_next_actions(tmp_path: Path, monkeypatch) -> None:
    cost_md = tmp_path / "results" / "cost_scenarios.md"
    assert cost_scenarios.main(["--hours-per-day", "10", "--days-per-month", "2", "--usd-inr", "80", "--output", str(cost_md)]) == 0
    assert "Deepgram" in cost_md.read_text(encoding="utf-8")

    manifest = tmp_path / "audio" / "transcripts.csv"
    hyp_csv = tmp_path / "results" / "transcripts.csv"
    metrics_csv = tmp_path / "results" / "metrics.csv"
    matrix_md = tmp_path / "results" / "transcript_matrix_check.md"
    manifest.parent.mkdir(parents=True)
    pd.DataFrame(
        [
            {"file": "a.wav"},
            {"file": "b.wav"},
        ]
    ).to_csv(manifest, index=False)
    pd.DataFrame(
        [
            {"model": "deepgram_nova_2", "file": "a.wav", "error": ""},
        ]
    ).to_csv(hyp_csv, index=False)
    pd.DataFrame(
        [
            {"model": "deepgram_nova_2", "file": "a.wav", "wer": 0.0},
        ]
    ).to_csv(metrics_csv, index=False)
    assert (
        transcript_matrix_check.main(
            [
                "--transcripts-csv",
                str(manifest),
                "--hyp-csv",
                str(hyp_csv),
                "--metrics-csv",
                str(metrics_csv),
                "--models",
                "deepgram_nova_2",
                "--output",
                str(matrix_md),
            ]
        )
        == 0
    )
    assert "missing_transcript" in matrix_md.read_text(encoding="utf-8")

    external_root = tmp_path / "audio" / "external" / "fleurs"
    external_root.mkdir(parents=True)
    _write_silence(external_root / "a.wav")
    pd.DataFrame(
        [
            {
                "file": "a.wav",
                "condition": "external",
                "language": "hindi",
                "dataset": "google/fleurs",
            }
        ]
    ).to_csv(external_root / "metadata.csv", index=False)
    external_md = tmp_path / "results" / "external_dataset_index.md"
    assert (
        external_dataset_index.main(
            [
                "--external-root",
                str(tmp_path / "audio" / "external"),
                "--output",
                str(external_md),
            ]
        )
        == 0
    )
    assert "google/fleurs" in external_md.read_text(encoding="utf-8")

    repo = tmp_path / "repo"
    (repo / "audio").mkdir(parents=True)
    pd.DataFrame(
        [
            {
                "file": "a.wav",
                "ground_truth_transcript": "",
            }
        ]
    ).to_csv(repo / "audio" / "transcripts.csv", index=False)
    (repo / "results").mkdir()
    next_md = repo / "results" / "next_actions.md"
    monkeypatch.setattr(next_actions, "ROOT", repo)
    monkeypatch.delenv("DEEPGRAM_API_KEY", raising=False)
    monkeypatch.delenv("SARVAM_API_KEY", raising=False)
    assert next_actions.main(["--output", str(next_md)]) == 0
    text = next_md.read_text(encoding="utf-8")
    assert "No self-recorded WAV files" in text
    assert "DEEPGRAM_API_KEY" in text
    assert "transcript_entry_sheet" in text


def test_package_submission_creates_zip_without_env(tmp_path: Path, monkeypatch) -> None:
    repo = tmp_path / "repo"
    (repo / "src").mkdir(parents=True)
    (repo / "tests").mkdir(parents=True)
    (repo / "audio" / "raw").mkdir(parents=True)
    (repo / "results").mkdir()
    (repo / "charts").mkdir()
    (repo / "notebooks").mkdir()

    for relative, content in {
        ".env.example": "DEEPGRAM_API_KEY=",
        ".env": "secret",
        "README.md": "readme",
        "agents.md": "agents",
        "design_doc.md": "design",
        "prompts.md": "prompts",
        "recording_plan.md": "plan",
        "recording_setup.md": "setup",
        "report.md": "report",
        "requirements.txt": "requirements",
        "roadmap.md": "roadmap",
        "run.ps1": "run",
        "system.md": "system",
        "walkthrough.md": "walkthrough",
        "audio/transcripts.csv": "file\nsample.wav\n",
        "src/example.py": "print('x')\n",
        "tests/test_example.py": "def test_x():\n    assert True\n",
        "results/metrics.csv": "model,wer,cer,hit,fuzzy_hit,phonetic_hit,latency_ms\n",
        "charts/wer_by_model.png": "x",
        "notebooks/colab_runner.ipynb": "{}",
    }.items():
        path = repo / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    _write_silence(repo / "audio" / "raw" / "sample.wav")

    monkeypatch.setattr(package_submission, "ROOT", repo)
    output_zip = repo / "results" / "submission_bundle.zip"
    manifest_md = repo / "results" / "submission_bundle_manifest.md"

    assert (
        package_submission.main(
            [
                "--audio-root",
                str(repo / "audio" / "raw"),
                "--transcripts-csv",
                str(repo / "audio" / "transcripts.csv"),
                "--results-dir",
                str(repo / "results"),
                "--charts-dir",
                str(repo / "charts"),
                "--output-zip",
                str(output_zip),
                "--manifest-output",
                str(manifest_md),
            ]
        )
        == 0
    )

    with zipfile.ZipFile(output_zip) as archive:
        names = set(archive.namelist())
        assert "audio/raw/sample.wav" in names
        assert ".env" not in names
    assert "Included Files" in manifest_md.read_text(encoding="utf-8")
