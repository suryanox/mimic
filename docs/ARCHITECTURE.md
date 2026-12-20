# Architecture

## Principles

- Engine-agnostic: every TTS model sits behind one interface (`Engine`). The evaluation harness and prompt search never import a specific model.
- Measure first: nothing ships without a held-out score (similarity, WER, naturalness).
- Local first: runs on-device (Apple Silicon via MLX where possible). Single Python process with a Gradio UI.

## Overview

```mermaid
flowchart LR
    UI["ui/ (Gradio)"]

    subgraph Core
        AUDIO["audio/<br/>segment, quality, features"]
        SEL["selection/<br/>prompt search"]
        EVAL["eval/<br/>similarity, WER, UTMOS, calibration"]
        PRE["presets/<br/>store"]
    end

    subgraph Engines
        ENG["engines/base.py<br/>Engine protocol"]
        OV["OmniVoice"]
        QW["Qwen3-TTS"]
    end

    DATA[("data/presets")]

    UI --> AUDIO
    UI --> SEL
    UI --> PRE
    UI -->|generate| ENG
    AUDIO --> EVAL
    SEL --> ENG
    SEL --> EVAL
    PRE --> DATA
    ENG --- OV
    ENG --- QW
```

## Pipeline

```mermaid
flowchart TD
    A["Record script (UI)"] --> B["Normalize + quality checks"]
    B -->|fails checks| A
    B --> C["Segment into 3-10 s clips"]
    C --> D{"Split clips"}
    D --> E["Prompt pool"]
    D --> F["Held-out set<br/>(scoring only, never a prompt)"]
    E --> G["Build candidate prompts"]
    G --> H["Probe synthesis per candidate (engine)"]
    H --> I["Score vs held-out:<br/>similarity, WER, naturalness, copy penalty"]
    F --> I
    I --> J["Rank, pick best prompt(s)"]
    J --> K["Preview in UI"]
    K -->|not good enough| A
    K -->|good enough| L["Save preset"]
    L --> M["Generate: preset + text -> engine -> wav"]
    J -.->|optional| N["Train LoRA, keep only if it beats best prompt on held-out"]
    N -.-> L
```

## Components

### audio/
- `io.py`: load/save/resample to the engine's sample rate (OmniVoice: 24 kHz).
- `segment.py`: split by silence/VAD into 3-10 s clips aligned to the script text.
- `quality.py`: SNR, clipping, silence ratio, loudness. Reject or warn.
- `features.py`: voice profile: per-clip speaker embeddings (centroid + spread), F0 stats, speaking rate, pauses, energy.

### engines/
- `base.py`: `Engine` protocol: `prepare_prompt(audio, text) -> Prompt`, `synthesize(prompt, text) -> Audio`.
- `omnivoice.py`: first engine (MLX on Apple Silicon, PyTorch/MPS fallback).
- `qwen3.py`: challenger engine.

### eval/
- `similarity.py`: speaker verification embedding cosine (WavLM-based ECAPA-TDNN, same family used in the OmniVoice paper).
- `intelligibility.py`: Whisper WER.
- `naturalness.py`: UTMOS.
- `calibration.py`: per-user ceiling (real vs real) and floor (user vs impostor bank). Report clone quality as a fraction between floor and ceiling.
- `report.py`: one-call report for a clone.

### selection/
- `candidates.py`: build candidate prompts (single clips, short concatenations).
- `probe.py`: probe sentence set (varied lengths, questions, digits).
- `search.py`: score every candidate, return ranked list.

### presets/
- `store.py`: a preset is a directory: `prompt` (engine-specific), `clips/`, `profile.json`, `scores.json`, optional `adapter/` (LoRA).

### ui/
- `app.py`: Gradio app with tabs: Record (script reader + mic), Preview (play clone + scores), Presets (list/save/delete), Generate (preset + text -> audio). Calls the Python modules directly; no separate server.

## Held-out discipline

Reserve part of the recording that is never used as a prompt. All similarity scores are computed against it. Also penalize outputs that nearly duplicate a prompt clip.

## Optional tier: LoRA

Train a small adapter on the full recording. Keep it only if held-out similarity beats the best prompt from `selection/`.

## Open questions

- OmniVoice weights license (tokenizer has its own license). Check before shipping.
- LoRA training speed and tooling on Apple Silicon (unverified).
- Final recording script: needs full English phoneme coverage plus style variety. See `scripts/`.
