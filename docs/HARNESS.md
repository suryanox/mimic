# The Mimic harness

This document explains how Mimic works as a system. Here, **harness** means the orchestration and evaluation layer around the voice model: it prepares the recording, chooses references, tests them, measures the output, and stores the result. Mimic does not train a new voice model in the current implementation.

## Short version

Mimic turns one recording into a reusable voice prompt:

```text
recording
  ↓
quality checks + pause-based clips + Whisper transcripts
  ↓
prompt clips ────────────────┐
  ↓                          │
candidate prompt search      │ held-out real clips
  ↓                          │
generated probe sentences ───┘
  ↓
speaker similarity + WER → rank candidates
  ↓
best prompt → preview → optional save → future generation
```

The key protection is the split between **prompt clips** and **held-out clips**. Prompt clips are allowed to influence synthesis. Held-out clips are only used for scoring, so the search cannot win merely by copying the reference it was given.

## What happens during a build

The main entry point is `build_voice()` in `src/mimic/pipeline.py`. It reports progress to the UI, but the underlying steps are ordinary Python functions and can be called independently.

### 1. Load the recording

The input can be a microphone recording or an uploaded file. `audio.io.load()` converts it to Mimic's `Audio` type: a mono `float32` waveform and a sample rate. The pipeline loads at the selected engine's sample rate, currently 24 kHz for OmniVoice.

### 2. Run cheap quality checks

`audio.quality.check()` calculates a few inexpensive signals:

- duration;
- an approximate SNR from loud and quiet frames;
- clipping ratio;
- silence ratio;
- overall RMS level.

These checks produce warnings for noisy, clipped, quiet, or unusually silent recordings. They are guidance rather than a hard gate. The pipeline does enforce a minimum of 20 seconds, while the quality checker recommends at least 90 seconds and the UI asks for about 2–3 minutes. A short recording can therefore continue with warnings if it passes the pipeline's hard minimum, but it will usually produce fewer useful clips.

### 3. Split speech on pauses and transcribe it

`audio.segment.segment()` uses `librosa.effects.split()` to find non-silent spans. Nearby spans are greedily grouped into clips of roughly 3–10 seconds; very long speech is hard-cut, and tiny leftovers are dropped or merged when possible. Each clip receives a small amount of padding.

Each clip is transcribed independently with Whisper. The transcript is important because the engine needs both the reference audio and the words spoken in that audio when it creates a voice-cloning prompt. The transcript comes from the audio rather than from the source script, which is more robust to skipped or changed words.

### 4. Interleave a held-out set

About 30% of the resulting clips are marked `held_out`, spread through the whole recording rather than taken from one contiguous end. The remaining clips are prompt candidates.

Held-out clips are never passed to `engine.prepare_prompt()` during search. They are the small test set for this specific recording. This makes the score more meaningful: the generated probe sentences must resemble the speaker across audio that was not used as the reference.

### 5. Estimate the user's similarity ceiling

`eval.calibration.calibrate()` embeds the held-out real clips and averages pairwise cosine similarity. This becomes the user's **ceiling**: how similar the user's own voice is to itself across separate clips.

If `data/impostors/` contains WAV files from other speakers, Mimic also computes a **floor**: average similarity between the user's held-out clips and those other voices. With both values, normalization is:

```text
(clone similarity - stranger floor) / (self ceiling - stranger floor)
```

Without impostors, Mimic reports `clone similarity / self ceiling`. That is useful for comparing candidates for the same speaker, but it is not a universal quality score and should not be compared directly with published benchmarks.

### 6. Build and prefilter candidates

`selection.candidates.build_candidates()` currently makes one candidate per usable prompt clip. Candidates need a transcript and a reference duration close to the engine's preferred 3–10 second range.

If there are more candidates than the selected search budget, `prefilter()` embeds them, calculates their centroid, and keeps the clips closest to that centroid. This is a cheap prior: representative clips are tested first, while unusual clips are less likely to consume the expensive synthesis budget.

The quality setting controls the budget:

| Setting | Candidate clips | Probe sentences per candidate |
| --- | ---: | ---: |
| Quick | 5 | 3 |
| Thorough | 10 | 6 |

### 7. Test each candidate prompt

`selection.search.search()` runs the actual closed loop:

1. Encode the candidate clip with `engine.prepare_prompt()`.
2. Synthesize the same fixed probe sentences for every candidate.
3. Measure speaker similarity between each generated clip and the held-out real embeddings.
4. Transcribe each generated clip and calculate word error rate (WER) against the known probe sentence.
5. Average the results across probes.

The current ranking score is:

```text
mean speaker similarity - 0.5 × mean WER
```

Higher similarity is better; lower WER is better. A candidate that sounds like the speaker but mumbles the words is therefore penalized. Failed candidates are skipped so one bad model call does not necessarily destroy the whole run. The top three ranked prompts are retained.

The probe list is fixed in `selection/probe.py` and intentionally varies sentence length, questions, numbers, emphasis, and punctuation. Using identical probes makes candidates comparable.

### 8. Save the best prompt and render a preview

The best-ranked prompt is used to synthesize a fixed preview sentence:

> Hello! This is my cloned voice. How does it sound to you?

The preview is evaluated with the same held-out set. The result includes:

- raw speaker similarity;
- normalized match percentage when calibration is available;
- WER;
- optional UTMOS naturalness;
- number of candidate clips tested;
- warnings gathered during the run.

Naturalness is best-effort. If UTMOS cannot load or run, Mimic records a warning and evaluates again without that metric instead of throwing away the otherwise usable voice.

### 9. Save or discard the draft

The pipeline creates a preset before rendering the preview, but it starts with `status = 'draft'`. The UI lets the user listen, try another sentence, and either:

- **Save**: change the status to `saved`, making it appear in the Voices and Speak tabs;
- **Discard**: delete the preset and its files.

Only saved presets are returned by the normal voice list.

## What happens when speaking

Generation is intentionally much shorter than building a voice:

1. The UI selects a saved preset.
2. `PresetStore.prompt_path(preset_id, 0)` retrieves the best-ranked saved prompt.
3. The engine loads that engine-specific prompt file.
4. `engine.synthesize()` generates the requested text at the selected speed.
5. The WAV is written to `data/outputs/` and returned to the UI.

No search or evaluation is performed during ordinary generation. The saved prompt is reused directly.

## Engine boundary

The engine protocol in `engines/base.py` is deliberately small:

```python
prepare_prompt(ref_audio, ref_text) -> Prompt
synthesize(prompt, text, speed=1.0, fast=False) -> Audio
save_prompt(prompt, path)
load_prompt(path) -> Prompt
```

The rest of Mimic does not need to know how a model encodes a prompt or what its internal tensor format is. `engines/omnivoice.py` adapts OmniVoice, chooses CUDA/MPS/CPU, uses fewer inference steps for search, and persists the model-specific prompt. A future engine can implement the same protocol and reuse the audio, selection, evaluation, preset, and UI layers.

## Storage layout

Mimic keeps queryable metadata in SQLite and binary artifacts on disk:

```text
data/
├── mimic.db                 # presets, clips, prompts, scores, warnings
├── outputs/                 # generated WAV files
└── presets/<preset-id>/
    ├── clips/
    │   ├── 00_prompt.wav
    │   └── 01_heldout.wav
    ├── prompt/
    │   ├── omnivoice_0.pt   # best prompt
    │   ├── omnivoice_0.json # reference text and duration
    │   └── ...              # other retained prompts
    └── preview.wav
```

`PresetStore` owns the SQLite schema and file paths. The `presets`, `clips`, and `prompts` tables let the UI list voices and inspect scores without loading audio or model objects. Foreign keys cascade metadata deletion; the preset directory is removed separately.

## UI and CLI relationship

The Gradio UI in `ui/app.py` is a thin client over the same pipeline:

- **Create** calls `build_voice()` and displays progress, preview, scores, and warnings;
- **Voices** reads saved rows from `PresetStore` and supports refresh/delete;
- **Speak** calls `generate()` with a saved prompt.

The CLI exposes smaller diagnostic pieces:

- `mimic segment` is useful for checking whether a recording produces sensible clips and transcripts;
- `mimic eval` scores an existing generated WAV against explicitly supplied real WAV files;
- `mimic ui` launches the same Gradio app as `make run`.

## Testing and extension points

The test suite focuses on deterministic logic such as segmentation, calibration, pure scoring behavior, and preset storage. Model downloads and full inference are intentionally not required for the normal unit-test path.

When changing the harness, the safest seams are:

1. add or adjust a pure function in `audio/`, `selection/`, or `eval/`;
2. test it without loading a model;
3. keep engine-specific behavior behind `Engine`;
4. preserve held-out isolation;
5. update the progress messages and stored metadata if the user-visible workflow changes.

## Current limitations

- English-only transcription and probe text.
- OmniVoice is the only working engine; Qwen3 is not wired as a complete backend.
- The quality report is heuristic and currently warns rather than blocking most poor recordings.
- Copy detection is not implemented (`copy_penalty` remains zero).
- The match percentage is per-user calibration, not a cross-user benchmark.
- Per-user LoRA training and the hypernetwork idea described in the architecture notes are planned or exploratory, not part of the current harness.
