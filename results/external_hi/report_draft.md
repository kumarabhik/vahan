# Report Draft

This draft is generated only from measured outputs. Review it, then copy the final wording into `report.md`.

## TL;DR

On 5 scored rows, `whisper_large_v3` is the current default because it leads on locality hit (0.000) with WER 0.384. `whisper_large_v3` is the best current latency fallback at 43130.2 ms.

## 1. Headline Results

- WER chart: `charts\external_hi\wer_by_model.png`
- Locality hit chart: `charts\external_hi\locality_hit_by_model.png`
- Condition chart: `charts\external_hi\wer_by_condition.png`
- Latency chart: `charts\external_hi\latency_by_model.png`

| model            |   wer |   cer |   hit |   fuzzy_hit |   phonetic_hit |   avg_latency_ms |
|:-----------------|------:|------:|------:|------------:|---------------:|-----------------:|
| whisper_large_v3 | 0.384 | 0.215 |     0 |           0 |              0 |          43130.2 |

## 2. Condition Breakdown

| condition   |   rows |   wer |   hit |   fuzzy_hit |   phonetic_hit |   latency_ms |
|:------------|-------:|------:|------:|------------:|---------------:|-------------:|
| external    |      5 | 0.384 |     0 |           0 |              0 |      43130.2 |

## 3. Language Breakdown

| language   |   rows |   wer |   hit |
|:-----------|-------:|------:|------:|
| hindi      |      5 | 0.384 |     0 |

## 4. Failure Examples

| model            | file                | condition   | locality   | ref                                                                                                                                                                                                    | hyp                                                                                                                                                                                            |      wer |
|:-----------------|:--------------------|:------------|:-----------|:-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|:-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|---------:|
| whisper_large_v3 | fleurs_hi_in_02.wav | external    |            | ग्रीनलैंड को बहुत कम जगह बसाया गया था नॉर्स सगास में वे कहते हैं कि एरिक रेड हत्या के लिए आइसलैंड से निर्वासित किया गया था और आगे पश्चिम की यात्रा करते समय ग्रीनलैंड मिला जिसे ग्रीनलैंड नाम दिया गया | گرین لینڈ کو بہت کم جگہ بسایا گیا تھا نورس سگاس میں وہ کہتے ہیں کہ ایرک ریڈ ہتیا کے لیے آئس لینڈ سے نرواست کیا گیا تھا اور آگے پرشم کی یاترہ کرتے سمیں گرین لینڈ ملا جسے گرین لینڈ نام دیا گیا | 1.07317  |
| whisper_large_v3 | fleurs_hi_in_01.wav | external    |            | कुछ अणुओं में अस्थिर केंद्रक होता है जिसका मतलब यह है कि उनमें थोड़े या बिना किसी झटके से टूटने की प्रवृत्ति होती है                                                                                   | कुछ अनुवों में अर्थ केंद्रक होता है जिसका मतलब यहां कि उनमें थोड़े या बिना किसी जटके से तूटने की प्रवत्ती होती है                                                                              | 0.25     |
| whisper_large_v3 | fleurs_hi_in_05.wav | external    |            | इंटरनेट पर यह खोज शत्रुतापूर्ण पर्यावरण पाठ्यक्रम के लिए अक्सर आपको एक स्थानीय कंपनी का पता प्रदान करेगी                                                                                               | इंटरनेट पर ये खोज सत्रुतापुर्ण पर्यावरण पाठकरम के लिए अक्सर आपको एक इस्थान्य कमपणी का पता प्रदान करेगी                                                                                         | 0.222222 |

## 5. Recommendation

- Default model: `whisper_large_v3`.
- Fallback model: `whisper_large_v3`.
- Keep the locality-specific post-processing layer because hit-oriented metrics are the business target.

## 6. Hardest Localities

- Not available yet.

## 7. Caveats

- Current metrics are from the external smoke subset, not the self-recorded benchmark.
- Only one model is present, so recommendation language is still provisional.
- No populated locality column is available yet, so locality-difficulty claims must wait.
- Copy pricing separately from `report.md`; this draft only injects measured benchmark numbers.
