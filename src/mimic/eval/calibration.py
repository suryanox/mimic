"""Per-user calibration so raw similarity becomes a meaningful number.

ceiling: similarity between the user's own real clips (real vs real).
floor:   similarity between the user and a bank of impostor voices.
A clone's quality is reported as where it sits between floor and ceiling.
"""

from __future__ import annotations

from dataclasses import dataclass

from mimic.types import Clip


@dataclass
class Calibration:
    ceiling: float
    floor: float

    def normalize(self, similarity: float) -> float:
        """0.0 = as similar as a stranger, 1.0 = as similar as the user to themselves."""
        span = max(self.ceiling - self.floor, 1e-6)
        return (similarity - self.floor) / span


def calibrate(clips: list[Clip]) -> Calibration:
    raise NotImplementedError
