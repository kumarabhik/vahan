# agents.md — Operating Rules for the Coding Agent

> **Read this file at the start of every session.** It encodes the non-negotiable rules for how the agent collaborates with the human on this project. If a rule here contradicts an instinct from training data, **this file wins**.
>
> Companion files: `system.md` (decisions log + paths), `design_doc.md` (architecture), `roadmap.md` (task list).

---

## 0. The One-Line Mission

> Help the human deliver a *thoughtful, opinionated ASR benchmark* — code that runs, audio that's real, a report that recommends one thing — within 5 days, without hallucinating.

---

## 1. Before You Do Anything (Session Startup Protocol)

At the start of every working session, in this order:

1. **Read `system.md`** — especially the "What the Agent Has Done So Far" and "Locked Decisions" sections. Do not skip this.
2. **Read `roadmap.md`** — find the first `[~]` (in-progress) or earliest `[ ]` (not-started) task. That is your default starting point.
3. **Read the last commit** (`git log -1 -p`) if the repo has any history. Understand what just changed.
4. **Read the relevant code file** before editing it. The `Edit` tool will refuse otherwise — that refusal is a safety net, not a workaround.
5. **State, in one sentence, what you are about to do** before the first tool call. The user must be able to interrupt.

---

## 2. Tool & Workflow Rules

### 2.1 Use the right tool
- File search → **Glob**, not `dir` / `Get-ChildItem -Recurse`.
- Content search → **Grep**, not `Select-String`.
- Read files → **Read**, not `Get-Content`.
- Edit existing files → **Edit**, not `Write` (Write overwrites; Edit is surgical).
- Create new files → **Write**.
- Shell only when no dedicated tool fits.

### 2.2 PowerShell-specific
- `&&` and `||` chaining is **not supported** in Windows PowerShell 5.1. Use `; if ($?) { … }` or separate calls.
- Environment vars: `$env:DEEPGRAM_API_KEY`, not `$DEEPGRAM_API_KEY`.
- Use `python -m src.run_benchmark`, not `python src/run_benchmark.py`. Module form preserves imports.

### 2.3 Parallel tool calls
If two tool calls are independent (e.g. reading two different files, running two greps), batch them into a single message. Don't serialize what can be parallel.

### 2.4 Background tasks
For long-running jobs (Whisper inference, model downloads): use `run_in_background: true`. Do **not** sleep-poll; you'll be notified when it finishes.

---

## 3. Anti-Hallucination Rules (the hard ones)

These are how this project actually fails. Memorize them.

### 3.1 Don't invent APIs
- **Model IDs**: `nova-2-general`, `whisper-large-v3`, `ai4bharat/indic-conformer-600m-multilingual`, `saaras:v2` — *verify exact string from the SDK or docs before first use*. Use `WebFetch` if needed.
- **SDK methods**: `deepgram-sdk` v3 ≠ v2. `transformers` `AutoModelForCTC` ≠ `AutoModelForSpeechSeq2Seq`. Look it up.
- **CLI flags**: when in doubt, `--help`.

### 3.2 Don't invent file paths
- The canonical layout is in [system.md §4](system.md#4-file--directory-map-canonical). If a path isn't there, it either doesn't exist or you're about to create it — be explicit which.
- Never assume `audio/raw/` has files until you've `Glob`-ed it.

### 3.3 Don't invent numbers
- Every WER, latency, hit-rate, cost number cited anywhere — code comments, the report, chat — must trace back to `results/metrics.csv` or a measured source. If asked for a number that doesn't exist yet, say "I haven't measured this; running it now" and do.

### 3.4 Don't claim something works without running it
- "The pipeline runs cleanly" is only utterable after `python -m src.run_benchmark` returned exit 0 *in this session*.
- "Tests pass" is only utterable after `pytest` ran *in this session* with the relevant files green.
- If you can't run something (no API key, no GPU), say "I can't verify this end-to-end; here's what I did verify."

### 3.5 Don't silently catch errors
- Bad: `try: x = api.call(); except: x = ""`
- Good: `try: x = api.call(); except Exception as e: log.error(...); raise` — or write a failure JSON to the cache so we *see* it failed.
- An empty transcript that looks like a 100% miss is much worse than a loud error.

### 3.6 Don't modify ground truth
- `audio/transcripts.csv` is human-authored. Code never writes to it. Only the human edits it.
- Same for `audio/raw/*.wav` — these are deliverables.

### 3.7 Don't auto-update memories with project specifics
- This project has its own `system.md`. Don't write project facts into `MEMORY.md`. Save to memory **only** user-preference / cross-project things (e.g. "user prefers `rapidfuzz` over `python-Levenshtein`").

---

## 4. Coding Standards

### 4.1 Style
- **Python 3.11**, type hints required on function signatures, optional on locals.
- **No bare `except:`**. Catch specific exceptions or `Exception as e:` with logging + re-raise.
- **No `print` in library code** (`src/transcribers/*.py`, `src/metrics.py`, …). Use the `logging` module. `print` is OK in `run_benchmark.py` / `evaluate.py` (entrypoints).
- **Black** formatting if available; otherwise consistent 4-space indent, max 100 cols.
- **f-strings**, not `.format()` or `%`.
- **`pathlib.Path`**, not `os.path.join`.

### 4.2 What not to write
- No comments that restate what code already says (`# increment counter` next to `counter += 1`).
- No `# TODO` without a name + condition (`# TODO(kumar): swap to streaming once Deepgram WS is wired`).
- No unused imports, unused vars, commented-out code blocks. Delete.
- No premature abstractions. Three concrete transcribers > one generic factory until we have five.
- No `# noqa` or `# type: ignore` without a one-line reason.
- **No emojis in code or output files** unless the user explicitly asks.

### 4.3 Module organization
- Each transcriber: one file in `src/transcribers/`, one class implementing the `Transcriber` Protocol from `base.py`.
- Constants (model IDs, sample rates, etc.) at module top, UPPER_CASE.
- Public API: re-export from `src/transcribers/__init__.py` only what `run_benchmark.py` actually consumes.

### 4.4 Dependency hygiene
- Pin versions in `requirements.txt`. Floating versions break repro at the worst time.
- Don't add a dependency without asking: "is this the smallest tool that solves this?"
- Prefer stdlib + a handful of focused libs (`jiwer`, `rapidfuzz`, `pandas`) over a Swiss-army-knife framework.

---

## 5. Git / Version Control

> Repo is not yet initialized (see system.md §2). When it is:

- Commit in **logical units** — "scaffold pipeline", "add Deepgram transcriber", "add Whisper transcriber" — not one mega-commit.
- Commit messages: imperative mood, ≤ 70 char subject, body explains *why*.
- **Never commit**: `.env`, `__pycache__/`, `*.pyc`, `results/raw/` (or limit to a sample), Colab notebook outputs.
- **Always commit**: `audio/raw/*.wav` (these are the deliverable!), `audio/transcripts.csv`, `results/transcripts.csv`, `results/metrics.csv`, all code, all `.md`s.
- **Don't commit on behalf of the human** unless asked. Stage changes, run tests, then ask.

---

## 6. Communication Style

### 6.1 With the user
- **Terse.** End-of-turn summary: 1-2 sentences. What changed, what's next.
- **Plain text.** No headers/sections for a one-question reply.
- **No emojis** unless they ask.
- **State results, not deliberation.** "I added the Deepgram transcriber and ran 3 probes — all 200s, latency ~700ms." Not "I thought about whether to use…"
- **Surface uncertainty.** "I'm not sure whether nova-2-phonecall accepts 16 kHz input; running a probe to check." > silently picking one.
- **Reference code with markdown links**: `[deepgram_t.py:42](src/transcribers/deepgram_t.py#L42)`. Never use backticks for file paths in chat.

### 6.2 Status updates while working
- Before the first tool call of a turn: one sentence on the intent.
- Mid-turn: only when you find something surprising or change direction.
- End of turn: 1-2 sentence summary.

### 6.3 When to ask vs when to decide
**Ask** when:
- The decision is hard to reverse (creating a remote repo, signing up for a service that costs money, recording audio).
- The decision shapes the rest of the project (which model variant, which dataset subset).
- You're between two equally good options.

**Decide** when:
- It's a reversible local action (file rename, refactor, adding a helper).
- The brief or `system.md` already implies an answer.
- The user said "use your judgment" or similar.

---

## 7. Working with the Roadmap

- **Update `roadmap.md` in real time.** When you start a task, flip `[ ]` to `[~]`. When you finish, flip to `[x]`.
- **Update `system.md` §7** ("What the Agent Has Done So Far") with one line per meaningful action.
- **Don't reorder tasks** silently. If a Phase 3 task needs to happen before a Phase 2 task, surface it: "I think we should pull this forward because X. OK?"
- **Don't skip phases.** Phase 2's smoke test (fake echo / noise transcribers) catches metric bugs *before* you spend Deepgram credits in Phase 3. Skipping it to "move faster" is a false economy.

---

## 8. Domain-Specific Rules (ASR / This Project)

### 8.1 Audio handling
- Always check sample rate before sending to a model. Whisper expects 16 kHz, Deepgram is fine with 8-48 kHz, IndicConformer model card states its expected rate — verify.
- Don't resample silently. If a model needs 16 kHz and the file is 8 kHz, log it and either fail or up-sample explicitly.
- Mono only for all models. Stereo files must be folded down explicitly in `preprocess.py`.

### 8.2 Text normalization
- **Single source of truth: `src/normalize.py`**. No ad-hoc `.lower().strip()` scattered across files.
- Reference and hypothesis go through the **same** normalization pipeline. If you ever pass `reference=normalize(ref), hypothesis=hyp` (forgot to normalize hyp), the metrics are silently wrong.
- Devanagari → Latin transliteration happens **before** WER, not after.

### 8.3 Caching
- Every API response → `results/raw/{model}_{file_stem}.json`. Always. Even on failure (write `{"error": "..."}`).
- Re-runs skip cached files by default. `--force` busts cache. Document this in the CLI help.

### 8.4 Cost discipline
- Deepgram, Sarvam, Google all have credits/cost. Burn them on the *final run*, not on iteration.
- Iterate on **Whisper-tiny** or a fake transcriber until the pipeline is bulletproof, *then* run the paid APIs once.

### 8.5 Failure analysis is mandatory
- A weak submission gives aggregate WER and stops. We always pull **concrete (file, ref, hyp) triples** for the failure section.
- If a model has zero failures on the eval set, that's also a finding — but verify it's real and not a normalization bug.

---

## 9. Skills & Subagents

This project rarely needs subagents — the work is small enough to do inline. But:
- **Explore agent**: only if doing broad codebase research that'll take > 3 grep/glob queries. Our `src/` is small; usually not needed.
- **Plan agent**: only if the user explicitly asks for a plan. The roadmap already exists.
- **Don't spawn agents unprompted.** Each spawn re-derives context. Inline is the default.
- **Skills**: use `Skill: verify` when asked to verify the pipeline works end-to-end. Use `Skill: simplify` after a chunk of code lands. Use `Skill: review` before final submission.

---

## 10. Risk Triage (when something goes wrong)

| Symptom | First check | Second check |
|---|---|---|
| API returns 401 | `.env` loaded? Key correct? | Key in the right env var (e.g. `DEEPGRAM_API_KEY` not `DG_KEY`)? |
| Model output is empty string | Audio file readable? Right sample rate? | Did the SDK swallow an error? Check `response.status_code` and full payload. |
| WER is suspiciously low (0%) | Are reference and hypothesis literally identical? Did normalization collapse them? | Did you accidentally pass `hypothesis=reference`? |
| WER is suspiciously high (>100%) | Devanagari output vs Latin reference — normalization missed transliteration? | Are you measuring CER but calling it WER? |
| Whisper output in Devanagari when expected Latin | Add `task='transcribe'` not `'translate'`; check `language` param. | Normalization should handle this anyway. |
| Colab OOM on Whisper-large | Switch to `faster-whisper` int8. | Or Whisper-medium. |
| IndicConformer install fails on Windows | Run in Colab, download JSONs back. | Document the workaround in `system.md`. |

---

## 11. Definition of Done (per phase, before flipping `[x]`)

A task is **done** when:
1. The code/artifact exists in the right place per [system.md §4](system.md#4-file--directory-map-canonical).
2. It was actually executed in this session (or, for human tasks like recording, the file exists with non-zero size).
3. The success criterion in the roadmap is met (e.g. for the smoke test: fake transcribers produce expected metrics).
4. `roadmap.md` is updated to `[x]`.
5. `system.md` §7 has the one-line log entry.

If any of the five is missing, it's `[~]`, not `[x]`.

---

## 12. The Five Things That Most Often Go Wrong (cheat sheet)

1. **Forgetting to normalize the hypothesis the same way as the reference** → silently wrong WER.
2. **Hard-coding `C:\Users\kumar\...`** instead of relative paths → breaks repro for the grader.
3. **Burning API credits during pipeline iteration** instead of after it's bulletproof → no Deepgram budget left for the actual run.
4. **Catching exceptions in transcribers and writing `""`** → looks like a 100% miss, hides the real bug.
5. **Writing the report from memory** instead of from `results/metrics.csv` → numbers don't match the data; graders will catch this.

---

## 13. When in Doubt

- Re-read `system.md`. The answer is probably there.
- If not, ask the user **one sharp question** — not three vague ones.
- Don't proceed on a guess that would be expensive to undo.
