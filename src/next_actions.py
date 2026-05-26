"""Suggest the next concrete commands based on current repo state."""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUTPUT = ROOT / "results" / "next_actions.md"


def _exists_env_var(name: str) -> bool:
    return bool(str(os.getenv(name, "")).strip())


def build_state() -> dict[str, object]:
    manifest_path = ROOT / "audio" / "transcripts.csv"
    audio_root = ROOT / "audio" / "raw"
    results_dir = ROOT / "results"
    metrics_csv = results_dir / "metrics.csv"
    manifest = pd.read_csv(manifest_path) if manifest_path.exists() else pd.DataFrame()
    wav_count = len(list(audio_root.glob("*.wav"))) if audio_root.exists() else 0
    empty_ground_truth = (
        int(manifest["ground_truth_transcript"].fillna("").astype(str).str.strip().eq("").sum())
        if "ground_truth_transcript" in manifest.columns
        else 0
    )
    scored_rows = 0
    if metrics_csv.exists():
        scored_rows = int(pd.read_csv(metrics_csv)["wer"].notna().sum())

    return {
        "manifest_rows": len(manifest),
        "wav_count": wav_count,
        "empty_ground_truth": empty_ground_truth,
        "has_deepgram_key": _exists_env_var("DEEPGRAM_API_KEY"),
        "has_sarvam_key": _exists_env_var("SARVAM_API_KEY"),
        "has_metrics": metrics_csv.exists(),
        "scored_rows": scored_rows,
        "has_failure_examples": (results_dir / "failure_examples.md").exists(),
        "has_charts": (ROOT / "charts" / "wer_by_model.png").exists(),
    }


def render_markdown(state: dict[str, object]) -> str:
    blockers: list[str] = []
    commands: list[str] = []

    if int(state["wav_count"]) == 0:
        blockers.append("No self-recorded WAV files are present under `audio/raw/`.")
        commands.append("Record the first batch, then run `python -m src.recording_batches` and `python -m src.audio_inventory`.")
    if int(state["empty_ground_truth"]) > 0:
        blockers.append(f"{state['empty_ground_truth']} manifest rows still have empty `ground_truth_transcript`.")
        commands.append(
            "Generate `python -m src.transcript_entry_sheet`, `python -m src.listening_queue`, and `python -m src.transcript_packets` before you start listening."
        )
        commands.append(
            "Run `python -m src.language_review` and fix any manifest language rows that do not match the spoken audio."
        )
        commands.append("Fill the missing rows in `audio/transcripts.csv`, then run `python -m src.ground_truth_spotcheck`.")
    if not bool(state["has_deepgram_key"]):
        blockers.append("`DEEPGRAM_API_KEY` is missing from the environment.")
        commands.append("Add the real Deepgram key, then run `python -m src.probe_models --models deepgram --limit 3`.")
    if not bool(state["has_sarvam_key"]):
        blockers.append("`SARVAM_API_KEY` is missing from the environment.")
        commands.append("Add the real Sarvam key, then run `python -m src.probe_models --models sarvam --limit 3`.")
    if int(state["wav_count"]) > 0 and int(state["empty_ground_truth"]) == 0:
        commands.append("Run `python -m src.probe_models --models deepgram,whisper,sarvam --limit 3` before the full benchmark.")
        commands.append("Then run `python -m src.run_benchmark --models deepgram,whisper,indic_whisper,sarvam`.")
    if bool(state["has_metrics"]):
        commands.append("Refresh `python -m src.evaluate`, `python -m src.failure_explorer`, `python -m src.make_charts`, and `python -m src.insight_finder` after every real benchmark run.")
    else:
        commands.append("No main metrics bundle exists yet. The first real benchmark run should be followed by `evaluate`, `failure_explorer`, and `make_charts`.")
    if bool(state["has_failure_examples"]) and bool(state["has_charts"]):
        commands.append("Once the self-recorded run lands, regenerate `report_draft`, `walkthrough_draft`, `cost_scenarios`, and `final_check`.")

    lines = [
        "# Next Actions",
        "",
        f"- Manifest rows: {state['manifest_rows']}",
        f"- Self-recorded WAV files: {state['wav_count']}",
        f"- Empty ground-truth rows: {state['empty_ground_truth']}",
        f"- Deepgram key present: {'yes' if state['has_deepgram_key'] else 'no'}",
        f"- Sarvam key present: {'yes' if state['has_sarvam_key'] else 'no'}",
        f"- Main scored rows already present: {state['scored_rows']}",
        "",
        "## Blockers",
        "",
    ]
    if blockers:
        lines.extend(f"- {item}" for item in blockers)
    else:
        lines.append("- None")
    lines.extend(["", "## Recommended Commands", ""])
    lines.extend(f"- {command}" for command in commands)
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Suggest the next concrete commands based on repo state.")
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT), help="Markdown output path.")
    args = parser.parse_args(argv)

    output_path = Path(args.output)
    if not output_path.is_absolute():
        output_path = ROOT / output_path

    state = build_state()
    markdown = render_markdown(state)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(markdown, encoding="utf-8")
    sys.stdout.buffer.write(markdown.encode("utf-8", errors="replace"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
