# Transcript Matrix Check

## Summary

| model               |   expected_files |   transcript_rows |   duplicate_transcript_rows |   error_rows |   scored_rows |   missing_transcripts |   missing_metrics |
|:--------------------|-----------------:|------------------:|----------------------------:|-------------:|--------------:|----------------------:|------------------:|
| deepgram_nova_2     |               30 |                30 |                           0 |            0 |             0 |                     0 |                30 |
| hf_whisper_large_v3 |               30 |                30 |                           0 |            0 |             0 |                     0 |                30 |
| whisper_large_v3    |               30 |                30 |                           0 |            0 |             5 |                     0 |                30 |

## Missing Rows

| model               | kind           | file                                        |
|:--------------------|:---------------|:--------------------------------------------|
| deepgram_nova_2     | missing_metric | 01_koramangala_quiet_hinglish.wav           |
| deepgram_nova_2     | missing_metric | 02_indiranagar_noisy_hinglish.wav           |
| deepgram_nova_2     | missing_metric | 03_whitefield_phone_hinglish.wav            |
| deepgram_nova_2     | missing_metric | 04_electronic-city_quiet_hindi.wav          |
| deepgram_nova_2     | missing_metric | 05_marathahalli_rushed_hinglish.wav         |
| deepgram_nova_2     | missing_metric | 06_jayanagar_noisy_kannada.wav              |
| deepgram_nova_2     | missing_metric | 07_rajajinagar_quiet_hinglish.wav           |
| deepgram_nova_2     | missing_metric | 08_hebbal_phone_hindi.wav                   |
| deepgram_nova_2     | missing_metric | 09_yelahanka_whisper_hinglish.wav           |
| deepgram_nova_2     | missing_metric | 10_banashankari_quiet_kannada.wav           |
| deepgram_nova_2     | missing_metric | 11_hsr-layout_noisy_hinglish.wav            |
| deepgram_nova_2     | missing_metric | 12_btm-layout_phone_hinglish.wav            |
| deepgram_nova_2     | missing_metric | 13_majestic_rushed_hindi.wav                |
| deepgram_nova_2     | missing_metric | 14_silk-board_noisy_hinglish.wav            |
| deepgram_nova_2     | missing_metric | 15_bellandur_quiet_hinglish.wav             |
| deepgram_nova_2     | missing_metric | 16_sarjapur_phone_hindi.wav                 |
| deepgram_nova_2     | missing_metric | 17_bommanahalli_quiet_kannada.wav           |
| deepgram_nova_2     | missing_metric | 18_kr-puram_noisy_hinglish.wav              |
| deepgram_nova_2     | missing_metric | 19_peenya_quiet_hindi.wav                   |
| deepgram_nova_2     | missing_metric | 20_yeshwanthpur_phone_hinglish.wav          |
| deepgram_nova_2     | missing_metric | 21_byatarayanapura_quiet_hinglish.wav       |
| deepgram_nova_2     | missing_metric | 22_kadugondanahalli_noisy_hindi.wav         |
| deepgram_nova_2     | missing_metric | 23_hesaraghatta_quiet_kannada.wav           |
| deepgram_nova_2     | missing_metric | 24_chikkabanavara_phone_hinglish.wav        |
| deepgram_nova_2     | missing_metric | 25_rajarajeshwarinagar_whisper_hinglish.wav |
| deepgram_nova_2     | missing_metric | 26_kothanur-dinne_noisy_hindi.wav           |
| deepgram_nova_2     | missing_metric | 27_thanisandra_rushed_hinglish.wav          |
| deepgram_nova_2     | missing_metric | 28_doddanekundi_phone_hinglish.wav          |
| deepgram_nova_2     | missing_metric | 29_kengeri-upanagara_noisy_hindi.wav        |
| deepgram_nova_2     | missing_metric | 30_thalaghattapura_quiet_hinglish.wav       |
| hf_whisper_large_v3 | missing_metric | 01_koramangala_quiet_hinglish.wav           |
| hf_whisper_large_v3 | missing_metric | 02_indiranagar_noisy_hinglish.wav           |
| hf_whisper_large_v3 | missing_metric | 03_whitefield_phone_hinglish.wav            |
| hf_whisper_large_v3 | missing_metric | 04_electronic-city_quiet_hindi.wav          |
| hf_whisper_large_v3 | missing_metric | 05_marathahalli_rushed_hinglish.wav         |
| hf_whisper_large_v3 | missing_metric | 06_jayanagar_noisy_kannada.wav              |
| hf_whisper_large_v3 | missing_metric | 07_rajajinagar_quiet_hinglish.wav           |
| hf_whisper_large_v3 | missing_metric | 08_hebbal_phone_hindi.wav                   |
| hf_whisper_large_v3 | missing_metric | 09_yelahanka_whisper_hinglish.wav           |
| hf_whisper_large_v3 | missing_metric | 10_banashankari_quiet_kannada.wav           |
| hf_whisper_large_v3 | missing_metric | 11_hsr-layout_noisy_hinglish.wav            |
| hf_whisper_large_v3 | missing_metric | 12_btm-layout_phone_hinglish.wav            |
| hf_whisper_large_v3 | missing_metric | 13_majestic_rushed_hindi.wav                |
| hf_whisper_large_v3 | missing_metric | 14_silk-board_noisy_hinglish.wav            |
| hf_whisper_large_v3 | missing_metric | 15_bellandur_quiet_hinglish.wav             |
| hf_whisper_large_v3 | missing_metric | 16_sarjapur_phone_hindi.wav                 |
| hf_whisper_large_v3 | missing_metric | 17_bommanahalli_quiet_kannada.wav           |
| hf_whisper_large_v3 | missing_metric | 18_kr-puram_noisy_hinglish.wav              |
| hf_whisper_large_v3 | missing_metric | 19_peenya_quiet_hindi.wav                   |
| hf_whisper_large_v3 | missing_metric | 20_yeshwanthpur_phone_hinglish.wav          |
| hf_whisper_large_v3 | missing_metric | 21_byatarayanapura_quiet_hinglish.wav       |
| hf_whisper_large_v3 | missing_metric | 22_kadugondanahalli_noisy_hindi.wav         |
| hf_whisper_large_v3 | missing_metric | 23_hesaraghatta_quiet_kannada.wav           |
| hf_whisper_large_v3 | missing_metric | 24_chikkabanavara_phone_hinglish.wav        |
| hf_whisper_large_v3 | missing_metric | 25_rajarajeshwarinagar_whisper_hinglish.wav |
| hf_whisper_large_v3 | missing_metric | 26_kothanur-dinne_noisy_hindi.wav           |
| hf_whisper_large_v3 | missing_metric | 27_thanisandra_rushed_hinglish.wav          |
| hf_whisper_large_v3 | missing_metric | 28_doddanekundi_phone_hinglish.wav          |
| hf_whisper_large_v3 | missing_metric | 29_kengeri-upanagara_noisy_hindi.wav        |
| hf_whisper_large_v3 | missing_metric | 30_thalaghattapura_quiet_hinglish.wav       |
| whisper_large_v3    | missing_metric | 01_koramangala_quiet_hinglish.wav           |
| whisper_large_v3    | missing_metric | 02_indiranagar_noisy_hinglish.wav           |
| whisper_large_v3    | missing_metric | 03_whitefield_phone_hinglish.wav            |
| whisper_large_v3    | missing_metric | 04_electronic-city_quiet_hindi.wav          |
| whisper_large_v3    | missing_metric | 05_marathahalli_rushed_hinglish.wav         |
| whisper_large_v3    | missing_metric | 06_jayanagar_noisy_kannada.wav              |
| whisper_large_v3    | missing_metric | 07_rajajinagar_quiet_hinglish.wav           |
| whisper_large_v3    | missing_metric | 08_hebbal_phone_hindi.wav                   |
| whisper_large_v3    | missing_metric | 09_yelahanka_whisper_hinglish.wav           |
| whisper_large_v3    | missing_metric | 10_banashankari_quiet_kannada.wav           |
| whisper_large_v3    | missing_metric | 11_hsr-layout_noisy_hinglish.wav            |
| whisper_large_v3    | missing_metric | 12_btm-layout_phone_hinglish.wav            |
| whisper_large_v3    | missing_metric | 13_majestic_rushed_hindi.wav                |
| whisper_large_v3    | missing_metric | 14_silk-board_noisy_hinglish.wav            |
| whisper_large_v3    | missing_metric | 15_bellandur_quiet_hinglish.wav             |
| whisper_large_v3    | missing_metric | 16_sarjapur_phone_hindi.wav                 |
| whisper_large_v3    | missing_metric | 17_bommanahalli_quiet_kannada.wav           |
| whisper_large_v3    | missing_metric | 18_kr-puram_noisy_hinglish.wav              |
| whisper_large_v3    | missing_metric | 19_peenya_quiet_hindi.wav                   |
| whisper_large_v3    | missing_metric | 20_yeshwanthpur_phone_hinglish.wav          |
| whisper_large_v3    | missing_metric | 21_byatarayanapura_quiet_hinglish.wav       |
| whisper_large_v3    | missing_metric | 22_kadugondanahalli_noisy_hindi.wav         |
| whisper_large_v3    | missing_metric | 23_hesaraghatta_quiet_kannada.wav           |
| whisper_large_v3    | missing_metric | 24_chikkabanavara_phone_hinglish.wav        |
| whisper_large_v3    | missing_metric | 25_rajarajeshwarinagar_whisper_hinglish.wav |
| whisper_large_v3    | missing_metric | 26_kothanur-dinne_noisy_hindi.wav           |
| whisper_large_v3    | missing_metric | 27_thanisandra_rushed_hinglish.wav          |
| whisper_large_v3    | missing_metric | 28_doddanekundi_phone_hinglish.wav          |
| whisper_large_v3    | missing_metric | 29_kengeri-upanagara_noisy_hindi.wav        |
| whisper_large_v3    | missing_metric | 30_thalaghattapura_quiet_hinglish.wav       |
