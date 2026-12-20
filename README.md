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

## Status

Working end to end (untested on real audio): record or upload, quality check, segment and transcribe, prompt search on OmniVoice, preview with scores, save presets, generate speech. Gradio UI wired.
Still stubs: Qwen3-TTS engine, voice-profile features, LoRA tier.

## Quick start

```
make run        # first time: creates .venv, installs everything, then launches the UI
make test       # run the tests
make distclean  # full reset (removes .venv)
```

Needs Python 3.11+ (`brew install python@3.12`). The UI opens at http://127.0.0.1:7860.

The recording script is in `scripts/recording_script.txt`. Command-line tools: `mimic segment`, `mimic eval`.