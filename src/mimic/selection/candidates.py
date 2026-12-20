"""Build candidate prompts from non-held-out clips."""

from __future__ import annotations

import numpy as np

from mimic.audio.io import concat
from mimic.types import Clip


def build_candidates(
    clips: list[Clip], min_s: float = 3.0, max_s: float = 10.0
) -> list[list[Clip]]:
    """Single clips with a transcript and a length the engine handles well.

    OmniVoice recommends 3-10 s references. Segmentation already caps clips near 10 s,
    so concatenating clips is not needed for now.
    """
    return [
        [c]
        for c in clips
        if c.text.strip() and (min_s - 1.0) <= c.audio.duration <= (max_s + 1.0)
    ]


def prefilter(candidates: list[list[Clip]], max_n: int) -> list[list[Clip]]:
    """Keep the max_n candidates whose speaker embedding is closest to the centroid.

    Cheap prior: clips most representative of the voice are tried first.
    """
    if len(candidates) <= max_n:
        return candidates
    from mimic.eval.similarity import cosine, embed

    embs = [embed(concat([c.audio for c in group])) for group in candidates]
    centroid = np.mean(embs, axis=0)
    order = sorted(range(len(candidates)), key=lambda i: cosine(embs[i], centroid), reverse=True)
    return [candidates[i] for i in order[:max_n]]
