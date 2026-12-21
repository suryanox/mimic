# Architecture

## Overview

```mermaid
flowchart LR
    subgraph Engines
        ENG["engines/<br/>Engine protocol"]
        OV["OmniVoice<br/>(built)"]
        QW["Qwen3-TTS<br/>(stub)"]
        ENG --- OV
        ENG --- QW
    end

    UI["ui/<br/>Gradio app"] --> PIPE["pipeline.py<br/>build_voice, generate"]
    PIPE --> AUDIO["audio/<br/>quality checks, segmentation"]
    PIPE --> SEL["selection/<br/>candidates, prompt search"]
    PIPE --> EVAL["eval/<br/>similarity, WER, naturalness, calibration"]
    PIPE --> PRE["presets/<br/>SQLite store"]
    PIPE --> ENG
    SEL --> ENG
    SEL --> EVAL
    PRE --> DATA[("data/mimic.db<br/>data/presets/ files")]
```

## Pipeline

```mermaid
flowchart TD
    A["Record or upload 2-3 min of the script"] --> B["Quality check"]
    B -->|too short or too noisy| A
    B --> C["Split on pauses, transcribe each clip with Whisper"]
    C --> D{"Interleave"}
    D --> E["Prompt clips"]
    D --> F["Held-out clips<br/>(scoring only, never a prompt)"]
    F --> G["Measure your own-voice ceiling<br/>(held-out vs held-out)"]
    E --> H["Keep the clips closest to the centroid of your voice"]
    H --> I["For each candidate: encode as a prompt,<br/>synthesize probe sentences"]
    I --> J["Score vs held-out audio:<br/>speaker similarity and word errors"]
    F --> J
    J --> K["Rank, keep the top 3 prompts"]
    K --> L["Render a preview with the best prompt<br/>and score it (match %, WER, naturalness)"]
    G --> L
    L --> M{"Good enough?"}
    M -->|no| A
    M -->|yes| N["Save voice as a preset"]
    N --> O["Speak: preset + text, wav out"]
    K -.->|planned| P["Train a per-user LoRA, keep it only if it<br/>beats the best prompt on held-out audio"]
    P -.-> N
```

## How we do it

1. **Record.** The user reads a fixed script (about 2.5 minutes) into the app, or uploads a recording.
2. **Prepare.** The recording is checked for length, noise, and clipping, split on pauses into 3-10 second clips, and each clip is transcribed. Every third clip is held out.
3. **Search.** Held-out clips are never used as prompts. The remaining clips are candidate voice prompts. Each candidate is encoded by the TTS model and used to speak a few fixed test sentences.
4. **Score.** Each output is scored against the held-out real clips: speaker similarity (WavLM speaker-verification embedding) and word error rate (Whisper). The best prompts are kept.
5. **Calibrate.** Raw similarity means little on its own, so we measure how similar the user's own clips are to each other (the ceiling) and report the clone as a percentage of that.
6. **Preview and save.** The user hears the clone, tries their own sentences, and saves or discards it. A saved voice is a set of rows in SQLite (scores, ranked prompts, clip transcripts) plus a folder of audio and encoded prompts, reused for any text.

The TTS model (OmniVoice) is used as is, behind a small `Engine` interface, so other models can be swapped in and compared with the same scoring.

## What is novel

We do not train a new voice model. The contribution is how a short, noisy recording is turned into a good, measurably checked voice.

| Idea | Status |
|---|---|
| **Closed-loop prompt search on the user's own recording.** Instead of using one arbitrary clip as the reference, try many and keep the one that sounds most like the user. | Built. Choosing prompts by synthesizing test sentences is already published, so this is an application, not a new method. |
| **Scoring against held-out real audio.** The user's own unused clips are the ground truth, so a clone that merely copies its prompt cannot score well. | Built. |
| **Per-user calibration.** A voice is scored as a fraction of how consistent the user already is, not by a raw number. | Built. Without a bank of other speakers (`data/impostors/`) the floor is unavailable and the score is relative to the ceiling only. |
| **Gated per-user LoRA.** Use the full recording to fine-tune a small adapter, and ship it only if it beats the best prompt on held-out audio. | Planned. |
| **Hypernetwork-generated LoRA.** Predict adapter weights from the full recording in one pass, with no per-user training. | Idea only. Needs GPU training. Not checked against the literature, so novelty is unverified. |

Numbers are from the user's own recording, so they are only comparable between candidates for the same user, not with published benchmark scores.
