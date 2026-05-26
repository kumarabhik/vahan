# ASR Shootout - Vahan AI Intern Assessment

Benchmark of ASR systems for Hindi, Hinglish, and Kannada locality utterances on a self-recorded dataset of Bangalore localities. Deepgram is the mandated baseline; the current codebase also supports faster-whisper, IndicWhisper, and Sarvam.

## Quick start

```powershell
py -3.11 -m venv .venv311
.venv311\Scripts\Activate.ps1
python -m pip install -r requirements.txt

copy .env.example .env
# fill DEEPGRAM_API_KEY and SARVAM_API_KEY before paid/API runs

python -m src.validate --allow-empty-ground-truth
python -m src.audio_inventory
python -m src.import_recordings --source-dir "C:\Users\kumar\Documents\Sound Recordings" --force
python -m src.audio_qc
python -m src.transcript_entry_sheet --pending-only
python -m src.language_review
python -m src.listening_queue
python -m src.transcript_packets --pending-only
python -m src.locality_only_summary
python -m src.recording_batches
python -m src.ground_truth_spotcheck --allow-empty-ground-truth
python -m src.env_status
python -m src.preprocess
python -m src.probe_models --models deepgram,whisper,sarvam --limit 3
python -m src.probe_models --models hf_whisper --limit 1 --force
python -m src.run_benchmark --models deepgram,whisper
python -m src.evaluate
python -m src.failure_explorer --top 5 --sort wer --grouped-by model
python -m src.failure_summary
python -m src.make_charts
python -m src.recommend
python -m src.benchmark_matrix
python -m src.transcript_matrix_check
python -m src.cache_audit
python -m src.insight_finder
python -m src.cost_scenarios
python -m src.external_dataset_index
python -m src.next_actions
python -m src.results_index
python -m src.compare_runs --left-metrics-csv results/metrics.csv --right-metrics-csv results/external_hi/metrics.csv --left-label main --right-label external_hi
python -m src.report_snippets
python -m src.report_context
python -m src.report_draft
python -m src.walkthrough_notes
python -m src.walkthrough_draft
python -m src.package_submission
python -m src.final_check --min-audio-files 0

python -m pytest tests
```

## Helpful commands

```powershell
# Deepgram baseline, no biasing
python -m src.run_benchmark --models deepgram --force

# Hosted Hugging Face Whisper probe or run
python -m src.probe_models --models hf_whisper --limit 1 --force
python -m src.run_benchmark --models hf_whisper --force

# Deepgram locality-biased variant; writes results under deepgram_nova_2_biased
python -m src.run_benchmark --models deepgram --keywords --force

# External dataset manifest is auto-detected from <audio-root>\metadata.csv
python -m src.run_benchmark --audio-root audio/external/fleurs --models whisper --limit 5
python -m src.evaluate --ground-truth-csv audio/external/fleurs/metadata.csv
python -m src.failure_explorer --ground-truth-csv audio/external/fleurs/metadata.csv --top 3 --sort wer --grouped-by model

# Keep an external smoke run in its own result bundle instead of overwriting results/
python -m src.run_benchmark --audio-root audio/external/fleurs --transcripts-csv audio/external/fleurs/metadata.csv --models whisper --limit 5 --results-transcripts-csv results/external_hi/transcripts.csv --results-raw-dir results/external_hi/raw
python -m src.evaluate --ground-truth-csv audio/external/fleurs/metadata.csv --hyp-csv results/external_hi/transcripts.csv --metrics-csv results/external_hi/metrics.csv --summary-md results/external_hi/summary.md
python -m src.failure_explorer --ground-truth-csv audio/external/fleurs/metadata.csv --hyp-csv results/external_hi/transcripts.csv --metrics-csv results/external_hi/metrics.csv --output results/external_hi/failure_examples.md
python -m src.benchmark_matrix --transcripts-csv audio/external/fleurs/metadata.csv --hyp-csv results/external_hi/transcripts.csv --metrics-csv results/external_hi/metrics.csv --raw-dir results/external_hi/raw --output results/external_hi/benchmark_matrix.md
python -m src.cache_audit --hyp-csv results/external_hi/transcripts.csv --raw-dir results/external_hi/raw --output results/external_hi/cache_audit.md
python -m src.report_snippets --metrics-csv results/external_hi/metrics.csv --hyp-csv results/external_hi/transcripts.csv --ground-truth-csv audio/external/fleurs/metadata.csv --output results/external_hi/report_snippets.md

# Validate the external sample set
python -m src.validate --audio-root audio/external/fleurs --transcripts-csv audio/external/fleurs/metadata.csv --allow-empty-canonical --min-rows 1 --allow-orphans

# Rebuild the external FLEURS subset reproducibly
python -m src.download_fleurs_subset --count 20
python -m src.download_fleurs_subset --config kn_in --count 5 --output-root audio/external/fleurs_kn

# Create notebook upload bundles for Colab
python -m src.package_colab_inputs

# Build a submission zip once report/results/audio are ready
python -m src.package_submission
```

## Manual transcript-entry flow

Once the imported WAV files are under `audio/raw/`, use the transcript review helpers before you touch `audio/transcripts.csv`:

```powershell
python -m src.transcript_entry_sheet --pending-only
python -m src.language_review
python -m src.listening_queue
python -m src.transcript_packets --pending-only
python -m src.transcript_candidates
python -m src.locality_only_summary
```

What they generate:
- `results/transcript_entry_sheet.md` and `.csv` give you the full ordered worksheet with import-map metadata.
- `results/language_review.md` flags rows whose manifest language may not match what was actually spoken.
- `results/listening_queue.m3u8` lets you listen through the 30 files in benchmark order.
- `results/transcript_packets/` creates 10-row review packets so you can fill ground truth in smaller chunks.
- `results/transcript_candidates.csv` lines up the current model outputs per file so you can start from the strongest candidate instead of a blank cell.
- `results/locality_only_summary.md` gives a provisional business-metric ranking before WER is available.

Important: these files are only review aids. The source of truth is still `audio/transcripts.csv`, and that file should be edited manually after listening.

## Recording import

The current raw phone recordings live outside the repo at `C:\Users\kumar\Documents\Sound Recordings` as `Recording.m4a` plus `Recording (n).m4a`.

The checked-in mapping file is [audio/recording_import_map.csv](audio/recording_import_map.csv). It captures the current understood order:
- rows `01` to `07` map directly from the first 7 recordings
- planned `08` and `23` were backfilled later
- `Recording (30).m4a` is treated as a duplicate extra take for planned row `24`

To import them into benchmark-ready WAV files:

```powershell
python -m src.import_recordings --source-dir "C:\Users\kumar\Documents\Sound Recordings" --force
python -m src.audio_qc
python -m src.validate --allow-empty-ground-truth
python -m src.audio_inventory
```

## Generated outputs

```text
audio/recording_import_map.csv source-to-target mapping for raw phone recordings
results/raw/                 per-(model, file) cached JSON
results/transcripts.csv      flat transcript rows
results/metrics.csv          flat scored metrics
results/summary.md           report-ready markdown tables
results/failure_examples.md  report-ready worst-case rows
results/failure_summary.md   grouped failure counts and categories
results/probe_results.md     quick probe markdown table
results/recommendation.md    recommendation draft from metrics
results/benchmark_matrix.md  model x artifact coverage snapshot
results/transcript_matrix_check.md detailed transcript/metric completeness check
results/cache_audit.md       raw JSON integrity and orphan-cache audit
results/insights.md          headline findings from measured outputs
results/cost_scenarios.md    public-price monthly scenario table
results/external_dataset_index.md external dataset inventory
results/next_actions.md      repo-state-aware next command list
results/report_snippets.md   copy-ready report bullets and TL;DR draft
results/report_context.md    compact report-writing brief
results/walkthrough_notes.md result-aware slide notes
results/recording_batches.md batch-by-batch recording tracker
results/ground_truth_spotcheck.md manual transcript spot-check list
results/audio_inventory.md   recording progress snapshot
results/recording_import_report.md M4A-to-WAV import report
results/audio_qc.md          duration/sample-rate QC report for imported WAVs
results/transcript_entry_sheet.md transcript-entry worksheet
results/transcript_entry_sheet.csv transcript-entry worksheet CSV
results/language_review.md   manifest language rows that need listening review
results/listening_queue.md   ordered listening queue summary
results/listening_queue.m3u8 ordered playback playlist
results/transcript_packets/  per-batch transcript review packets
results/transcript_candidates.md per-file model transcript comparison
results/transcript_candidates.csv per-file model transcript comparison CSV
results/locality_only_summary.md provisional locality-only model ranking
results/locality_only_scores.csv per-row locality-only scoring preview
results/env_status.md        API-key and dependency readiness snapshot
results/results_index.md     bundle-level artifact inventory
results/compare_runs.md      side-by-side metrics comparison
results/report_draft.md      measured-output report draft
results/walkthrough_draft.md measured-output walkthrough draft
results/final_check.md       submission checklist output
results/colab_repo_bundle.zip repo bundle for Colab
results/audio_bundle.zip     audio bundle for Colab
results/submission_bundle.zip final packaging zip
results/submission_bundle_manifest.md packaged-file manifest
charts/                      generated report visuals
audio/external/fleurs/       20-sample Hindi stretch dataset + metadata.csv
```

## Convenience wrapper

`run.ps1` uses `.venv311\Scripts\python.exe` when available and exposes:

```text
install
validate
inventory
import-recordings
audio-qc
transcript-sheet
language-review
listening-queue
transcript-packets
transcript-candidates
locality-only
recording-batches
spotcheck-gt
env-status
validate-external
preprocess
probe
benchmark
benchmark-biased
evaluate
failure
failure-summary
charts
recommend
matrix
transcript-matrix
cache-audit
insight
cost-scenarios
external-index
next-actions
results-index
compare-runs
report-snippets
report-context
report-draft
walkthrough-notes
walkthrough-draft
package-colab
package-submission
download-fleurs
final-check
external-smoke
external-smoke-bundled
test
all
```

## Colab fallback

Use [notebooks/colab_runner.ipynb](notebooks/colab_runner.ipynb) if local Whisper or transformers installs become painful, or if CPU inference is too slow. The notebook:

- installs the project dependencies in Colab,
- lets you upload a repo bundle when the notebook is not already running inside this repo,
- lets you upload an `audio_bundle.zip` containing `audio/raw/` and `audio/transcripts.csv`,
- can generate a 2-sample smoke fixture for a quick sanity pass,
- runs `python -m src.run_benchmark --models whisper,indic_whisper`,
- zips `results/raw/`, `results/transcripts.csv`, `results/metrics.csv`, and `charts/` for download.

## Project docs

- [design_doc.md](design_doc.md) - architecture, models, metrics, pipeline
- [roadmap.md](roadmap.md) - phased task list with `[x]`, `[~]`, `[ ]`
- [system.md](system.md) - locked decisions, canonical paths, change log
- [agents.md](agents.md) - operating rules for the coding agent
- [report.md](report.md) - final write-up skeleton
- [walkthrough.md](walkthrough.md) - 10-slide talk track skeleton

## Notes

- `results/raw/{model}__{file_stem}.json` is the source of truth for each transcription.
- `--force` busts the cache.
- `src.run_benchmark`, `src.evaluate`, and `src.failure_explorer` now accept alternate output paths, which makes it safer to keep smoke runs and the final self-recorded run separate.
- `recording_setup.md` is the human checklist for choosing the quiet, noisy, and phone-call recording setups before Phase 1.
- `src.import_recordings` is the reproducible bridge from the user’s M4A phone recordings into `audio/raw/*.wav`.
- Both reference and hypothesis pass through the same `normalize()` before scoring.
- `src.evaluate` skips scoring rows that contain an API/model error so failed calls do not masquerade as real misses.
- `src.final_check` is meant to be run twice: once in non-strict mode during prep, and once in strict mode right before submission.
- `src.audio_inventory` is the fastest way to see what is still missing before the real benchmark run.
- `src.insight_finder`, `src.failure_summary`, `src.transcript_matrix_check`, and `src.next_actions` are the last-mile helpers to rerun after the real 30-file benchmark lands.
- `src.report_context`, `src.report_draft`, `src.walkthrough_notes`, and `src.walkthrough_draft` should be regenerated after the self-recorded run lands.
