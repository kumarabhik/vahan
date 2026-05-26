# Language Review

- Manifest: `audio\transcripts.csv`
- Import map: `audio\recording_import_map.csv`
- Rows flagged for review: 4

## Current Manifest Language Counts

| language   |   rows |
|:-----------|-------:|
| hindi      |      8 |
| hinglish   |     18 |
| kannada    |      4 |

## Rows To Review

|   manifest_order | file                              | locality     | manifest_language   |   source_order | source_name        | reason                                                                                                                                                                                                          | import_notes                                                                         |
|-----------------:|:----------------------------------|:-------------|:--------------------|---------------:|:-------------------|:----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|:-------------------------------------------------------------------------------------|
|                6 | 06_jayanagar_noisy_kannada.wav    | Jayanagar    | kannada             |              6 | Recording (6).m4a  | import-map note says the spoken language may be Hinglish/Hindi | planned manifest label is Kannada, so the spoken language should be confirmed                                                                  | Speaker used Hinglish or Hindi for some planned Kannada rows; filename is preserved. |
|               10 | 10_banashankari_quiet_kannada.wav | Banashankari | kannada             |              9 | Recording (9).m4a  | import-map note says the spoken language may be Hinglish/Hindi | import-map note explicitly asks for a manifest language review | planned manifest label is Kannada, so the spoken language should be confirmed | Speaker may have used Hinglish or Hindi; update manifest language later if needed.   |
|               17 | 17_bommanahalli_quiet_kannada.wav | Bommanahalli | kannada             |             16 | Recording (16).m4a | import-map note says the spoken language may be Hinglish/Hindi | import-map note explicitly asks for a manifest language review | planned manifest label is Kannada, so the spoken language should be confirmed | Speaker may have used Hinglish or Hindi; update manifest language later if needed.   |
|               23 | 23_hesaraghatta_quiet_kannada.wav | Hesaraghatta | kannada             |             29 | Recording (29).m4a | planned manifest label is Kannada, so the spoken language should be confirmed                                                                                                                                   | Later backfill for planned row 23.                                                   |

## Review Rule

- Confirm the actual spoken language by listening, then update `audio/transcripts.csv` manually before the benchmark run.
