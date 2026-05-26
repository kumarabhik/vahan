# Probe Results

| model                        | file                              | locality    |       latency_ms | detected_language   | error   | preview                                      |
|:-----------------------------|:----------------------------------|:------------|-----------------:|:--------------------|:--------|:---------------------------------------------|
| deepgram_nova_2              | 01_koramangala_quiet_hinglish.wav | Koramangala |   2215.1         | ja                  |         |                                              |
| deepgram_nova_2              | 02_indiranagar_noisy_hinglish.wav | Indiranagar |   2254.8         | en                  |         |                                              |
| deepgram_nova_2              | 03_whitefield_phone_hinglish.wav  | Whitefield  |   2413.5         | hi                  |         | White field में मेरे दोस्त रहते हैं.         |
| hf_whisper_large_v3          | 01_koramangala_quiet_hinglish.wav | Koramangala |   4123.5         |                     |         | हाँ, मैं कोरमंग्रा में रहता हूँ.             |
| hf_whisper_large_v3          | 02_indiranagar_noisy_hinglish.wav | Indiranagar |   3419.1         |                     |         | इंदिरा नगर मेरे घर से सौ फीड के दूरी पर है।  |
| hf_whisper_large_v3          | 03_whitefield_phone_hinglish.wav  | Whitefield  |   3449.7         |                     |         | वाइट फील्ड में मेरे दोस्त रहते हैं           |
| whisper_large_v3             | 01_koramangala_quiet_hinglish.wav | Koramangala |  32764.1         | hi                  |         | हाँ, मैं कोरमंग्रा में रहता हूँ.             |
| whisper_large_v3             | 02_indiranagar_noisy_hinglish.wav | Indiranagar |  35279.1         | hi                  |         | इंदिरा नगर मेरे घर से 100 फीड के दूरी पर है  |
| whisper_large_v3             | 03_whitefield_phone_hinglish.wav  | Whitefield  |  33201.2         | hi                  |         | वाइट फील्ड में मेरे दोस्त रहते हैं           |
| indic_whisper_hindi_large_v2 | 01_koramangala_quiet_hinglish.wav | Koramangala |      1.4875e+06  |                     |         | हाँ, मैं कोरमंगा में रहता हूँ।               |
| indic_whisper_hindi_large_v2 | 02_indiranagar_noisy_hinglish.wav | Indiranagar |      1.01558e+06 |                     |         | इंदिरा नगर मेरे घर से 100 फीट की दूरी पर है। |
| indic_whisper_hindi_large_v2 | 03_whitefield_phone_hinglish.wav  | Whitefield  | 813296           |                     |         | व्हाइट फील्ड में मेरे दोस्त रहते हैं.        |
