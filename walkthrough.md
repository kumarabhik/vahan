# ASR Shootout - 10 Minute Walkthrough

## Slide 1 - Problem

Blue-collar hiring calls often mention a locality only once, inside a short messy sentence. The business question is not “which ASR writes the prettiest transcript?” It is “which ASR most reliably recovers the locality so the candidate can be routed correctly?”

Talk track:
This benchmark is narrow by design. I am measuring Bangalore locality extraction under realistic Hindi, Hinglish, and Kannada speech conditions.

## Slide 2 - Dataset

- 30 self-recorded utterances
- 1 locality mention per clip
- Conditions: `quiet`, `noisy`, `phone`, `whisper`, `rushed`
- Languages in the set: Hindi, Hinglish, Kannada

Talk track:
I used a small but intentionally difficult set. The goal was not breadth. The goal was to expose where models break on locality names.

## Slide 3 - Models Actually Run

- Deepgram Nova-2
- HF Whisper large-v3
- local Whisper large-v3 via `faster-whisper`

Talk track:
IndicWhisper and Sarvam were in scope, but they did not complete the full self-recorded run before deadline, so the final recommendation is based on the three models that actually finished.

## Slide 4 - Metrics

- WER
- CER
- exact locality hit
- fuzzy hit
- phonetic hit
- latency

Talk track:
The headline metric is exact locality hit. WER matters, but a model can have an okay transcript and still miss the one entity the workflow needs.

## Slide 5 - Headline Accuracy

Chart: `charts/wer_by_model.png`

- HF Whisper large-v3: `WER 0.937`
- local Whisper large-v3: `WER 1.043`
- Deepgram Nova-2: `WER 1.059`

Talk track:
HF Whisper is the cleanest overall transcriber in this benchmark. Deepgram and local Whisper trail it on WER.

## Slide 6 - Business Metric

Chart: `charts/locality_hit_by_model.png`

- HF Whisper large-v3: `hit 0.100`
- Deepgram Nova-2: `hit 0.067`
- local Whisper large-v3: `hit 0.067`

Talk track:
The absolute numbers are low, which tells us the task is genuinely hard. But HF Whisper is still the relative winner on the metric that matters most.

## Slide 7 - Failure Analysis

- Deepgram on `Thalaghattapura`: the output degenerated into repeated filler around `railway station`.
- local Whisper on `Bommanahalli`: the output drifted into the wrong script entirely on a Kannada row.

Talk track:
The failure pattern is not random. Long localities and Kannada rows are the main stress points.

## Slide 8 - Surprising Insight

- `phone` was the easiest condition with hit `0.190`
- `quiet` was harder with hit only `0.033`

Talk track:
That was the biggest surprise. Channel quality was not the main bottleneck. Locality difficulty and language mix mattered more than narrowband audio did.

## Slide 9 - Recommendation

- Default: `hf_whisper_large_v3`
- Fallback: `deepgram_nova_2`
- Keep fuzzy and phonetic locality post-processing

Talk track:
HF Whisper wins on WER, exact hit, fuzzy hit, and latency in this completed set. Deepgram stays useful as a commercial fallback. Local CPU Whisper is too slow to justify shipping here.

## Slide 10 - Limitations and Next Step

- 30 clips only
- one-speaker heavy dataset
- Kannada slice is small but clearly hard
- IndicWhisper and Sarvam are still missing from the final measured comparison

Talk track:
If I had one next experiment, I would rerun the same 30-file set plus a few more Kannada-heavy clips on an India-specialized model. That would tell us whether the current failure mode is model choice or simply data difficulty.
