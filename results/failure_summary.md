# Failure Summary

## Overall

| category      |   rows |   misses |   avg_wer |   avg_hit |   avg_fuzzy_hit |   avg_phonetic_hit |
|:--------------|-------:|---------:|----------:|----------:|----------------:|-------------------:|
| noisy         |     24 |       22 |     0.866 |     0.083 |           0.208 |              0.458 |
| hard-locality |     21 |       20 |     1.523 |     0.048 |           0.048 |              0.048 |
| phone         |     21 |       17 |     0.844 |     0.19  |           0.286 |              0.333 |
| code-switch   |     12 |       12 |     0.831 |     0     |           0     |              0     |
| whisper       |      6 |        6 |     0.871 |     0     |           0.167 |              0     |
| accent        |      4 |        4 |     0.875 |     0     |           0.5   |              1     |
| other         |      2 |        2 |     1     |     0     |           0     |              0     |

## By Model and Category

| model               | category      |   rows |   misses |   avg_wer |   avg_hit |   avg_fuzzy_hit |   avg_phonetic_hit |
|:--------------------|:--------------|-------:|---------:|----------:|----------:|----------------:|-------------------:|
| whisper_large_v3    | noisy         |      8 |        8 |     0.875 |     0     |           0.125 |              0.625 |
| deepgram_nova_2     | hard-locality |      7 |        7 |     1.584 |     0     |           0     |              0     |
| hf_whisper_large_v3 | hard-locality |      7 |        7 |     1.36  |     0     |           0     |              0     |
| deepgram_nova_2     | noisy         |      8 |        7 |     0.902 |     0.125 |           0.25  |              0.375 |
| hf_whisper_large_v3 | noisy         |      8 |        7 |     0.821 |     0.125 |           0.25  |              0.375 |
| whisper_large_v3    | hard-locality |      7 |        6 |     1.626 |     0.143 |           0.143 |              0.143 |
| whisper_large_v3    | phone         |      7 |        6 |     0.883 |     0.143 |           0.286 |              0.429 |
| deepgram_nova_2     | phone         |      7 |        6 |     0.853 |     0.143 |           0.143 |              0.143 |
| hf_whisper_large_v3 | phone         |      7 |        5 |     0.796 |     0.286 |           0.429 |              0.429 |
| deepgram_nova_2     | code-switch   |      4 |        4 |     0.964 |     0     |           0     |              0     |
| whisper_large_v3    | code-switch   |      4 |        4 |     0.783 |     0     |           0     |              0     |
| hf_whisper_large_v3 | code-switch   |      4 |        4 |     0.747 |     0     |           0     |              0     |
| deepgram_nova_2     | other         |      2 |        2 |     1     |     0     |           0     |              0     |
| whisper_large_v3    | whisper       |      2 |        2 |     0.929 |     0     |           0     |              0     |
| hf_whisper_large_v3 | accent        |      2 |        2 |     0.875 |     0     |           0.5   |              1     |
| whisper_large_v3    | accent        |      2 |        2 |     0.875 |     0     |           0.5   |              1     |
| hf_whisper_large_v3 | whisper       |      2 |        2 |     0.857 |     0     |           0.5   |              0     |
| deepgram_nova_2     | whisper       |      2 |        2 |     0.829 |     0     |           0     |              0     |

## By Condition and Category

| condition   | category      |   rows |   misses |   avg_wer |   avg_hit |   avg_fuzzy_hit |   avg_phonetic_hit |
|:------------|:--------------|-------:|---------:|----------:|----------:|----------------:|-------------------:|
| noisy       | noisy         |     24 |       22 |     0.866 |     0.083 |           0.208 |              0.458 |
| quiet       | hard-locality |     18 |       17 |     1.599 |     0.056 |           0.056 |              0.056 |
| phone       | phone         |     21 |       17 |     0.844 |     0.19  |           0.286 |              0.333 |
| quiet       | code-switch   |      9 |        9 |     0.831 |     0     |           0     |              0     |
| whisper     | whisper       |      6 |        6 |     0.871 |     0     |           0.167 |              0     |
| rushed      | hard-locality |      3 |        3 |     1.067 |     0     |           0     |              0     |
| rushed      | code-switch   |      3 |        3 |     0.833 |     0     |           0     |              0     |
| quiet       | accent        |      2 |        2 |     1     |     0     |           1     |              1     |
| rushed      | accent        |      2 |        2 |     0.75  |     0     |           0     |              1     |
| quiet       | other         |      1 |        1 |     1     |     0     |           0     |              0     |
| rushed      | other         |      1 |        1 |     1     |     0     |           0     |              0     |
