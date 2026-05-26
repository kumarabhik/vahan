# Walkthrough Notes

## Slide 1 - Problem
- Benchmark the narrow business task: extracting Bangalore locality names reliably from messy spoken Hindi, Hinglish, and Kannada.

## Slide 2 - Dataset
- Current scored rows: 5.
- Conditions currently represented: external.
- Languages currently represented: hindi.

## Slide 3 - Models
- Models currently present: whisper_large_v3.

## Slide 4 - Metrics
- Keep the framing business-first: locality hit is the headline metric, with WER, latency, and cost as supporting evidence.

## Slide 5 - Headline Accuracy
- Chart: `charts/wer_by_model.png`
- Lowest current WER: `whisper_large_v3` at 0.384.

## Slide 6 - Business Metric
- Chart: `charts/locality_hit_by_model.png`
- Best current locality hit model: `whisper_large_v3` at 0.000.

## Slide 7 - Failure Analysis
- `whisper_large_v3` on `fleurs_hi_in_02.wav` (external) missed `unknown locality` with WER 1.073.
- `whisper_large_v3` on `fleurs_hi_in_01.wav` (external) missed `unknown locality` with WER 0.250.

## Slide 8 - Surprising Insight
- Only one condition is scored so far, so the surprise insight should wait for the self-recorded run.

## Slide 9 - Recommendation
- Default: `whisper_large_v3`.
- Fallback when latency matters more: `whisper_large_v3`.

## Slide 10 - Limitations and Next Step
- Current metrics are from the external smoke subset, not the self-recorded benchmark.
- Only one model is present, so recommendation language is still provisional.
- No populated locality column is available yet, so locality-difficulty claims must wait.
- Replace this draft with the self-recorded 30-file benchmark before the final walkthrough.
- Generate the companion charts with `charts/wer_by_condition.png` and `charts/latency_by_model.png`.
