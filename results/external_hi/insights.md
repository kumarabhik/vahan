# Benchmark Insights

- Source metrics: `results\external_hi\metrics.csv`
- Scored rows: 5
- Models present: whisper_large_v3

## Headline Bullets

- Current default recommendation is `whisper_large_v3` because it leads on locality hit (0.000) with WER 0.384.
- Fastest acceptable fallback is `whisper_large_v3` at 43130.2 ms.
- Best raw WER is `whisper_large_v3` at 0.384.
- Lowest latency is `whisper_large_v3` at 43130.2 ms.

## Per-model Summary

| model            |   wer |   cer |   hit |   fuzzy_hit |   phonetic_hit |   avg_latency_ms |
|:-----------------|------:|------:|------:|------------:|---------------:|-----------------:|
| whisper_large_v3 | 0.384 | 0.215 |     0 |           0 |              0 |          43130.2 |

## Condition Ranking

| condition   |   rows |   wer |   hit |   latency_ms |
|:------------|-------:|------:|------:|-------------:|
| external    |      5 | 0.384 |     0 |      43130.2 |

- Easiest current condition: `external` with hit 0.000.
- Hardest current condition: `external` with hit 0.000.

## Language Ranking

| language   |   rows |   wer |   hit |   latency_ms |
|:-----------|-------:|------:|------:|-------------:|
| hindi      |      5 | 0.384 |     0 |      43130.2 |

## Hardest Localities

- No populated locality labels are available yet.
