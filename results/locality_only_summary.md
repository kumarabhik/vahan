# Locality-Only Summary

This is a provisional analysis using only `ground_truth_locality_canonical`.
WER, CER, and transcript-level failure analysis still require manual confirmation of `ground_truth_transcript` in `audio/transcripts.csv`.

## Provisional recommendation

- Default model: `hf_whisper_large_v3` (exact_hit=0.100, fuzzy_hit=0.233, avg_latency_ms=2432.8).
- Fallback model: `deepgram_nova_2` (exact_hit=0.067, avg_latency_ms=2897.1).

## Per-model summary

| model               |   rows |   usable_rows |   error_rows |   exact_hit |   fuzzy_hit |   phonetic_hit |   avg_latency_ms |
|:--------------------|-------:|--------------:|-------------:|------------:|------------:|---------------:|-----------------:|
| hf_whisper_large_v3 |     30 |            30 |            0 |       0.1   |       0.233 |          0.267 |          2432.78 |
| whisper_large_v3    |     30 |            30 |            0 |       0.067 |       0.167 |          0.367 |         76991.7  |
| deepgram_nova_2     |     30 |            30 |            0 |       0.067 |       0.1   |          0.133 |          2897.11 |

## Per-condition summary

| condition   | model               |   rows |   exact_hit |   fuzzy_hit |   phonetic_hit |
|:------------|:--------------------|-------:|------------:|------------:|---------------:|
| noisy       | deepgram_nova_2     |      8 |       0.125 |       0.25  |          0.375 |
| noisy       | hf_whisper_large_v3 |      8 |       0.125 |       0.25  |          0.375 |
| noisy       | whisper_large_v3    |      8 |       0     |       0.125 |          0.625 |
| phone       | hf_whisper_large_v3 |      7 |       0.286 |       0.429 |          0.429 |
| phone       | deepgram_nova_2     |      7 |       0.143 |       0.143 |          0.143 |
| phone       | whisper_large_v3    |      7 |       0.143 |       0.286 |          0.429 |
| quiet       | whisper_large_v3    |     10 |       0.1   |       0.2   |          0.2   |
| quiet       | deepgram_nova_2     |     10 |       0     |       0     |          0     |
| quiet       | hf_whisper_large_v3 |     10 |       0     |       0.1   |          0.1   |
| rushed      | deepgram_nova_2     |      3 |       0     |       0     |          0     |
| rushed      | hf_whisper_large_v3 |      3 |       0     |       0     |          0.333 |
| rushed      | whisper_large_v3    |      3 |       0     |       0     |          0.333 |
| whisper     | deepgram_nova_2     |      2 |       0     |       0     |          0     |
| whisper     | hf_whisper_large_v3 |      2 |       0     |       0.5   |          0     |
| whisper     | whisper_large_v3    |      2 |       0     |       0     |          0     |

## Hardest localities so far

| locality        |   hit |
|:----------------|------:|
| Banashankari    |     0 |
| Bellandur       |     0 |
| Bommanahalli    |     0 |
| Byatarayanapura |     0 |
| Doddanekundi    |     0 |

## Notes

- Total transcript rows merged: 90
- Usable rows without model/API errors: 90
- Treat this as the business-metric preview, not the final report table.
