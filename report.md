# ASR Shootout - Findings and Recommendation

> Author: Kumar Avi  
> Date: May 26, 2026

## TL;DR

On a self-recorded set of 30 Bangalore-locality utterances scored across `90` `(model, file)` pairs, `hf_whisper_large_v3` is the strongest default. It delivered the best WER (`0.937`), the best exact locality hit rate (`0.100`), the best fuzzy hit rate (`0.233`), and the lowest average latency (`2432.78 ms`) among the completed models. `deepgram_nova_2` is the best fallback when we want a commercial API with predictable latency, while local `whisper_large_v3` is too slow to justify its modest phonetic-recovery advantage.

## 1. Approach

**Eval set**: 30 self-recorded utterances. Each clip names one Bangalore locality inside a short Hindi, Hinglish, or Kannada sentence. The set spans `quiet`, `noisy`, `phone`, `whisper`, and `rushed` conditions.

**Models completed on the main set**:
- Deepgram Nova-2
- Whisper large-v3 via hosted Hugging Face inference
- Whisper large-v3 via local `faster-whisper`

**Models not completed in time**:
- IndicWhisper / IndicConformer
- Sarvam Saaras v3

**Metrics**:
- WER and CER
- exact locality hit, fuzzy hit, phonetic hit
- latency
- public price context

Both reference and hypothesis pass through the same normalization pipeline before scoring.

## 2. Headline Results

See `charts/wer_by_model.png`, `charts/locality_hit_by_model.png`, `charts/wer_by_condition.png`, and `charts/locality_difficulty.png`.

| Model | WER | CER | Hit | Fuzzy Hit | Phonetic Hit | Avg Latency |
|---|---:|---:|---:|---:|---:|---:|
| HF Whisper large-v3 | 0.937 | 0.374 | 0.100 | 0.233 | 0.267 | 2432.78 ms |
| Whisper large-v3 local | 1.043 | 0.423 | 0.067 | 0.167 | 0.367 | 76991.75 ms |
| Deepgram Nova-2 | 1.059 | 0.689 | 0.067 | 0.100 | 0.133 | 2897.11 ms |

Three things matter from this table:
- `hf_whisper_large_v3` wins every primary metric that matters for shipping, including exact locality hit.
- Local `whisper_large_v3` gets some phonetic near-misses back, but its average latency is about `77` seconds per file, which makes it impractical for this workflow.
- Deepgram stays close on latency, but its exact-hit performance is weaker and it had several catastrophic misses on long localities.

Condition breakdown from `results/summary.md`:
- `phone` was the easiest condition overall with average hit `0.190`.
- `quiet` was unexpectedly harder than `phone`, with average hit only `0.033`.
- `rushed` and `whisper` both collapsed to `0.000` exact hit across the completed models.

## 3. Failure Analysis

### Example A - Long locality collapse

| Model | Ref | Hyp |
|---|---|---|
| Deepgram Nova-2 | `Thalaghattapura Thalaghattapura railway station khul gya h` | repetitive `हला ... railway station ...` |

Observation: Deepgram did not just miss the locality span here; it lost the utterance structure almost entirely. Long phonetically dense localities remain the clearest risk area.

### Example B - Kannada row breakdown

| Model | Ref | Hyp |
|---|---|---|
| Whisper large-v3 local | `Naanu Bommanahalli alli iddini.` | Sinhala-script garbage |
| HF Whisper large-v3 | `Naanu Bommanahalli alli iddini.` | another non-matching Sinhala-like output |

Observation: the Whisper-family models were much better on Hindi and Hinglish than on the small Kannada slice. This is the strongest argument for a follow-up India-specialized comparison before any Kannada-heavy deployment.

### Example C - Surprise insight

The non-obvious result is that `phone` was easier than `quiet`. That suggests the benchmark is being driven more by locality inventory difficulty and language mix than by channel quality alone. In other words, long names such as `Thalaghattapura`, `Bommanahalli`, and `Doddanekundi` are hurting the models more than narrowband audio is.

## 4. Beyond Accuracy

**Latency**

| Model | Avg Latency | Notes |
|---|---:|---|
| HF Whisper large-v3 | 2432.78 ms | Best measured latency in the completed set |
| Deepgram Nova-2 | 2897.11 ms | Commercial API fallback, close to HF Whisper |
| Whisper large-v3 local | 76991.75 ms | Too slow for practical use on CPU |

The practical takeaway is simple: local large-v3 is not worth shipping here without much faster hardware. The hosted HF path already beats it on WER and exact locality hit while running dramatically faster.

**Public pricing** (checked on May 25, 2026 from the provider pricing pages below):

| Provider / Model | Public price | Approx. hourly cost | Notes |
|---|---|---:|---|
| Deepgram Nova-3 multilingual | $0.0092 / min | $0.552 / hr | Public pay-as-you-go pre-recorded multilingual price. |
| Sarvam Speech to Text | Rs 30 / hr | Rs 30 / hr | Public speech-to-text rate from the Sarvam pricing docs. |
| Google Cloud Speech-to-Text V2 Standard | $0.016 / min | $0.96 / hr | Standard recognition public list price from the V2 pricing table. |
| AssemblyAI Universal-2 | $0.15 / hr | $0.15 / hr | Public pre-recorded STT list price. |
| OpenAI whisper-1 | $0.006 / min | $0.36 / hr | API-hosted Whisper baseline for context. |

Illustrative scale assumption:
- 100 audio-hours per day = about 3,000 audio-hours per 30-day month.
- At that scale, AssemblyAI Universal-2 is about $450 / month versus about $1,656 / month for Deepgram Nova-3 multilingual.
- At the same workload, Google Speech-to-Text V2 Standard is about $2,880 / month.
- At Sarvam's posted rate, the same workload is Rs 90,000 / month.

Sources:
- [1] https://deepgram.com/pricing
- [2] https://docs.sarvam.ai/api-reference-docs/pricing
- [3] https://cloud.google.com/speech-to-text/pricing
- [4] https://www.assemblyai.com/pricing/
- [5] https://developers.openai.com/api/docs/models/whisper-1

## 5. Recommendation

- Ship `hf_whisper_large_v3` as the default model for this locality-extraction task.
- Keep `deepgram_nova_2` as the fallback when you want a simpler commercial API path and can accept slightly lower exact-hit performance.
- Keep the existing post-processing stack: exact hit, fuzzy hit, and phonetic hit all matter because the raw exact-hit numbers are low for every model.
- Do not ship local `whisper_large_v3` on CPU for this workflow. Its latency penalty is too large for the level of accuracy it delivers.
- If the production mix is Kannada-heavy, rerun the benchmark with an India-specialized model before locking the architecture.

## 6. Limitations

- The dataset is only 30 utterances and is still one-speaker heavy.
- Only three models completed the full self-recorded run before the deadline.
- Phone realism is limited by the recording setup.
- The exact-hit numbers are low across all models, so the recommendation is a relative winner, not proof of production readiness.
- Kannada behavior is under-tested and currently looks fragile.
