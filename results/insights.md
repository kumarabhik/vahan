# Benchmark Insights

- Source metrics: `results\metrics.csv`
- Scored rows: 90
- Models present: deepgram_nova_2, hf_whisper_large_v3, whisper_large_v3

## Headline Bullets

- Current default recommendation is `hf_whisper_large_v3` because it leads on locality hit (0.100) with WER 0.937.
- Fastest acceptable fallback is `deepgram_nova_2` at 2897.1 ms.
- Best raw WER is `hf_whisper_large_v3` at 0.937.
- Lowest latency is `hf_whisper_large_v3` at 2432.8 ms.

## Per-model Summary

| model               |   wer |   cer |   hit |   fuzzy_hit |   phonetic_hit |   avg_latency_ms |
|:--------------------|------:|------:|------:|------------:|---------------:|-----------------:|
| deepgram_nova_2     | 1.059 | 0.689 | 0.067 |       0.1   |          0.133 |          2897.11 |
| hf_whisper_large_v3 | 0.937 | 0.374 | 0.1   |       0.233 |          0.267 |          2432.78 |
| whisper_large_v3    | 1.043 | 0.423 | 0.067 |       0.167 |          0.367 |         76991.7  |

## Condition Ranking

| condition   |   rows |   wer |   hit |   latency_ms |
|:------------|-------:|------:|------:|-------------:|
| phone       |     21 | 0.844 | 0.19  |      21419.3 |
| noisy       |     24 | 0.866 | 0.083 |      24964.1 |
| quiet       |     30 | 1.309 | 0.033 |      38059.3 |
| rushed      |      9 | 0.911 | 0     |      18182.4 |
| whisper     |      6 | 0.871 | 0     |      19213.9 |

- Easiest current condition: `phone` with hit 0.190.
- Hardest current condition: `rushed` with hit 0.000.

## Language Ranking

| language   |   rows |   wer |   hit |   latency_ms |
|:-----------|-------:|------:|------:|-------------:|
| hindi      |     24 | 0.935 | 0.167 |      22107   |
| kannada    |     12 | 1.604 | 0.083 |      62675.6 |
| hinglish   |     54 | 0.917 | 0.037 |      21981   |

## Hardest Localities

| locality        |   rows |   wer |   hit |   latency_ms |
|:----------------|-------:|------:|------:|-------------:|
| Banashankari    |      3 | 1.667 |     0 |      12919.4 |
| Bellandur       |      3 | 0.714 |     0 |      13650.1 |
| Bommanahalli    |      3 | 2.833 |     0 |     184604   |
| Byatarayanapura |      3 | 0.81  |     0 |      30553.2 |
| Doddanekundi    |      3 | 0.792 |     0 |      25669.4 |
