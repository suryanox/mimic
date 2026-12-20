"""Intelligibility: Whisper transcription and word error rate."""

from __future__ import annotations

import re

from mimic.audio.io import resample
from mimic.types import Audio

ASR_MODEL = "openai/whisper-small.en"
SAMPLE_RATE = 16_000

_pipe = None


def _asr():
    global _pipe
    if _pipe is None:
        from transformers import pipeline

        _pipe = pipeline("automatic-speech-recognition", model=ASR_MODEL)
    return _pipe


def transcribe(audio: Audio) -> str:
    a = resample(audio, SAMPLE_RATE)
    out = _asr()({"raw": a.samples, "sampling_rate": SAMPLE_RATE}, chunk_length_s=30)
    return out["text"].strip()


def normalize_text(text: str) -> str:
    """Lowercase, drop punctuation (keep apostrophes), collapse whitespace."""
    text = re.sub(r"[^a-z0-9' ]+", " ", text.lower())
    return re.sub(r"\s+", " ", text).strip()


def wer(audio: Audio, expected_text: str) -> float:
    import jiwer

    reference = normalize_text(expected_text)
    hypothesis = normalize_text(transcribe(audio))
    if not reference:
        raise ValueError("expected_text is empty after normalization")
    return float(jiwer.wer(reference, hypothesis))
