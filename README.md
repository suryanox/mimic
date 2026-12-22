# mimic

Mimic is a local voice-cloning harness.

## In one minute

```text
record → check and split → hold some clips out → try voice prompts
      → score against held-out audio → preview → save → generate speech
```

The important idea is the closed loop: Mimic does not blindly trust the first recording or the first reference clip. It tests several candidates and uses the held-out part of your own recording as the evaluation target.

The detailed explanation is in [docs/HARNESS.md](docs/HARNESS.md). It covers the full run, the evaluation logic, storage, the UI, the CLI, and extension points. The shorter system diagram is in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Quick start

```bash
make run        # create .venv, install dependencies, and launch the UI
make test       # run the test suite
make distclean  # remove the virtual environment and caches
```

Requirements: Python 3.11+ (`brew install python@3.12`). The UI opens at http://127.0.0.1:7860.

The first run may download the speech, transcription, and evaluation models. In the UI:

1. Read the recording script at a relaxed pace, or upload a similar 2–3 minute recording.
2. Give the voice a name and choose **Quick** or **Thorough** search.
3. Listen to the preview and try a sentence of your own.
4. Save the voice if it sounds right. Saved voices are available from **Speak**.

## Useful commands

```bash
mimic ui                             # launch the Gradio UI
mimic segment recording.wav         # inspect quality, clips, and transcripts
mimic segment recording.wav --out clips --no-transcribe
mimic eval generated.wav --text "..." --real heldout-1.wav heldout-2.wav
```

## Scope and limitations

- English is the supported language today.
- The first engine is OmniVoice; the Qwen3 adapter is a stub.
- A match percentage is relative to the consistency of the same recording, not a universal benchmark score.
- Naturalness is optional because its model may need a network download; if it fails, the build continues without it.
- The planned per-user LoRA path is not implemented yet.
