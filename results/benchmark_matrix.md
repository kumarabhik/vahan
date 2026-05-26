# Benchmark Matrix

## Coverage summary

| model                        |   expected_files |   raw_json |   transcript_rows |   scored_rows |   error_rows |   missing_raw |
|:-----------------------------|-----------------:|-----------:|------------------:|--------------:|-------------:|--------------:|
| deepgram_nova_2              |               30 |         30 |                30 |             0 |            0 |             0 |
| hf_whisper_large_v3          |               30 |         30 |                30 |             0 |            0 |             0 |
| hf_whisper_large_v3_turbo    |               30 |          1 |                 0 |             0 |            0 |            29 |
| indic_whisper_hindi_large_v2 |               30 |          1 |                 0 |             0 |            0 |            29 |
| whisper_large_v3             |               30 |         35 |                30 |             5 |            0 |             0 |

## Missing raw cache by model

### deepgram_nova_2
- None

### hf_whisper_large_v3
- None

### hf_whisper_large_v3_turbo
- `02_indiranagar_noisy_hinglish.wav`
- `03_whitefield_phone_hinglish.wav`
- `04_electronic-city_quiet_hindi.wav`
- `05_marathahalli_rushed_hinglish.wav`
- `06_jayanagar_noisy_kannada.wav`
- `07_rajajinagar_quiet_hinglish.wav`
- `08_hebbal_phone_hindi.wav`
- `09_yelahanka_whisper_hinglish.wav`
- `10_banashankari_quiet_kannada.wav`
- `11_hsr-layout_noisy_hinglish.wav`
- ... and 19 more

### indic_whisper_hindi_large_v2
- `02_indiranagar_noisy_hinglish.wav`
- `03_whitefield_phone_hinglish.wav`
- `04_electronic-city_quiet_hindi.wav`
- `05_marathahalli_rushed_hinglish.wav`
- `06_jayanagar_noisy_kannada.wav`
- `07_rajajinagar_quiet_hinglish.wav`
- `08_hebbal_phone_hindi.wav`
- `09_yelahanka_whisper_hinglish.wav`
- `10_banashankari_quiet_kannada.wav`
- `11_hsr-layout_noisy_hinglish.wav`
- ... and 19 more

### whisper_large_v3
- None
