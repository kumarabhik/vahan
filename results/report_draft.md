# Report Draft

This draft is generated only from measured outputs. Review it, then copy the final wording into `report.md`.

## TL;DR

On 90 scored rows, `hf_whisper_large_v3` is the current default because it leads on locality hit (0.100) with WER 0.937. `deepgram_nova_2` is the best current latency fallback at 2897.1 ms.

## 1. Headline Results

- WER chart: `charts\wer_by_model.png`
- Locality hit chart: `charts\locality_hit_by_model.png`
- Condition chart: `charts\wer_by_condition.png`
- Latency chart: `charts\latency_by_model.png`

| model               |   wer |   cer |   hit |   fuzzy_hit |   phonetic_hit |   avg_latency_ms |
|:--------------------|------:|------:|------:|------------:|---------------:|-----------------:|
| hf_whisper_large_v3 | 0.937 | 0.374 | 0.1   |       0.233 |          0.267 |          2432.78 |
| whisper_large_v3    | 1.043 | 0.423 | 0.067 |       0.167 |          0.367 |         76991.7  |
| deepgram_nova_2     | 1.059 | 0.689 | 0.067 |       0.1   |          0.133 |          2897.11 |

## 2. Condition Breakdown

| condition   |   rows |   wer |   hit |   fuzzy_hit |   phonetic_hit |   latency_ms |
|:------------|-------:|------:|------:|------------:|---------------:|-------------:|
| phone       |     21 | 0.844 | 0.19  |       0.286 |          0.333 |      21419.3 |
| noisy       |     24 | 0.866 | 0.083 |       0.208 |          0.458 |      24964.1 |
| quiet       |     30 | 1.309 | 0.033 |       0.1   |          0.1   |      38059.3 |
| whisper     |      6 | 0.871 | 0     |       0.167 |          0     |      19213.9 |
| rushed      |      9 | 0.911 | 0     |       0     |          0.222 |      18182.4 |

## 3. Language Breakdown

| language   |   rows |   wer |   hit |
|:-----------|-------:|------:|------:|
| hindi      |     24 | 0.935 | 0.167 |
| hinglish   |     54 | 0.917 | 0.037 |
| kannada    |     12 | 1.604 | 0.083 |

## 4. Failure Examples

| model               | file                                  | condition   | locality        | ref                                                        | hyp                                                                                                                                                               |     wer |
|:--------------------|:--------------------------------------|:------------|:----------------|:-----------------------------------------------------------|:------------------------------------------------------------------------------------------------------------------------------------------------------------------|--------:|
| deepgram_nova_2     | 30_thalaghattapura_quiet_hinglish.wav | quiet       | Thalaghattapura | Thalaghattapura Thalaghattapura railway station khul gya h | हला हला हला हला हला हला हला हला हला हला हला हला हला हला हला हला हला हला हला हला हला हला हला हला हला हला हला हला हला हला हला हला हला हला railway station हला हला ह | 5.28571 |
| whisper_large_v3    | 17_bommanahalli_quiet_kannada.wav     | quiet       | Bommanahalli    | Naanu Bommanahalli alli iddini.                            | වන් මින්නයෙන් අපි එය කුඩින් අවශ්‍ය හැටින් අපි ස්යලින්.                                                                                                            | 4.75    |
| hf_whisper_large_v3 | 17_bommanahalli_quiet_kannada.wav     | quiet       | Bommanahalli    | Naanu Bommanahalli alli iddini.                            | නැන් මොම්තින් අලු අලු නැටින්                                                                                                                                      | 2.75    |

## 5. Recommendation

- Default model: `hf_whisper_large_v3`.
- Fallback model: `deepgram_nova_2`.
- Keep the locality-specific post-processing layer because hit-oriented metrics are the business target.

## 6. Hardest Localities

| locality        |   hit |
|:----------------|------:|
| Banashankari    |     0 |
| Bellandur       |     0 |
| Bommanahalli    |     0 |
| Byatarayanapura |     0 |
| Doddanekundi    |     0 |

## 7. Caveats

- None
- Copy pricing separately from `report.md`; this draft only injects measured benchmark numbers.
