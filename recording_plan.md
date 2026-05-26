# Recording Plan — Locality × Condition Matrix

> **Goal**: avoid the weak-submission flag of "all 30 recordings sound identical." We balance conditions across the 30 localities so failure analysis can attribute errors to *the model* vs *the audio condition*.
>
> Target distribution (per [design_doc.md §3.2](design_doc.md)):
> - `quiet` × 8, `noisy` × 8, `phone` × 8, `whisper` × 3, `rushed` × 3 → 30 total
> - Languages roughly: Hinglish × ~15, Hindi × ~10, Kannada × ~5
>
> **Tips**:
> - Spread recording across **at least two days, two locations**.
> - Don't read off the prompt — glance at it, look away, then say it.
> - For `phone`, the easiest path is: call a friend, put them on speakerphone, record on a second device. Fallback: μ-law sim already runs in `src/preprocess.py`.

---

## The matrix

| # | Locality | Condition | Lang | Notes |
|---|---|---|---|---|
| 01 | Koramangala | quiet | hinglish | benchmark common case |
| 02 | Indiranagar | noisy | hinglish | record near a fan / TV |
| 03 | Whitefield | phone | hinglish | call a friend |
| 04 | Electronic City | quiet | hindi | full Hindi sentence |
| 05 | Marathahalli | rushed | hinglish | speak fast, like late for a bus |
| 06 | Jayanagar | noisy | kannada | record outside / in a market |
| 07 | Rajajinagar | quiet | hinglish | — |
| 08 | Hebbal | phone | hindi | phone call, full Hindi |
| 09 | Yelahanka | whisper | hinglish | hushed, almost mumbled |
| 10 | Banashankari | quiet | kannada | — |
| 11 | HSR Layout | noisy | hinglish | traffic / street noise |
| 12 | BTM Layout | phone | hinglish | — |
| 13 | Majestic | rushed | hindi | imagine running for a bus at Majestic |
| 14 | Silk Board | noisy | hinglish | traffic in background is on-brand |
| 15 | Bellandur | quiet | hinglish | — |
| 16 | Sarjapur | phone | hindi | — |
| 17 | Bommanahalli | quiet | kannada | — |
| 18 | KR Puram | noisy | hinglish | — |
| 19 | Peenya | quiet | hindi | industrial area, but record quiet for contrast |
| 20 | Yeshwanthpur | phone | hinglish | — |
| 21 | Byatarayanapura | quiet | hinglish | hard locality, give the model a fair shot |
| 22 | Kadugondanahalli | noisy | hindi | hard locality + noise = stress test |
| 23 | Hesaraghatta | quiet | kannada | clean Kannada baseline |
| 24 | Chikkabanavara | phone | hinglish | hard + phone |
| 25 | Rajarajeshwarinagar | whisper | hinglish | the longest name, whispered |
| 26 | Kothanur Dinne | noisy | hindi | — |
| 27 | Thanisandra | rushed | hinglish | fast delivery |
| 28 | Doddanekundi | phone | hinglish | — |
| 29 | Kengeri Upanagara | noisy | hindi | — |
| 30 | Thalaghattapura | quiet | hinglish | end on a clean baseline |

---

## Counts check (verify this matches design doc §3.2)

| Condition | Target | Planned |
|---|---|---|
| quiet | 8 | 8 |
| noisy | 8 | 8 |
| phone | 8 | 8 |
| whisper | 3 | 2 |
| rushed | 3 | 3 |
| **total** | **30** | **29 + 1 floater** |

> One slot (`#09 Yelahanka`) is `whisper` — bumping `#25 Rajarajeshwarinagar` to `whisper` brings whisper to 3. **Final: quiet 8 / noisy 8 / phone 8 / whisper 3 / rushed 3 = 30**.

| Language | Planned |
|---|---|
| hinglish | 16 |
| hindi | 9 |
| kannada | 5 |

---

## Filename convention (must match `audio/transcripts.csv` rows exactly)

```
{idx:02d}_{slug}_{condition}_{lang}.wav
e.g. 01_koramangala_quiet_hinglish.wav
     14_silk-board_noisy_hinglish.wav
     25_rajarajeshwarinagar_whisper_hinglish.wav
```

Slug rules:
- lowercase
- spaces → hyphen
- `KR Puram` → `kr-puram`; `HSR Layout` → `hsr-layout`; `BTM Layout` → `btm-layout`
- no apostrophes, no dots
