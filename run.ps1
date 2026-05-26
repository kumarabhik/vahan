# Convenience wrapper for the common pipeline steps.
# Examples:
#   .\run.ps1 install
#   .\run.ps1 validate
#   .\run.ps1 inventory
#   .\run.ps1 import-recordings --source-dir "C:\Users\kumar\Documents\Sound Recordings" --force
#   .\run.ps1 audio-qc
#   .\run.ps1 transcript-sheet
#   .\run.ps1 language-review
#   .\run.ps1 listening-queue
#   .\run.ps1 transcript-packets
#   .\run.ps1 transcript-candidates
#   .\run.ps1 locality-only
#   .\run.ps1 recording-batches
#   .\run.ps1 spotcheck-gt
#   .\run.ps1 env-status
#   .\run.ps1 probe
#   .\run.ps1 benchmark
#   .\run.ps1 benchmark-biased
#   .\run.ps1 evaluate
#   .\run.ps1 failure
#   .\run.ps1 failure-summary
#   .\run.ps1 charts
#   .\run.ps1 recommend
#   .\run.ps1 matrix
#   .\run.ps1 transcript-matrix
#   .\run.ps1 cache-audit
#   .\run.ps1 insight
#   .\run.ps1 cost-scenarios
#   .\run.ps1 external-index
#   .\run.ps1 next-actions
#   .\run.ps1 results-index
#   .\run.ps1 compare-runs --left-metrics-csv results\metrics.csv --right-metrics-csv results\external_hi\metrics.csv
#   .\run.ps1 report-snippets
#   .\run.ps1 report-context
#   .\run.ps1 report-draft
#   .\run.ps1 walkthrough-notes
#   .\run.ps1 walkthrough-draft
#   .\run.ps1 package-colab
#   .\run.ps1 package-submission
#   .\run.ps1 download-fleurs
#   .\run.ps1 final-check
#   .\run.ps1 external-smoke

param(
    [string]$cmd = "help",
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$extraArgs
)

$python = Join-Path $PSScriptRoot ".venv311\Scripts\python.exe"
if (-not (Test-Path $python)) {
    $python = "python"
}

switch ($cmd) {
    "install" {
        & $python -m pip install -r requirements.txt
    }
    "validate" {
        & $python -m src.validate --allow-empty-ground-truth
    }
    "inventory" {
        & $python -m src.audio_inventory
    }
    "import-recordings" {
        & $python -m src.import_recordings @extraArgs
    }
    "audio-qc" {
        & $python -m src.audio_qc @extraArgs
    }
    "transcript-sheet" {
        & $python -m src.transcript_entry_sheet @extraArgs
    }
    "language-review" {
        & $python -m src.language_review @extraArgs
    }
    "listening-queue" {
        & $python -m src.listening_queue @extraArgs
    }
    "transcript-packets" {
        & $python -m src.transcript_packets @extraArgs
    }
    "transcript-candidates" {
        & $python -m src.transcript_candidates @extraArgs
    }
    "locality-only" {
        & $python -m src.locality_only_summary @extraArgs
    }
    "recording-batches" {
        & $python -m src.recording_batches @extraArgs
    }
    "spotcheck-gt" {
        & $python -m src.ground_truth_spotcheck @extraArgs
    }
    "env-status" {
        & $python -m src.env_status
    }
    "validate-external" {
        & $python -m src.validate --audio-root audio/external/fleurs --transcripts-csv audio/external/fleurs/metadata.csv --allow-empty-canonical --min-rows 1 --allow-orphans
    }
    "preprocess" {
        & $python -m src.preprocess
    }
    "probe" {
        & $python -m src.probe_models --models deepgram,whisper,sarvam --limit 3
    }
    "benchmark" {
        & $python -m src.run_benchmark --models deepgram,whisper,indic_whisper,sarvam
    }
    "benchmark-biased" {
        & $python -m src.run_benchmark --models deepgram --keywords
    }
    "evaluate" {
        & $python -m src.evaluate
    }
    "failure" {
        & $python -m src.failure_explorer --top 5 --sort wer --grouped-by model
    }
    "failure-summary" {
        & $python -m src.failure_summary @extraArgs
    }
    "charts" {
        & $python -m src.make_charts
    }
    "recommend" {
        & $python -m src.recommend
    }
    "matrix" {
        & $python -m src.benchmark_matrix
    }
    "transcript-matrix" {
        & $python -m src.transcript_matrix_check @extraArgs
    }
    "cache-audit" {
        & $python -m src.cache_audit
    }
    "insight" {
        & $python -m src.insight_finder @extraArgs
    }
    "cost-scenarios" {
        & $python -m src.cost_scenarios @extraArgs
    }
    "external-index" {
        & $python -m src.external_dataset_index @extraArgs
    }
    "next-actions" {
        & $python -m src.next_actions @extraArgs
    }
    "results-index" {
        & $python -m src.results_index @extraArgs
    }
    "compare-runs" {
        & $python -m src.compare_runs @extraArgs
    }
    "report-snippets" {
        & $python -m src.report_snippets
    }
    "report-context" {
        & $python -m src.report_context
    }
    "report-draft" {
        & $python -m src.report_draft @extraArgs
    }
    "walkthrough-notes" {
        & $python -m src.walkthrough_notes
    }
    "walkthrough-draft" {
        & $python -m src.walkthrough_draft @extraArgs
    }
    "package-colab" {
        & $python -m src.package_colab_inputs
    }
    "package-submission" {
        & $python -m src.package_submission @extraArgs
    }
    "download-fleurs" {
        & $python -m src.download_fleurs_subset
    }
    "final-check" {
        & $python -m src.final_check
    }
    "external-smoke" {
        & $python -m src.run_benchmark --audio-root audio/external/fleurs --models whisper --limit 5 --force
        if ($?) { & $python -m src.evaluate --ground-truth-csv audio/external/fleurs/metadata.csv }
        if ($?) { & $python -m src.failure_explorer --ground-truth-csv audio/external/fleurs/metadata.csv --top 3 --sort wer --grouped-by model }
        if ($?) { & $python -m src.make_charts }
    }
    "external-smoke-bundled" {
        & $python -m src.run_benchmark --audio-root audio/external/fleurs --transcripts-csv audio/external/fleurs/metadata.csv --models whisper --limit 5 --force --results-transcripts-csv results/external_hi/transcripts.csv --results-raw-dir results/external_hi/raw
        if ($?) { & $python -m src.evaluate --ground-truth-csv audio/external/fleurs/metadata.csv --hyp-csv results/external_hi/transcripts.csv --metrics-csv results/external_hi/metrics.csv --summary-md results/external_hi/summary.md }
        if ($?) { & $python -m src.failure_explorer --ground-truth-csv audio/external/fleurs/metadata.csv --hyp-csv results/external_hi/transcripts.csv --metrics-csv results/external_hi/metrics.csv --output results/external_hi/failure_examples.md --top 3 --sort wer --grouped-by model }
        if ($?) { & $python -m src.failure_summary --ground-truth-csv audio/external/fleurs/metadata.csv --hyp-csv results/external_hi/transcripts.csv --metrics-csv results/external_hi/metrics.csv --output results/external_hi/failure_summary.md }
        if ($?) { & $python -m src.make_charts --metrics-csv results/external_hi/metrics.csv --charts-dir charts/external_hi }
        if ($?) { & $python -m src.benchmark_matrix --transcripts-csv audio/external/fleurs/metadata.csv --hyp-csv results/external_hi/transcripts.csv --metrics-csv results/external_hi/metrics.csv --raw-dir results/external_hi/raw --output results/external_hi/benchmark_matrix.md }
        if ($?) { & $python -m src.transcript_matrix_check --transcripts-csv audio/external/fleurs/metadata.csv --hyp-csv results/external_hi/transcripts.csv --metrics-csv results/external_hi/metrics.csv --models whisper_large_v3 --output results/external_hi/transcript_matrix_check.md }
        if ($?) { & $python -m src.cache_audit --hyp-csv results/external_hi/transcripts.csv --raw-dir results/external_hi/raw --output results/external_hi/cache_audit.md }
        if ($?) { & $python -m src.insight_finder --metrics-csv results/external_hi/metrics.csv --output results/external_hi/insights.md }
        if ($?) { & $python -m src.report_snippets --metrics-csv results/external_hi/metrics.csv --hyp-csv results/external_hi/transcripts.csv --ground-truth-csv audio/external/fleurs/metadata.csv --output results/external_hi/report_snippets.md }
    }
    "test" {
        & $python -m pytest tests -v
    }
    "all" {
        & $python -m src.run_benchmark --models deepgram,whisper,indic_whisper,sarvam
        if ($?) { & $python -m src.evaluate }
        if ($?) { & $python -m src.failure_explorer --top 5 --sort wer --grouped-by model }
        if ($?) { & $python -m src.make_charts }
        if ($?) { & $python -m src.recommend }
        if ($?) { & $python -m src.benchmark_matrix }
        if ($?) { & $python -m src.transcript_matrix_check }
        if ($?) { & $python -m src.cache_audit }
        if ($?) { & $python -m src.failure_summary }
        if ($?) { & $python -m src.insight_finder }
        if ($?) { & $python -m src.cost_scenarios }
        if ($?) { & $python -m src.external_dataset_index }
        if ($?) { & $python -m src.next_actions }
        if ($?) { & $python -m src.report_snippets }
        if ($?) { & $python -m src.final_check }
    }
    default {
        Write-Host "Usage: .\run.ps1 {install|validate|inventory|import-recordings|audio-qc|transcript-sheet|language-review|listening-queue|transcript-packets|transcript-candidates|locality-only|recording-batches|spotcheck-gt|env-status|validate-external|preprocess|probe|benchmark|benchmark-biased|evaluate|failure|failure-summary|charts|recommend|matrix|transcript-matrix|cache-audit|insight|cost-scenarios|external-index|next-actions|results-index|compare-runs|report-snippets|report-context|report-draft|walkthrough-notes|walkthrough-draft|package-colab|package-submission|download-fleurs|final-check|external-smoke|external-smoke-bundled|test|all}"
    }
}
