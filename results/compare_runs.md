# Run Comparison

- Left run: `main`
- Right run: `external_hi`

## main

| model            |   wer |   cer |   hit |   fuzzy_hit |   phonetic_hit |   avg_latency_ms |
|:-----------------|------:|------:|------:|------------:|---------------:|-----------------:|
| whisper_large_v3 | 0.384 | 0.215 |     0 |           0 |              0 |          42527.4 |

## external_hi

| model            |   wer |   cer |   hit |   fuzzy_hit |   phonetic_hit |   avg_latency_ms |
|:-----------------|------:|------:|------:|------------:|---------------:|-----------------:|
| whisper_large_v3 | 0.384 | 0.215 |     0 |           0 |              0 |          43130.2 |

## Shared Model Deltas

| model            | metric         |      left |     right |   delta_right_minus_left |
|:-----------------|:---------------|----------:|----------:|-------------------------:|
| whisper_large_v3 | wer            |     0.384 |     0.384 |                    0     |
| whisper_large_v3 | cer            |     0.215 |     0.215 |                    0     |
| whisper_large_v3 | hit            |     0     |     0     |                    0     |
| whisper_large_v3 | fuzzy_hit      |     0     |     0     |                    0     |
| whisper_large_v3 | phonetic_hit   |     0     |     0     |                    0     |
| whisper_large_v3 | avg_latency_ms | 42527.4   | 43130.2   |                  602.888 |
