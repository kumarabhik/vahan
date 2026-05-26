# ASR Shootout - Roadmap

> Legend: `[x]` done, `[~]` in progress, `[ ]` not started

## Phase 0 - Setup

- [x] Read the assignment and extract requirements
- [x] Write `design_doc.md`
- [x] Write `roadmap.md`
- [x] Write `system.md`
- [x] Write `agents.md`
- [x] Create `.gitignore`
- [x] Create `requirements.txt`
- [x] Create `.env.example`
- [x] Initialize the git repo
- [x] Create the folder skeleton
- [x] Write `README.md`
- [x] Seed `audio/transcripts.csv`
- [x] Install Python 3.11 and create `.venv311`
- [x] Install heavy dependencies in `.venv311`
- [x] Verify `faster-whisper`, `transformers`, and `deepgram-sdk`

## Phase 1 - Record the Dataset

### Pre-recording

- [x] Draft `prompts.md`
- [x] Lock the condition matrix in `recording_plan.md`
- [x] Pre-fill the 30-row planning manifest in `audio/transcripts.csv`
- [x] Note the current recording source path: `C:\Users\kumar\Documents\Sound Recordings`
- [ ] Identify the quiet location, noisy location, and phone-call setup

### Recording

- [x] Record localities 01-10
- [x] Record localities 11-20
- [x] Record localities 21-30
- [x] Save all files under `audio/raw/`
- [ ] Spot-check and re-record any weak clips

### Ground truth

- [ ] Fill `ground_truth_transcript` for all 30 rows
- [ ] Sanity-check three random rows against the actual audio

## Phase 2 - Build and Harden the Pipeline

- [x] Implement `src/normalize.py`
- [x] Implement `src/metrics.py`
- [x] Implement `src/transcribers/base.py`
- [x] Implement fake transcribers for smoke tests
- [x] Implement Deepgram, Whisper, IndicWhisper, and Sarvam adapters
- [x] Add a hosted Hugging Face Whisper adapter
- [x] Implement `src/run_benchmark.py`
- [x] Implement `src/evaluate.py`
- [x] Implement `src/preprocess.py`
- [x] Implement `src/validate.py`
- [x] Implement `src/make_charts.py`
- [x] Implement `src/failure_explorer.py`
- [x] Add Deepgram locality keyword biasing via `--keywords`
- [x] Add alternate-manifest support for external datasets
- [x] Make `src.evaluate` emit `results/summary.md`
- [x] Add probe entrypoints for Deepgram and Sarvam
- [x] Enhance `src.validate.py` for planning manifests and external dataset manifests
- [x] Enhance `src.make_charts.py` with extra latency/language charts and safer empty-locality handling
- [x] Add `src.probe_models.py`
- [x] Add `src.recommend.py`
- [x] Add `src.final_check.py`
- [x] Add `src.audio_inventory.py`
- [x] Add `audio/recording_import_map.csv`
- [x] Add `src.import_recordings.py`
- [x] Add `src.audio_qc.py`
- [x] Add `src.env_status.py`
- [x] Add `src.package_colab_inputs.py`
- [x] Add reproducible `src.download_fleurs_subset.py`
- [x] Generalize `src.download_fleurs_subset.py` for non-Hindi configs
- [x] Add alternate output-path support to `src.run_benchmark`, `src.evaluate`, and `src.failure_explorer`
- [x] Add `src.benchmark_matrix.py`
- [x] Add `src.cache_audit.py`
- [x] Add `src.report_snippets.py`
- [x] Enhance `src.preprocess.py` with manifest-aware phone-copy generation
- [x] Write `recording_setup.md`
- [x] Add `src.recording_batches.py`
- [x] Add `src.ground_truth_spotcheck.py`
- [x] Add `src.results_index.py`
- [x] Add `src.compare_runs.py`
- [x] Add `src.package_submission.py`
- [x] Add `src.report_draft.py`
- [x] Add `src.walkthrough_draft.py`
- [x] Add `src.insight_finder.py`
- [x] Add `src.failure_summary.py`
- [x] Add `src.cost_scenarios.py`
- [x] Add `src.transcript_matrix_check.py`
- [x] Add `src.external_dataset_index.py`
- [x] Add `src.next_actions.py`
- [x] Add `src.report_context.py`
- [x] Add `src.walkthrough_notes.py`
- [x] Add `src.locality_only_summary.py` for provisional locality-hit analysis before transcript text is confirmed
- [x] Pin `datasets` for the external-set rebuild path
- [x] Add heuristic failure categories in `src.failure_explorer.py`
- [x] Write `notebooks/colab_runner.ipynb`
- [x] Write `walkthrough.md`
- [x] Refresh `report.md` with pricing placeholders and sources
- [x] Refresh `README.md` and `run.ps1` to expose the new helper flow
- [x] Expand `run.ps1` to forward extra CLI args into helper commands
- [x] Tighten `src.final_check.py` with draft and bundle artifacts
- [x] Refresh the report pricing section with current public rates and sources
- [x] Import the current M4A recordings into `audio/raw/*.wav`
- [x] Run audio QC and manifest validation on the imported WAVs
- [x] Keep the test suite green

### Smoke tests

- [x] `tests/test_pipeline_smoke.py`
- [x] `tests/test_reporting_tools.py`
- [x] `tests/test_helper_tools.py`
- [x] `pytest tests` green in `.venv311` after the helper expansion (`42/42`)

## Phase 3 - Run the Real Models

### Deepgram

- [x] Put a real `DEEPGRAM_API_KEY` in `.env`
- [x] Verify the SDK v3 surface and fake-key error path
- [x] Probe 3 real self-recorded clips and confirm a `200` response
- [ ] Decide `nova-2-general` vs `nova-2-phonecall`
- [x] Run all 30 files

### Whisper

- [x] Verify `faster-whisper` loads in `.venv311`
- [x] Verify `whisper_large_v3` runs on 5 external FLEURS Hindi clips
- [x] Verify `src.probe_models` works on a cached external Whisper sample
- [x] Run all 30 self-recorded files

### Indic model

- [ ] Decide IndicConformer vs IndicWhisper
- [ ] Run the chosen model on all 30 files

### Sarvam

- [ ] Put a real `SARVAM_API_KEY` in `.env`
- [x] Verify the current API surface and fake-key error path
- [ ] Run all 30 self-recorded files

### Validation

- [x] Confirm the full main-set transcript matrix is populated
- [ ] Spot-check 5 random `(model, file)` rows

## Phase 4 - Analysis

- [~] Analysis tooling is ready: `results/summary.md`, `results/failure_examples.md`, and `charts/`
- [x] Add `results/recommendation.md` and `results/final_check.md` helper generation
- [x] Add `results/locality_only_summary.md` and `results/locality_only_scores.csv` for provisional business-metric readout
- [x] Run `python -m src.evaluate` on the self-recorded benchmark outputs
- [x] Run `python -m src.failure_explorer`
- [x] Run `python -m src.make_charts`
- [x] Write the concrete failure analysis section from real outputs
- [x] Identify one non-obvious insight from the self-recorded set

### Stretch

- [x] Download a 20-sample Hindi FLEURS subset to `audio/external/fleurs/`
- [x] Verify a separate bundled external smoke run under `results/external_hi/` and `charts/external_hi/`
- [ ] If time permits, add MUCS or Kathbath for broader comparison

## Phase 5 - Report and Walkthrough

- [~] `report.md` scaffold is ready, including pricing sources
- [x] `README.md` now documents the reproducible flow and Colab fallback
- [x] `walkthrough.md` has the 10-slide skeleton
- [x] Replace placeholders in `report.md` with real benchmark numbers
- [x] Pull concrete examples from `results/failure_examples.md`
- [x] Turn `walkthrough.md` into the final spoken deck
- [ ] Practice the walkthrough once end-to-end

## Immediate Next Steps

- [~] Fill `ground_truth_transcript` for the imported 30-file audio set
  Transcript-entry prep now includes `results/transcript_entry_sheet.{md,csv}`, `results/listening_queue.{md,m3u8}`, and `results/transcript_packets/`.
  Language drift review now has a dedicated report at `results/language_review.md`.
  Model-output review now has `results/transcript_candidates.{md,csv}` from the completed Deepgram, HF Whisper, and Whisper runs.
- [~] Review `results/locality_only_summary.md` as the provisional business-metric ranking until WER is unlocked
- [ ] Add a real Sarvam API key to `.env`
- [ ] Decide the final Deepgram variant (`nova-2` vs `nova-2-phonecall`) if time permits
- [ ] Run the remaining model lanes you still want in the final comparison
- [x] Re-run evaluation, failure explorer, and charts on the self-recorded set
- [ ] Sync `audio/transcripts.csv` with the confirmed transcript lines already captured in `results/self_recorded_manifest_from_chat.csv`
