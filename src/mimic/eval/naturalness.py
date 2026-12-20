"""Naturalness: predicted MOS via UTMOS (SpeechMOS, loaded through torch.hub)."""

from __future__ import annotations

from mimic.audio.io import resample
from mimic.types import Audio

SAMPLE_RATE = 16_000

_predictor = None


def utmos(audio: Audio) -> float:
    """Predicted MOS, roughly 1 (bad) to 5 (great)."""
    global _predictor
    import torch

    if _predictor is None:
        _predictor = torch.hub.load(
            "tarepan/SpeechMOS:v1.2.0", "utmos22_strong", trust_repo=True
        )
    a = resample(audio, SAMPLE_RATE)
    wave = torch.from_numpy(a.samples).unsqueeze(0)
    with torch.no_grad():
        return float(_predictor(wave, SAMPLE_RATE).mean().item())
