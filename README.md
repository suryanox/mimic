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

Built but not yet run on real audio: audio I/O, quality checks, segmentation, the evaluation harness (similarity, WER, UTMOS, calibration), and the `mimic eval` / `mimic segment` commands.
Still stubs: engines, prompt search, presets, UI wiring.

## Quick start

```
python -m venv .venv && source .venv/bin/activate
pip install -e ".[eval,dev]"
pytest
mimic segment my_recording.wav --out data/clips   # quality check, split, transcribe
mimic eval generated.wav --text "what it should say" --real a.wav b.wav c.wav
```

The recording script is in `scripts/recording_script.txt`.