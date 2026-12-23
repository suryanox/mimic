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

Read from the bottom up.

```text
                  /\
                 /  \
                / SAVE \
               /--------\
              /   RANK   \
             /------------\
            /     TEST     \
           /----------------\
          /    SHORTLIST     \
         /--------------------\
        /   CUT + TRANSCRIBE   \
       /------------------------\
      /      YOUR RECORDING      \
     /____________________________\
```

No model is trained. Mimic finds the clip of your voice that works best as a reference for an existing model.

1. **Your recording**: checked for length, noise, silence and clipping.
2. **Cut + transcribe**: `librosa` splits it at pauses into clips of about 3 to 10 seconds, and Whisper (`small.en`) transcribes them. Every third clip is **held out** and never used as a reference (so a clone is judged on sounding like you, not on copying one clip).
3. **Shortlist**: the remaining clips that sound most like your average voice are kept (WavLM embeds each clip, and the closest to the average by cosine similarity win: 5 for Quick, 10 for Thorough).
4. **Test**: OmniVoice clones from each shortlisted clip and reads the same fixed sentences.
5. **Rank**: each clip gets `similarity - 0.5 × word error rate`. The top 3 are stored.
6. **Save**: the best one makes a preview. You keep it or discard it.
7. **Generate**: type new text and get a WAV (the saved #1 reference and your text go to OmniVoice, with no new search or training).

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
