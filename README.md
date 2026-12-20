# mimic

AI voice cloning and realistic speech generation, powered by your own voice.

English only for now. Record a short script, preview the clone, save it as a preset, then generate speech from any text.

## How it works

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the full plan and [docs/RESEARCH.md](docs/RESEARCH.md) for the reasoning.

## Quick start

```
make run        # first time: creates .venv, installs everything, then launches the UI
make test       # run the tests
make distclean  # full reset (removes .venv)
```

Needs Python 3.11+ (`brew install python@3.12`). The UI opens at http://127.0.0.1:7860.

The recording script is in `scripts/recording_script.txt`. Command-line tools: `mimic segment`, `mimic eval`.