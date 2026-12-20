# mimic

AI voice cloning and realistic speech generation, powered by your own voice.

English only for now. Record a short script, preview the clone, save it as a preset, then generate speech from any text.

## How it works

1. **Record**: the user reads a fixed script (2-3 min), live in the app.
2. **Analyze**: slice the recording into candidate clips, extract features, run quality checks.
3. **Select**: closed-loop prompt search. Synthesize probe sentences from each candidate and score them against held-out real audio.
4. **Preview and save**: play the clone with a similarity score, then save it as a preset.
5. **Generate**: pick a preset, paste a script, get audio.
6. **Optional**: per-user LoRA, kept only if it beats the best prompt on held-out audio.

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the full plan and [docs/RESEARCH.md](docs/RESEARCH.md) for the reasoning.

## Layout

```
src/mimic/
  audio/       load/save, resample, segmentation, quality checks, feature extraction
  engines/     TTS engine interface + OmniVoice / Qwen3-TTS adapters
  eval/        speaker similarity, WER, naturalness, ceiling/floor calibration
  selection/   prompt search (candidates -> probe synthesis -> score -> pick)
  presets/     preset storage (prompts, profile, metadata)
  ui/          Gradio UI: record, preview, presets, generate
scripts/       recording scripts (text the user reads)
tests/
data/          local recordings, presets, outputs (gitignored)
```

## Build order

1. Evaluation harness (`eval/`)
2. Engine adapters (`engines/`)
3. Prompt search (`selection/`)
4. Presets (`presets/`)
5. Gradio UI (`ui/`)
6. Optional LoRA tier

## Status

Scaffold only. Nothing implemented yet.
