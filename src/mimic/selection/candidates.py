"""Build candidate prompts from non-held-out clips."""

from __future__ import annotations

from mimic.types import Clip


def build_candidates(clips: list[Clip], min_s: float = 3.0, max_s: float = 10.0) -> list[list[Clip]]:
    """Single clips plus short concatenations, each within the engine's recommended length."""
    raise NotImplementedError
