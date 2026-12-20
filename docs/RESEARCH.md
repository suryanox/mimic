# Research notes

Short record of why the design looks the way it does. Numbers are from each paper's own evaluation, so they are indicative, not directly comparable.

## Approaches reviewed

- **SV2TTS (Real-Time-Voice-Cloning):** speaker encoder -> Tacotron 2 -> vocoder. Needed thousands of training speakers. Outdated; used only as background.
- **OmniVoice (k2-fsa):** single diffusion-LM-style model, clones from reference audio + transcript with no training, supports saving the encoded prompt. Qwen3-0.6B backbone. Recommends a 3-10 s reference. arXiv 2604.00688.
- **Qwen3-TTS:** 3-second cloning, Apache 2.0, Base models usable for fine-tuning. arXiv 2601.15621.
- **ElevenLabs:** instant cloning (conditioning only, ~1-2 min audio) vs professional cloning (fine-tune, 30-180 min).

## Key findings

1. **Prompt choice matters a lot.** Turetzky & Adi (Oct 2026): which clip you cut from a longer recording changes WER, naturalness and similarity. Probe synthesis (a dozen test sentences per candidate) nearly matches the best learned selector. Models mostly agree on which prompt gives the highest similarity, so selection should transfer across engines.
2. **Fine-tuning can beat prompting, but not always.** LoRP-TTS: one sample + ~100 LoRA steps improved similarity. Residual adapters: 1 min of data beat zero-shot. A 2026 LoRA study: homogeneous training audio gave limited gains or degradation. So any adapter must be gated by a held-out score.
3. **Prompt-only models underuse long audio.** Multi-reference / multi-scale prompt architectures close the gap to fine-tuning but need custom training. Out of scope for v1.
4. **Voice factors:** modern codecs split content / prosody / timbre. Timbre is usually a time-invariant speaker embedding (e.g. CAM++). We use this idea only for evaluation and profile features, not for training a codec.
5. **Apple Silicon:** mlx-audio supports OmniVoice and Qwen3-TTS.

## Evaluation

- Similarity: cosine of speaker-verification embeddings (WavLM-based ECAPA-TDNN, as in the OmniVoice paper).
- Intelligibility: Whisper WER.
- Naturalness: UTMOS.
- Calibrate per user: ceiling = real vs real, floor = user vs impostors.
