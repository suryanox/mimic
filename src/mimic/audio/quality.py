"""Recording quality checks: noise, clipping, silence, loudness."""

from __future__ import annotations

from dataclasses import dataclass

from mimic.types import Audio


@dataclass
class QualityReport:
    snr_db: float
    clipping_ratio: float
    silence_ratio: float
    loudness_lufs: float
    ok: bool
    warnings: list[str]


def check(audio: Audio) -> QualityReport:
    raise NotImplementedError
