# Mimic

Mimic is a local app that turns a short recording of your voice into a reusable text-to-speech voice.

You record yourself once, Mimic tests which parts of that recording work best with the speech model, and then you can type text and hear it in your voice. Your recordings and saved voices stay on your computer.

## What it looks like

Here is a short walkthrough of the real UI. It only switches tabs and types demo text; it does not record or generate audio.

![Mimic UI walkthrough](assets/mimic-ui.gif)

## Start it

Requirements: Python 3.11+.

```bash
make run
```

This creates the virtual environment, installs the dependencies, and opens the Gradio app at `http://127.0.0.1:7860`.

The first run may download the speech, transcription, and evaluation models. That can take a few minutes.

## The simple workflow

### 1. Record

Open the **Create** tab. Read the supplied script at a relaxed pace for about two to three minutes, or upload a similar recording. Give the voice a name and choose **Quick** or **Thorough**.

### 2. Let Mimic find a good reference

Mimic does not blindly use the first few seconds of your recording. It cuts the recording into short clips, checks them, and tries several clips as references for the speech model.

### 3. Listen and decide

The app creates a preview, shows a few measurements, and lets you type a sentence to try. Save the voice if it sounds good, or discard it and record again.

### 4. Use the voice

Open **Speak**, choose a saved voice, type what it should say, and generate a WAV file. You can change the speaking speed.

## How the pipeline works

```text
your recording
      ↓
quality check and split into short clips
      ↓
transcribe each clip
      ↓
keep some clips for testing; use the rest as candidate references
      ↓
try each candidate with the speech model
      ↓
compare the generated audio with your held-out clips
      ↓
keep the best reference, make a preview, and let you save it
      ↓
saved voice + typed text → generated speech
```

More concretely:

1. Mimic checks the recording for length, noise, silence, and clipping.
2. It splits speech into clips of roughly three to ten seconds and transcribes each clip with Whisper.
3. It marks about one third of the clips as **held out**. Those clips are never used to create a voice prompt.
4. The remaining clips become candidate references. Mimic tries the candidates with a few fixed probe sentences.
5. Each generated probe is scored against the held-out recordings using speaker similarity and word error rate.
6. The best candidate becomes the preview voice. You can test your own sentence, save the voice, and use it later.

## What the harness means

The word “harness” describes the testing loop around the speech model. Mimic is not training a new speech model from scratch. It is testing how to use an existing model well for one person.

The important protection is the held-out audio:

- **Prompt clips** are allowed to influence the generated voice.
- **Held-out clips** are kept separate and are used only for evaluation.

That separation answers a useful question: does the generated voice sound like the speaker in general, or did it only copy the one clip it was given?

The match percentage is calibrated against the consistency of the same recording. It is not a universal voice-cloning score and should not be compared with numbers from another person or another system. Word error rate measures whether the model said the intended words. Naturalness is optional and may be unavailable if its model is not installed.

## Is there anything novel?

Mimic does not claim a new voice-synthesis model. The practical idea is the workflow:

- test several references instead of trusting one arbitrary clip;
- score them against recordings that were not used as prompts;
- calibrate the result against the speaker’s own recording;
- let the user hear and reject the result before saving it.

That makes the result easier to inspect than “record once, run the model, hope it sounds right.” The novelty, if any, is in this product-level evaluation loop, not in inventing a new TTS architecture.

## What is stored locally

Mimic stores saved voice metadata in `data/mimic.db` and audio/prompt files under `data/presets/`. The app does not require a hosted account or a remote voice service.

## Current limits

- English is the supported language.
- OmniVoice is the working speech engine. The Qwen3 adapter is only a stub.
- A quiet, clear recording gives better results than a noisy or clipped one.
- The first run may download large models.
- The planned per-user LoRA training path is not implemented.

## Development

```bash
make test       # run the tests
make clean      # remove Python caches
make distclean  # remove caches and the virtual environment
```
