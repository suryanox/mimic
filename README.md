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

```text
               +-----------------------------------------------+
               |                  7. GENERATE                  |
               |      SEND to OmniVoice: new text + speed      |
               |   + saved #1 reference (audio + transcript)   |
               |           GET: WAV in data/outputs/           |
               |       32 steps. No search, no training.       |
              ++-----------------------------------------------++
              |                     6. SAVE                     |
              |     SEND: best reference + a fixed greeting     |
              |                GET: preview audio               |
              |         Score it: WavLM, Whisper, UTMOS         |
              |        Match % = compared with how alike        |
              |      your held-out clips are to each other      |
              |            You keep it or discard it.           |
            +-+-------------------------------------------------+-+
            |                       5. RANK                       |
            |      score = similarity - 0.5 x word error rate     |
            |             Top 3 references are stored.            |
     +------+-----------------------------------------------------+------+
     |                4. TEST  (for each shortlisted clip)               |
     |   SEND to OmniVoice: clip audio + its transcript + test sentence  |
     |                GET: cloned audio (16 steps, faster)               |
     |    Voice check: cloned audio -> WavLM -> compare with held-out    |
     |   Word check:  cloned audio -> Whisper -> compare with sentence   |
     |                3 sentences (Quick) or 6 (Thorough)                |
    ++-------------------------------------------------------------------++
    |                             3. SHORTLIST                            |
    |                  SEND to WavLM: each reference clip                 |
    |        GET: a voice embedding (numbers describing the voice)        |
    |      Keep the clips closest to the average (cosine similarity)      |
    |                    Max 5 (Quick) or 10 (Thorough)                   |
  +-+---------------------------------------------------------------------+-+
  |                           2. CUT + TRANSCRIBE                           |
  |        librosa cuts at pauses into clips of about 3 to 10 seconds       |
  |       SEND to Whisper: each clip's audio (16 kHz)   GET: its text       |
  |     Every 3rd clip is HELD OUT: used to judge, never as a reference,    |
  |             so copying one clip is not enough to score well             |
+-+-------------------------------------------------------------------------+-+
|                              1. YOUR RECORDING                              |
|                           2 to 3 minutes of speech                          |
|               Checked for length, noise, silence and clipping               |
+-----------------------------------------------------------------------------+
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
