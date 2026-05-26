# Walkthrough Draft

## Slide 1 - Problem
- We are not solving generic transcription quality. We are testing whether the system can recover Bangalore locality names reliably enough for hiring operations.

## Slide 2 - Dataset
- Current scored rows: 5.
- Conditions represented right now: external.
- Languages represented right now: hindi.

## Slide 3 - Models
- Models in the current run: whisper_large_v3.

## Slide 4 - Metrics
- Lead with locality hit, then use WER, latency, and cost to explain tradeoffs.

## Slide 5 - Accuracy
- Chart: `charts\external_hi\wer_by_model.png`
- Best current WER is `whisper_large_v3` at 0.384.

## Slide 6 - Business Metric
- Chart: `charts\external_hi\locality_hit_by_model.png`
- Best current locality-hit model is `whisper_large_v3` at 0.000.

## Slide 7 - Failure Analysis
- `whisper_large_v3` on `fleurs_hi_in_02.wav` under `external` missed `unknown locality` with WER 1.073.
- `whisper_large_v3` on `fleurs_hi_in_01.wav` under `external` missed `unknown locality` with WER 0.250.

## Slide 8 - Insight
- The toughest current condition is `external`, so that should drive the next debugging pass.

## Slide 9 - Recommendation
- Ship `whisper_large_v3` as the default.
- Keep `whisper_large_v3` ready when latency matters more than absolute hit rate.

## Slide 10 - Limits and Next Step
- Current metrics are from the external smoke subset, not the self-recorded benchmark.
- Only one model is present, so recommendation language is still provisional.
- No populated locality column is available yet, so locality-difficulty claims must wait.
- Update this draft after the self-recorded 30-file run so the final talk track reflects the real benchmark.
