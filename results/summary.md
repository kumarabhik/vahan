# Results Summary

## Per-model summary

| model               |   wer |   cer |   hit |   fuzzy_hit |   phonetic_hit |   avg_latency_ms |
|:--------------------|------:|------:|------:|------------:|---------------:|-----------------:|
| deepgram_nova_2     | 1.059 | 0.689 | 0.067 |       0.1   |          0.133 |          2897.11 |
| hf_whisper_large_v3 | 0.937 | 0.374 | 0.1   |       0.233 |          0.267 |          2432.78 |
| whisper_large_v3    | 1.043 | 0.423 | 0.067 |       0.167 |          0.367 |         76991.7  |

## Per-condition WER matrix

| condition   |   deepgram_nova_2 |   hf_whisper_large_v3 |   whisper_large_v3 |
|:------------|------------------:|----------------------:|-------------------:|
| noisy       |             0.902 |                 0.821 |              0.875 |
| phone       |             0.853 |                 0.796 |              0.883 |
| quiet       |             1.414 |                 1.156 |              1.356 |
| rushed      |             0.933 |                 0.9   |              0.9   |
| whisper     |             0.829 |                 0.857 |              0.929 |

## Top 5 hardest localities

| locality        |   avg_hit |
|:----------------|----------:|
| Banashankari    |         0 |
| Bellandur       |         0 |
| Bommanahalli    |         0 |
| Byatarayanapura |         0 |
| Doddanekundi    |         0 |

## Bottom 5 easiest localities

| locality          |   avg_hit |
|:------------------|----------:|
| Sarjapur          |     0.667 |
| BTM Layout        |     0.667 |
| Kengeri Upanagara |     0.333 |
| Jayanagar         |     0.333 |
| Electronic City   |     0.333 |

## Per-language breakdown

| language   | model               |   wer |   hit |   fuzzy_hit |   phonetic_hit |
|:-----------|:--------------------|------:|------:|------------:|---------------:|
| hindi      | deepgram_nova_2     | 1.032 | 0     |       0.125 |          0.125 |
| hindi      | hf_whisper_large_v3 | 0.894 | 0.25  |       0.5   |          0.75  |
| hindi      | whisper_large_v3    | 0.879 | 0.25  |       0.625 |          0.875 |
| hinglish   | deepgram_nova_2     | 1.099 | 0.056 |       0.056 |          0.111 |
| hinglish   | hf_whisper_large_v3 | 0.789 | 0.056 |       0.167 |          0.056 |
| hinglish   | whisper_large_v3    | 0.862 | 0     |       0     |          0.167 |
| kannada    | deepgram_nova_2     | 0.938 | 0.25  |       0.25  |          0.25  |
| kannada    | hf_whisper_large_v3 | 1.688 | 0     |       0     |          0.25  |
| kannada    | whisper_large_v3    | 2.188 | 0     |       0     |          0.25  |
