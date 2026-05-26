# Recording Setup Checklist

Use this before you start the self-recorded 30-file dataset.

## Quiet Location

- Chosen place: `Fill this`
- Background noise source checked: `yes / no`
- Doors or windows that can create sudden noise: `Fill this`

## Noisy Location

- Chosen place: `Fill this`
- Expected noise type: `traffic / fan / people / cafe / other`
- Noise stays present for at least 10 minutes: `yes / no`

## Phone-Call Setup

- Calling app or setup: `regular call / VoIP / speaker playback`
- Device used for speaking: `Fill this`
- Device used for recording: `Fill this`
- Confirmed that the clip sounds compressed like a real call: `yes / no`

## Device Settings

- Main recording device: `Fill this`
- Microphone distance: `Fill this`
- Recording format target: `wav`
- Test clip checked for clipping or very low volume: `yes / no`

## File Workflow

- Save path confirmed: `audio/raw/`
- Naming matches `audio/transcripts.csv`: `yes / no`
- Current raw source folder, before import: `C:\Users\kumar\Documents\Sound Recordings`
- Re-record rule: if a clip has obvious truncation, clipping, or the locality is mumbled, redo it immediately.

## Before You Start

- Run `.\run.ps1 inventory` after each batch of 10 files.
- Run `.\run.ps1 spotcheck-gt` after you fill a few ground-truth rows.
- Do not edit `ground_truth_transcript` from code. Fill it manually in `audio/transcripts.csv`.
