# Recommendation Draft

## Evidence Table

| model               |   wer |   cer |   hit |   fuzzy_hit |   phonetic_hit |   avg_latency_ms |
|:--------------------|------:|------:|------:|------------:|---------------:|-----------------:|
| deepgram_nova_2     | 1.059 | 0.689 | 0.067 |       0.1   |          0.133 |          2897.11 |
| hf_whisper_large_v3 | 0.937 | 0.374 | 0.1   |       0.233 |          0.267 |          2432.78 |
| whisper_large_v3    | 1.043 | 0.423 | 0.067 |       0.167 |          0.367 |         76991.7  |

## Recommendation

- Default model: `hf_whisper_large_v3` because it leads on hit-oriented accuracy metrics.
- Fallback model: `deepgram_nova_2` because it is the fastest acceptable option when latency matters more than absolute accuracy.
- Keep the locality post-processing layer: exact hit, fuzzy hit, and phonetic hit are already implemented and should remain part of the production extraction step.
- Revisit the choice if phone-condition or whisper-condition behavior contradicts the overall winner once the self-recorded 30-file benchmark is complete.
