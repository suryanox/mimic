"""Per-user calibration so raw similarity becomes a meaningful number.

ceiling: similarity between the user's own real clips (real vs real).
floor:   similarity between the user and a bank of impostor voices (optional).

With both, a clone's quality is where it sits between floor and ceiling.
Without impostors, we can only report similarity as a fraction of the ceiling.
Put impostor wavs (other people's voices) in data/impostors/ to enable the floor.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations
from pathlib import Path

import numpy as np

from mimic.audio.io import load
from mimic.types import Audio, Clip


@dataclass
class Calibration:
    ceiling: float
    floor: float | None = None

    def normalize(self, similarity: float) -> float:
        """1.0 = as similar as the user to themselves; 0.0 = as similar as a stranger.

        Without a floor, returns similarity / ceiling instead.
        """
        if self.floor is None:
            return similarity / max(self.ceiling, 1e-6)
        return (similarity - self.floor) / max(self.ceiling - self.floor, 1e-6)


def load_impostors(directory: str | Path) -> list[Audio]:
    return [load(p) for p in sorted(Path(directory).glob("*.wav"))]


def calibrate(clips: list[Clip], impostors: list[Audio] | None = None) -> Calibration:
    from mimic.eval.similarity import cosine, embed

    if len(clips) < 2:
        raise ValueError("need at least 2 real clips to estimate the ceiling")

    embs = [embed(c.audio) for c in clips]
    ceiling = float(np.mean([cosine(a, b) for a, b in combinations(embs, 2)]))

    floor = None
    if impostors:
        imp = [embed(a) for a in impostors]
        floor = float(np.mean([cosine(e, i) for e in embs for i in imp]))
    return Calibration(ceiling=ceiling, floor=floor)
