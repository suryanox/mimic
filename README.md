# Mimic

A local app that clones your voice. Record yourself, then type text and hear it in your voice. Recordings and saved voices stay on your machine.

## Run it

Needs Python 3.11, 3.12 or 3.13.

```bash
make run
```

Open `http://127.0.0.1:7860`. The first run downloads the models, so it takes a few minutes.

1. **Create**: record or upload 2 to 3 minutes of speech, then save the voice if the preview sounds right.
2. **Speak**: pick the voice, type text, get a WAV file.

## How it works

No model is trained. Mimic finds the clip of your voice that works best as a reference for an existing model. Read from the bottom up.

```mermaid
flowchart BT
    A["<b>1 · YOUR RECORDING</b><br/>2 to 3 minutes of speech<br/>Checked for length, noise, silence and clipping"]
    B["<b>2 · CUT + TRANSCRIBE</b><br/>librosa cuts at pauses into clips of about 3 to 10 seconds<br/>Send to Whisper: clip audio (16 kHz). Get: its text<br/>Every 3rd clip is held out to judge, never used as a reference,<br/>so copying one clip is not enough to score well"]
    C["<b>3 · SHORTLIST</b><br/>Send to WavLM: each reference clip. Get: a voice embedding<br/>Keep the clips closest to the average (cosine similarity)<br/>Max 5 (Quick) or 10 (Thorough)"]
    D["<b>4 · TEST each shortlisted clip</b><br/>Send to OmniVoice: clip audio + transcript + test sentence<br/>Get: cloned audio (16 steps)<br/>Voice check: WavLM compares it with held-out clips<br/>Word check: Whisper text is compared with the sentence<br/>3 sentences (Quick) or 6 (Thorough)"]
    E["<b>5 · RANK</b><br/>similarity - 0.5 x word error rate<br/>Top 3 references stored"]
    F["<b>6 · SAVE</b><br/>Best reference reads a fixed greeting<br/>Scored by WavLM, Whisper, UTMOS<br/>Match % is relative to how alike your held-out clips are<br/>You keep or discard it"]
    G["<b>7 · GENERATE</b><br/>Send to OmniVoice: new text + speed + top reference<br/>Get: WAV in data/outputs/ (32 steps, no search or training)"]
    A --> B --> C --> D --> E --> F --> G
```

## The harness

The harness is the test loop around the model (steps 2 to 5).

| Job | Tool |
| --- | --- |
| Speech generation | OmniVoice (`k2-fsa/OmniVoice`) |
| Transcription | Whisper (`openai/whisper-small.en`) |
| Voice similarity | WavLM (`microsoft/wavlm-base-plus-sv`) against the held-out clips |
| Word error rate | `jiwer` |
| Naturalness (preview only, optional) | UTMOS |
| UI | Gradio |
| Storage | SQLite (`data/mimic.db`) and files in `data/presets/` |

| Mode | Clips tested (max) | Sentences per clip |
| --- | --- | --- |
| Quick | 5 | 3 |
| Thorough | 10 | 6 |

The match percentage is relative to how consistent your own held-out clips are. It is not comparable across people or systems.

## Limits

English only. OmniVoice is the only working engine (Qwen3 is a stub).

## Development

```bash
make test       # run tests
make clean      # remove caches
make distclean  # remove caches and the virtualenv
```
