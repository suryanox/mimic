# Mimic

A local app that clones your voice. Record yourself, then type text and hear it in your voice. Recordings and saved voices stay on your machine.

## Run it

Needs Python 3.11, 3.12 or 3.13.

```bash
make run
```

Open `http://127.0.0.1:7860`. The first run downloads the models, so it takes a few minutes.

1. **New voice**: record or upload 2 to 3 minutes of speech, then save the voice if the preview sounds right.
2. **Generate**: pick the voice, type text, get a WAV file.

## How it works

No model is trained. Mimic finds the clip of your voice that works best as a reference for an existing model.

### Build a voice

```mermaid
sequenceDiagram
    actor You
    participant Mimic
    participant Whisper
    participant WavLM
    participant OmniVoice

    You->>Mimic: Recording
    Mimic->>Whisper: Clips
    Whisper-->>Mimic: Transcripts
    Mimic->>WavLM: Reference clips
    WavLM-->>Mimic: Voice embeddings
    Note over Mimic: Shortlist

    loop Each shortlisted clip
        Mimic->>OmniVoice: Clip + transcript + test sentence
        OmniVoice-->>Mimic: Cloned audio
        Mimic->>WavLM: Cloned + held-out audio
        WavLM-->>Mimic: Voice embeddings
        Mimic->>Whisper: Cloned audio
        Whisper-->>Mimic: Text
    end

    Note over Mimic: Rank
    Mimic-->>You: Preview
    You->>Mimic: Save or discard
```

### Generate speech

```mermaid
sequenceDiagram
    actor You
    participant Mimic
    participant OmniVoice

    You->>Mimic: New text + speed
    Mimic->>OmniVoice: Saved reference + transcript + text
    OmniVoice-->>Mimic: Audio
    Mimic-->>You: WAV file
```

- **Held out:** every third clip is never used as a reference (so copying one clip is not enough to score well).
- **Shortlist:** the clips closest to your average voice embedding (5 for Quick, 10 for Thorough).
- **Rank:** `similarity - 0.5 × word error rate`.

## The harness

The harness is the test loop around the model (shortlist, test and rank).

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

## How OmniVoice works

It is a text-to-speech model that copies a voice from a short reference clip and its transcript, without training on you.
Speech is represented as audio tokens: the model starts with the new part hidden and fills it in over several steps (16 in testing, 32 for final audio), guided by your text and reference.

## What is stored

SQLite (`data/mimic.db`) holds three tables: `presets` (each voice, its status and scores), `prompts` (the top 3 references and scores) and `clips` (transcripts, timings, held-out flag).
Audio and encoded references are files in `data/presets/<id>/`, and the database keeps their paths. A new voice starts as a draft and is marked saved when you keep it.

## Limits

English only. OmniVoice is the only working engine (Qwen3 is a stub).

## Development

```bash
make test       # run tests
make clean      # remove caches
make distclean  # remove caches and the virtualenv
```
