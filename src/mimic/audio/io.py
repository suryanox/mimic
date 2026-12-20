"""Load, save and resample audio."""

from __future__ import annotations

from pathlib import Path

from mimic.types import Audio


def load(path: str | Path, sample_rate: int | None = None) -> Audio:
    """Load a file as mono float32, optionally resampled."""
    raise NotImplementedError


def save(audio: Audio, path: str | Path) -> None:
    raise NotImplementedError
