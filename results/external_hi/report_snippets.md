# Report Snippets

## TL;DR candidate

`whisper_large_v3` is the current default pick because it leads on locality hit-oriented accuracy while `whisper_large_v3` remains the fallback when lower latency matters more than best-case accuracy.

## Headline result bullets

- Current best model: `whisper_large_v3` with hit 0.000 and WER 0.384.
- Fastest acceptable fallback: `whisper_large_v3` at 43130.2 ms average latency.
- Models scored so far: whisper_large_v3.

## Failure analysis bullets

- `whisper_large_v3` on `fleurs_hi_in_02.wav` (external) missed `unknown locality` with WER 1.073.
- `whisper_large_v3` on `fleurs_hi_in_01.wav` (external) missed `unknown locality` with WER 0.250.
- `whisper_large_v3` on `fleurs_hi_in_05.wav` (external) missed `unknown locality` with WER 0.222.

## Recommendation paragraph candidate

We would ship `whisper_large_v3` as the default recognition path today, keep the existing exact-plus-fuzzy-plus-phonetic locality post-processing layer, and reserve `whisper_large_v3` for tighter latency budgets or weaker hardware environments.

## Caveats

- Current metrics are from the external smoke subset, not the self-recorded benchmark.
- Only one model is present, so recommendation language is still provisional.
- No populated locality column is available yet, so locality-difficulty claims must wait.
