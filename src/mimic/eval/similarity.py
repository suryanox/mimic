"""Speaker similarity via a WavLM-based speaker-verification model.

Uses microsoft/wavlm-base-plus-sv (x-vector head) for easy setup. Papers such as OmniVoice use a
different WavLM-large + ECAPA-TDNN checkpoint, so absolute numbers here are NOT comparable to
published SIM scores. Compare candidates against each other, and against the per-user
calibration in `calibration.py`.
"""

from __future__ import annotations

import numpy as np

from mimic.audio.io import resample
from mimic.types import Audio

MODEL_ID = "microsoft/wavlm-base-plus-sv"
SAMPLE_RATE = 16_000

_state: tuple | None = None


def _load() -> tuple:
    global _state
    if _state is None:
        import torch
        from transformers import AutoFeatureExtractor, WavLMForXVector

        extractor = AutoFeatureExtractor.from_pretrained(MODEL_ID)
        model = WavLMForXVector.from_pretrained(MODEL_ID).eval()
        _state = (torch, extractor, model)
    return _state


def embed(audio: Audio) -> np.ndarray:
    """L2-normalized speaker embedding."""
    torch, extractor, model = _load()
    a = resample(audio, SAMPLE_RATE)
    inputs = extractor(a.samples, sampling_rate=SAMPLE_RATE, return_tensors="pt", padding=True)
    with torch.no_grad():
        emb = model(**inputs).embeddings
    emb = torch.nn.functional.normalize(emb, dim=-1)
    return emb[0].cpu().numpy()


def cosine(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))


def embed_many(audios: list[Audio]) -> list[np.ndarray]:
    return [embed(a) for a in audios]


def similarity_to_embeddings(generated: Audio, ref_embeddings: list[np.ndarray]) -> float:
    """Mean cosine similarity to precomputed reference embeddings (avoids re-embedding refs)."""
    if not ref_embeddings:
        raise ValueError("need at least one reference clip")
    g = embed(generated)
    return float(np.mean([cosine(g, r) for r in ref_embeddings]))


def similarity(generated: Audio, references: list[Audio]) -> float:
    """Mean cosine similarity of `generated` to held-out real references."""
    return similarity_to_embeddings(generated, embed_many(references))
