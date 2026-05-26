# Next Actions

- Manifest rows: 30
- Self-recorded WAV files: 30
- Empty ground-truth rows: 30
- Deepgram key present: no
- Sarvam key present: no
- Main scored rows already present: 5

## Blockers

- 30 manifest rows still have empty `ground_truth_transcript`.
- `DEEPGRAM_API_KEY` is missing from the environment.
- `SARVAM_API_KEY` is missing from the environment.

## Recommended Commands

- Generate `python -m src.transcript_entry_sheet`, `python -m src.listening_queue`, and `python -m src.transcript_packets` before you start listening.
- Run `python -m src.language_review` and fix any manifest language rows that do not match the spoken audio.
- Fill the missing rows in `audio/transcripts.csv`, then run `python -m src.ground_truth_spotcheck`.
- Add the real Deepgram key, then run `python -m src.probe_models --models deepgram --limit 3`.
- Add the real Sarvam key, then run `python -m src.probe_models --models sarvam --limit 3`.
- Refresh `python -m src.evaluate`, `python -m src.failure_explorer`, `python -m src.make_charts`, and `python -m src.insight_finder` after every real benchmark run.
- Once the self-recorded run lands, regenerate `report_draft`, `walkthrough_draft`, `cost_scenarios`, and `final_check`.
