"""Speaker similarity via speaker-verification embeddings."""

from __future__ import annotations

import numpy as np

from mimic.types import Audio


def embed(audio: Audio) -> np.ndarray:
    """L2-normalized speaker embedding (WavLM-based ECAPA-TDNN or equivalent)."""
    raise NotImplementedError


def cosine(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))


def similarity(generated: Audio, references: list[Audio]) -> float:
    """Mean cosine similarity of `generated` to held-out real references."""
    raise NotImplementedError
