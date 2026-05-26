# Environment Status

- Python executable: `C:\Users\kumar\Downloads\XOXO\vahan\.venv311\Scripts\python.exe`
- `.env` file present: yes

## Environment variables

| name                           | required   | status   | notes                                                              |
|:-------------------------------|:-----------|:---------|:-------------------------------------------------------------------|
| DEEPGRAM_API_KEY               | True       | present  | Required for the baseline API run.                                 |
| SARVAM_API_KEY                 | True       | missing  | Required for the Sarvam comparison run.                            |
| GOOGLE_APPLICATION_CREDENTIALS | False      | missing  | Only needed for the Google stretch path.                           |
| HF_TOKEN                       | False      | present  | Only needed for hosted Hugging Face inference or gated Hub models. |

## Python modules

| module         | required   | status   | notes                              |
|:---------------|:-----------|:---------|:-----------------------------------|
| faster_whisper | True       | present  | Local Whisper inference            |
| transformers   | True       | present  | Indic/open-model loading           |
| deepgram       | True       | present  | Deepgram SDK v3                    |
| datasets       | False      | present  | Rebuild the FLEURS external subset |
