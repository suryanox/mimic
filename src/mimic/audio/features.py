"""Voice profile: timbre embeddings plus prosody statistics."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from mimic.types import Clip


@dataclass
class VoiceProfile:
    embedding_centroid: np.ndarray
    embedding_spread: float  # mean distance of clip embeddings to the centroid
    f0_mean_hz: float
    f0_range_hz: tuple[float, float]
    speaking_rate_wps: float  # words per second
    mean_pause_s: float
    energy_mean_db: float


def extract_profile(clips: list[Clip]) -> VoiceProfile:
    raise NotImplementedError
