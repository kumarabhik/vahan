# ASR Shootout — Design Document

> **Project**: Benchmark ASR systems for Indian conversational speech (blue-collar hiring platform context).
> **Owner**: Kumar Avi (`kumaravi1098@gmail.com`)
> **Status**: Draft v1 — 2026-05-24
> **Time budget**: 5 days from kickoff.

---

## 1. Problem Statement

We are evaluating ASR (Automatic Speech Recognition) for a voice + telephony stack used by a **blue-collar hiring platform** operating across India.

**Real-world conditions the system must handle:**
- Phone calls (narrowband 8 kHz, μ-law / Opus codec artifacts).
- WhatsApp voice notes (compressed Opus, variable bitrate).
- **Hindi, Hinglish, Kannada** and other regional languages — often code-switched mid-sentence.
- Noisy environments — street traffic, construction, indoor echo.
- Low-bandwidth, dropped packets, clipping.
- **Entity-heavy short utterances** — proper nouns like locality names ("Koramangala", "Byatarayanapura") that ASR systems frequently mis-transcribe.

**The core question we are answering:**
> *Which ASR system best transcribes Indian conversational speech containing locality entities, under realistic phone-quality conditions, balancing accuracy, latency, and cost?*

---

## 2. Goals & Non-Goals

### 2.1 Goals
1. **Reproducible benchmark** of 4+ ASR systems on a self-recorded dataset of 20 Bangalore locality utterances.
2. **Multi-dimensional metrics** — go beyond WER. Capture entity-level accuracy, phonetic closeness, latency, and cost.
3. **Failure analysis** — surface *where* models break (accent, noise, code-switch, locality), not just aggregate scores.
4. **Opinionated recommendation** — name one model the team should use, under what constraints, and why.
5. **Runnable pipeline** — a single `python run_benchmark.py` should reproduce everything end-to-end.

### 2.2 Non-Goals
- Training or fine-tuning any model.
- Building a production inference service.
- Exhaustive coverage of every ASR vendor (focus quality over breadth).
- Beating SOTA on Hindi WER — we are *evaluating fitness for our use case*, not publishing research.

---

## 3. Dataset Design

### 3.1 Required: Self-Recorded (Primary Eval Set)
20 Bangalore localities, each spoken in a **natural conversational sentence** (Hindi / Hinglish / Kannada):

| # | Locality | # | Locality |
|---|---|---|---|
| 1 | Koramangala | 11 | HSR Layout |
| 2 | Indiranagar | 12 | BTM Layout |
| 3 | Whitefield | 13 | Majestic |
| 4 | Electronic City | 14 | Silk Board |
| 5 | Marathahalli | 15 | Bellandur |
| 6 | Jayanagar | 16 | Sarjapur |
| 7 | Rajajinagar | 17 | Bommanahalli |
| 8 | Hebbal | 18 | KR Puram |
| 9 | Yelahanka | 19 | Peenya |
| 10 | Banashankari | 20 | Yeshwanthpur |

> **Note:** the brief lists 30 localities. We will record **20 mandatory** (Koramangala through Yeshwanthpur above) and treat the remaining 10 (Byatarayanapura, Kadugondanahalli, Hesaraghatta, Chikkabanavara, Rajarajeshwarinagar, Kothanur Dinne, Thanisandra, Doddanekundi, Kengeri Upanagara, Thalaghattapura) as **stretch / hard-mode set** to specifically stress-test models on phonetically dense locality names. **Decision: record all 30 to maximize signal.** This gives us a "common" vs "hard" split for failure analysis.

### 3.2 Recording Condition Matrix
Each utterance is tagged with a condition. We aim for **rough balance** across:

| Condition tag | Description | Target count |
|---|---|---|
| `quiet` | Quiet indoor room, phone held normally | 8 |
| `noisy` | Street / fan / TV background | 8 |
| `phone` | Recorded over a phone call (re-recorded from speaker, or PSTN sim via downsample to 8 kHz μ-law) | 8 |
| `whisper` | Whispered or hushed speech | 3 |
| `rushed` | Fast / rushed delivery | 3 |

Conditions are crossed with localities so we get failure attribution (was it the model, the noise, or the locality?).

### 3.3 Optional Open-Source Datasets (Stretch)
If time permits in Phase 4, sample subsets from:
- **Kathbath** — Hindi conversational, AI4Bharat.
- **Mozilla Common Voice (Hindi)** — wide demographic.
- **FLEURS (Hindi)** — clean-ish multi-speaker.
- **MUCS 2021** — Hindi-English code-switched (most relevant to our Hinglish use case).

We will **not** run all of IndicVoices — too large for the time budget. A **stratified 50-utterance sample** from MUCS + Kathbath is the target.

### 3.4 File Naming Convention
```
audio/raw/{idx:02d}_{locality_slug}_{condition}_{lang}.wav
e.g. audio/raw/01_koramangala_quiet_hinglish.wav
     audio/raw/14_silk-board_phone_hindi.wav
```
- `idx` zero-padded so files sort naturally.
- `locality_slug` lowercase, hyphen-separated.
- `lang` ∈ {`hindi`, `hinglish`, `kannada`}.
- Audio format: **WAV, 16-bit PCM, mono, 16 kHz** for the raw set. A **derived 8 kHz μ-law** copy is generated for the `phone` condition.

A `transcripts.csv` sits alongside with columns:
`file, locality, condition, language, ground_truth_transcript, ground_truth_locality_canonical`

---

## 4. Models Under Test

### 4.1 Selection Rationale
We want a mix that exposes meaningful tradeoffs:
- **Commercial vs open-source** — does paid quality justify the cost?
- **Multilingual vs India-specific** — is a model trained on Indic data actually better here?
- **Different scales** — does a 1.5B-param model beat a 244M-param one for our use case?

### 4.2 Chosen Models

| # | Model | Type | Why it's in |
|---|---|---|---|
| 1 | **Deepgram Nova-2** (`nova-2-general`, `language=multi` or `hi`) | Commercial API | **Baseline — mandated**. Strong English, claims multilingual support, low latency. |
| 2 | **OpenAI Whisper large-v3** | Open-source, multilingual | The de-facto open baseline. 1.55B params. Strong on Hindi per published WERs. |
| 3 | **AI4Bharat IndicConformer** (or **IndicWhisper**) | Open-source, India-specific | Trained on Indic data — the natural "home-team" pick. Tests whether domain-specific training beats general multilingual. |
| 4 | **Sarvam AI Saaras v2** | Commercial API, India-specific | New Indian ASR API claiming SOTA on Hindi/Indic. Tests if India-built APIs out-perform Deepgram on our data. |
| 5 (stretch) | **Whisper medium** or **faster-whisper int8** | Open-source, smaller | Tests "small model is enough" hypothesis. Relevant for on-device / cost-sensitive deployment. |
| 6 (stretch) | **Google Cloud STT (`hi-IN`, `en-IN`)** | Commercial API | Industry incumbent — useful sanity reference. |

**Hard constraint**: must finish Phase 3 (Deepgram + Whisper + IndicConformer/IndicWhisper + Sarvam) before touching stretch models.

### 4.3 What we are *not* benchmarking and why
- **AssemblyAI / Rev / Speechmatics** — strong English, weak Indic, low signal for our use case.
- **Azure Speech** — solid but very similar profile to Google STT; pick one.
- **Wav2Vec2 base** — superseded by IndicWav2Vec / IndicConformer for our languages.

---

## 5. Metrics

> **Principle**: WER alone is misleading for entity-heavy short utterances. A model can score 25% WER but get the locality name *exactly right* — which is the only thing our hiring platform actually cares about.

### 5.1 Standard Metrics
- **WER** (Word Error Rate) — primary aggregate.
- **CER** (Character Error Rate) — partial credit for near-misses ("Koramangla" vs "Koramangala").

### 5.2 Custom Metrics (the interesting ones)
- **Locality Hit Rate** — binary: did the transcript contain the canonical locality name (case-insensitive, normalized)? This is the **headline business metric**.
- **Locality Fuzzy Hit Rate** — Levenshtein distance ≤ 2 between any token n-gram and the canonical locality. Catches "Koramangla", "Koromangala", etc.
- **Phonetic Hit Rate** — using **Double Metaphone** or **IndicXlit transliteration + edit distance** on locality-only spans. Captures "Bytarayanapura" ≈ "Byatarayanapura".
- **Code-switch handling** — for Hinglish utterances, does the model preserve the English locality token in Latin script, or romanize Hindi script, or mangle both?

### 5.3 Operational Metrics
- **Latency** — wall-clock time per file, broken into:
  - For APIs: total round-trip; first-byte time if streaming.
  - For local models: pure inference time (excluding model load).
- **Throughput** — files/minute under serial inference.
- **Cost** — $ per hour of audio (Deepgram, Sarvam, Google) or $ GPU-hour (open-source on Colab T4).
- **Memory footprint** — peak GPU/CPU RAM for local models. "Does it fit on a T4" is a real deployment signal.

### 5.4 Text Normalization (CRITICAL — easy to mess up)
Before computing any metric, normalize both reference and hypothesis identically:
1. Lowercase.
2. Strip punctuation except inside locality canonical names.
3. **Devanagari → Latin transliteration** via `ai4bharat-transliteration` (IndicXlit) for any Devanagari output, so a model that outputs "कोरमंगला" is not unfairly penalized vs one that outputs "Koramangala".
4. Collapse whitespace.
5. Map known variants (`bengaluru` → `bangalore`, `whitefiled` → `whitefield` only if doing fuzzy match — never on reference).

A `normalize.py` module centralizes this. **Both reference and hypothesis go through the exact same function.**

---

## 6. Pipeline Architecture

```
┌──────────────┐    ┌─────────────────┐    ┌─────────────────┐    ┌────────────┐
│  audio/raw/  │ -> │  preprocess.py  │ -> │  per-model      │ -> │ results/   │
│  (30 .wav)   │    │  resample/μ-law │    │  transcribers/  │    │  *.json    │
└──────────────┘    └─────────────────┘    │  (deepgram,     │    └────────────┘
                                            │   whisper, ...) │           │
                                            └─────────────────┘           v
                                                                  ┌──────────────┐
                                                                  │  evaluate.py │
                                                                  │  WER/CER/    │
                                                                  │  locality    │
                                                                  └──────────────┘
                                                                          │
                                                                          v
                                                                  ┌──────────────┐
                                                                  │ report.md +  │
                                                                  │ charts/      │
                                                                  └──────────────┘
```

### 6.1 File Layout (target)
```
vahan/
├── design_doc.md              <- this file
├── roadmap.md                 <- phased task list
├── system.md                  <- agent context / decisions log
├── agents.md                  <- agent rules
├── README.md                  <- final deliverable, points to report.md
├── report.md                  <- the 3-page written report
├── requirements.txt
├── .env.example               <- DEEPGRAM_API_KEY, SARVAM_API_KEY, GOOGLE_APPLICATION_CREDENTIALS
├── audio/
│   ├── raw/                   <- 30 source recordings (16 kHz wav)
│   ├── phone/                 <- derived 8 kHz μ-law copies
│   └── transcripts.csv        <- ground truth
├── src/
│   ├── __init__.py
│   ├── normalize.py           <- text normalization (devanagari, casing, punct)
│   ├── metrics.py             <- WER, CER, locality hit rate, phonetic
│   ├── preprocess.py          <- resample, μ-law conversion
│   ├── transcribers/
│   │   ├── base.py            <- Transcriber ABC
│   │   ├── deepgram_t.py
│   │   ├── whisper_t.py
│   │   ├── indic_t.py         <- IndicConformer / IndicWhisper
│   │   ├── sarvam_t.py
│   │   └── google_t.py        <- stretch
│   ├── run_benchmark.py       <- main entrypoint
│   └── evaluate.py
├── results/
│   ├── raw/                   <- one .json per (model, file) with full response
│   ├── transcripts.csv        <- (model, file, hypothesis, latency_ms)
│   └── metrics.csv            <- (model, file, wer, cer, hit, fuzzy_hit, phonetic_hit)
├── charts/                    <- generated plots
└── notebooks/
    └── exploration.ipynb      <- ad-hoc analysis, not part of CI
```

### 6.2 Transcriber Interface
```python
class Transcriber(Protocol):
    name: str
    def transcribe(self, wav_path: Path, language_hint: str | None = None) -> TranscriptionResult: ...

@dataclass
class TranscriptionResult:
    text: str
    latency_ms: float
    raw_response: dict          # provider-specific blob, dumped to results/raw/
    detected_language: str | None = None
```
This keeps `run_benchmark.py` agnostic of which provider is running.

### 6.3 Idempotency & Caching
- Every `(model, file)` result is cached as `results/raw/{model}_{file_stem}.json`.
- Re-running `run_benchmark.py` **skips already-cached** results unless `--force` is passed.
- This is essential because Deepgram/Sarvam credits are finite and Whisper-large takes ~minutes per file on free Colab.

---

## 7. Failure Analysis Plan

We will surface failures along these axes:

| Axis | Hypothesis to test |
|---|---|
| **Locality difficulty** | Multi-syllable Kannada localities (Byatarayanapura, Rajarajeshwarinagar) will have ≥ 2x error rate vs common ones (Koramangala). |
| **Audio condition** | `phone` condition will degrade Whisper more than Deepgram (Deepgram trained on telephony). |
| **Language mix** | Pure Hindi will beat Hinglish for IndicConformer; Hinglish will beat pure Hindi for Deepgram/Whisper. |
| **Model scale** | Whisper-medium will lose < 5 absolute WER points vs Whisper-large-v3 — i.e. scale gives marginal returns at this size of test set. |
| **Code-switching** | Models forced to a single language code (`hi` or `en`) will perform worse than auto-detect on Hinglish. |

For each failure we will pull the **specific (model, file) transcript** and put it in the report. Aggregate numbers without examples are worthless.

---

## 8. Deliverables Mapping

| Brief asks for | We produce |
|---|---|
| 20 (we'll do 30) clearly named audio files | `audio/raw/*.wav` + `audio/transcripts.csv` |
| Reproducible Python pipeline | `src/` + `requirements.txt` + `python -m src.run_benchmark` |
| Max 3-page written report | `report.md` |
| 10-min walkthrough | Slides built from `report.md` + `charts/` (Phase 5) |

---

## 9. Risks & Mitigations

| Risk | Likelihood | Mitigation |
|---|---|---|
| Deepgram free-tier credits run out | M | Cache all results, run Deepgram **last** after verifying pipeline on Whisper-tiny. |
| Whisper-large OOMs on Colab T4 | M | Fall back to `faster-whisper` (CTranslate2 int8) — better memory, similar accuracy. |
| Sarvam API access denied / requires signup delay | M | Make Sarvam optional; pipeline must succeed without it. |
| IndicConformer model loading is finicky on Windows | H | Run IndicConformer step in Colab notebook, pull `results/raw/indic_*.json` back locally. |
| Ground-truth transcripts disputed (Hinglish romanization choices) | L | Document the romanization rules in `normalize.py` docstring; lock the canonical form per locality in `transcripts.csv`. |
| Self-recordings sound identical (weak submission flag) | M | Enforce condition matrix from §3.2 *before* recording; record across 2+ days, 2+ locations. |

---

## 10. Out-of-Scope (explicit)
- Fine-tuning any model.
- Punctuation / capitalization restoration as a separate metric.
- Speaker diarization.
- VAD (voice activity detection) tuning.
- TTS or any generation task.
- Building a UI.

---

## 11. Open Questions (to resolve before Phase 2)
1. Do we use Deepgram `nova-2` (general) or `nova-2-phonecall`? → **Decision pending**: run both on a 3-sample probe in Phase 2 and pick the better.
2. IndicConformer vs IndicWhisper — which is the fairer "India-specific" comparator? → Read both model cards; pick the one with explicit Hinglish/code-switch eval.
3. For the `phone` condition, do we re-record over an actual phone call or simulate via codec/downsampling? → Mix of both if time allows; codec sim is the floor.
