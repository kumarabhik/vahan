# Walkthrough Draft

## Slide 1 - Problem
- We are not solving generic transcription quality. We are testing whether the system can recover Bangalore locality names reliably enough for hiring operations.

## Slide 2 - Dataset
- Current scored rows: 90.
- Conditions represented right now: noisy, phone, quiet, rushed, whisper.
- Languages represented right now: hindi, hinglish, kannada.

## Slide 3 - Models
- Models in the current run: hf_whisper_large_v3, whisper_large_v3, deepgram_nova_2.

## Slide 4 - Metrics
- Lead with locality hit, then use WER, latency, and cost to explain tradeoffs.

## Slide 5 - Accuracy
- Chart: `charts\wer_by_model.png`
- Best current WER is `hf_whisper_large_v3` at 0.937.

## Slide 6 - Business Metric
- Chart: `charts\locality_hit_by_model.png`
- Best current locality-hit model is `hf_whisper_large_v3` at 0.100.

## Slide 7 - Failure Analysis
- `deepgram_nova_2` on `30_thalaghattapura_quiet_hinglish.wav` under `quiet` missed `Thalaghattapura` with WER 5.286.
- `whisper_large_v3` on `17_bommanahalli_quiet_kannada.wav` under `quiet` missed `Bommanahalli` with WER 4.750.

## Slide 8 - Insight
- The hardest locality in the current run is `Banashankari` with average hit 0.000.

## Slide 9 - Recommendation
- Ship `hf_whisper_large_v3` as the default.
- Keep `deepgram_nova_2` ready when latency matters more than absolute hit rate.

## Slide 10 - Limits and Next Step
- No special caveats beyond the measured sample.
- Update this draft after the self-recorded 30-file run so the final talk track reflects the real benchmark.
