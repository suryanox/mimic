"""Core data types shared across modules."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np


@dataclass
class Audio:
    """Mono waveform, float32 in [-1, 1]."""

    samples: np.ndarray
    sample_rate: int

    @property
    def duration(self) -> float:
        return len(self.samples) / self.sample_rate


@dataclass
class Clip:
    """A slice of the user's recording with its transcript."""

    audio: Audio
    text: str
    start: float = 0.0  # seconds into the source recording
    end: float = 0.0
    held_out: bool = False  # held-out clips are never used as prompts


@dataclass
class Scores:
    """Metrics for one generated sample or one candidate prompt."""

    similarity: float | None = None  # cosine vs held-out real audio
    wer: float | None = None
    naturalness: float | None = None  # UTMOS
    copy_penalty: float = 0.0
    extra: dict[str, float] = field(default_factory=dict)


@dataclass
class PresetRef:
    id: str
    name: str
    path: Path
