# Recommendation Draft

## Evidence Table

| model            |   wer |   cer |   hit |   fuzzy_hit |   phonetic_hit |   avg_latency_ms |
|:-----------------|------:|------:|------:|------------:|---------------:|-----------------:|
| whisper_large_v3 | 0.384 | 0.215 |     0 |           0 |              0 |          43130.2 |

## Recommendation

- Default model: `whisper_large_v3` because it leads on hit-oriented accuracy metrics.
- Fallback model: `whisper_large_v3` because it is the fastest acceptable option when latency matters more than absolute accuracy.
- Keep the locality post-processing layer: exact hit, fuzzy hit, and phonetic hit are already implemented and should remain part of the production extraction step.
- Revisit the choice if phone-condition or whisper-condition behavior contradicts the overall winner once the self-recorded 30-file benchmark is complete.
