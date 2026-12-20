"""Intelligibility: Whisper transcription + word error rate."""

from __future__ import annotations

from mimic.types import Audio


def wer(audio: Audio, expected_text: str) -> float:
    raise NotImplementedError
