# Cost Scenarios

- Scenario: 100 audio-hours/day for 30 days/month
- USD to INR conversion applied: no

| provider     | model                      | currency   | basis       |   rate_per_hour |   monthly_cost_native | notes                                                 |
|:-------------|:---------------------------|:-----------|:------------|----------------:|----------------------:|:------------------------------------------------------|
| Deepgram     | Nova-3 Multilingual        | USD        | $0.0092/min |           0.552 |                  1656 | Pre-recorded multilingual pay-as-you-go public price. |
| Sarvam       | Speech to Text             | INR        | Rs 30/hr    |          30     |                 90000 | Speech-to-text public rate shown in the API docs.     |
| Google Cloud | Speech-to-Text V2 Standard | USD        | $0.016/min  |           0.96  |                  2880 | Standard recognition models in the V2 pricing table.  |
| AssemblyAI   | Universal-2                | USD        | $0.15/hr    |           0.15  |                   450 | Pre-recorded Universal-2 pay-as-you-go price.         |
| OpenAI       | whisper-1                  | USD        | $0.006/min  |           0.36  |                  1080 | Published per-minute transcription price.             |

## Sources

- `Deepgram / Nova-3 Multilingual`: https://deepgram.com/pricing
- `Sarvam / Speech to Text`: https://docs.sarvam.ai/api-reference-docs/pricing
- `Google Cloud / Speech-to-Text V2 Standard`: https://cloud.google.com/speech-to-text/pricing
- `AssemblyAI / Universal-2`: https://www.assemblyai.com/pricing
- `OpenAI / whisper-1`: https://developers.openai.com/api/docs/models/whisper-1
