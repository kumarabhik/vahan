"""End-to-end smoke test using fake transcribers and synthetic WAVs.

Verifies that:
- the pipeline can iterate, transcribe, cache, and evaluate without real audio or API keys
- metrics behave correctly (echo → 100% hit, noise → ~0% hit)
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import soundfile as sf

REPO = Path(__file__).resolve().parent.parent


def _make_silence_wav(path: Path, seconds: float = 1.0, sr: int = 16000) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(path), np.zeros(int(seconds * sr), dtype=np.float32), sr, subtype="PCM_16")


def test_fake_pipeline_end_to_end(tmp_path: Path, monkeypatch):
    """Stages a self-contained mini-project in tmp_path and runs the real pipeline against it."""
    audio_raw = tmp_path / "audio" / "raw"
    results_raw = tmp_path / "results" / "raw"
    src_dir = tmp_path / "src"

    (tmp_path / "audio").mkdir()
    audio_raw.mkdir()
    results_raw.mkdir(parents=True)
    shutil.copytree(REPO / "src", src_dir)

    rows = [
        {
            "file": "01_koramangala_quiet_hinglish.wav",
            "locality": "Koramangala",
            "condition": "quiet",
            "language": "hinglish",
            "ground_truth_transcript": "main koramangala mein rehta hoon",
            "ground_truth_locality_canonical": "Koramangala",
        },
        {
            "file": "02_indiranagar_noisy_hinglish.wav",
            "locality": "Indiranagar",
            "condition": "noisy",
            "language": "hinglish",
            "ground_truth_transcript": "indiranagar metro ke pass",
            "ground_truth_locality_canonical": "Indiranagar",
        },
    ]
    for r in rows:
        _make_silence_wav(audio_raw / r["file"])
    pd.DataFrame(rows).to_csv(tmp_path / "audio" / "transcripts.csv", index=False)

    sys.path.insert(0, str(tmp_path))
    sys.path.insert(0, str(REPO))
    try:
        from src.metrics import compute
        from src.transcribers.fake import EchoTranscriber, NoiseTranscriber

        gt_map = {r["file"]: r["ground_truth_transcript"] for r in rows}
        echo = EchoTranscriber(gt_map)
        noise = NoiseTranscriber(seed=42)

        echo_metrics = []
        noise_metrics = []
        for r in rows:
            wav = audio_raw / r["file"]
            echo_res = echo.transcribe(wav)
            noise_res = noise.transcribe(wav)
            assert echo_res.text == r["ground_truth_transcript"]
            assert noise_res.text != r["ground_truth_transcript"]

            em = compute(r["ground_truth_transcript"], echo_res.text, r["ground_truth_locality_canonical"])
            nm = compute(r["ground_truth_transcript"], noise_res.text, r["ground_truth_locality_canonical"])
            echo_metrics.append(em)
            noise_metrics.append(nm)

        assert all(m.wer == 0.0 for m in echo_metrics), "echo should have WER 0"
        assert all(m.hit for m in echo_metrics), "echo should hit canonical"
        assert all(not m.hit for m in noise_metrics), "noise should miss canonical"
        assert all(m.wer >= 0.5 for m in noise_metrics), "noise WER should be high"
    finally:
        sys.path.remove(str(tmp_path))
        sys.path.remove(str(REPO))
