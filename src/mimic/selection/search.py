"""Score every candidate prompt by probe synthesis and rank them."""

from __future__ import annotations

from dataclasses import dataclass

from mimic.engines.base import Engine, Prompt
from mimic.eval.calibration import Calibration
from mimic.types import Clip, Scores


@dataclass
class Ranked:
    prompt: Prompt
    clips: list[Clip]
    scores: Scores
    total: float


def search(
    engine: Engine,
    candidates: list[list[Clip]],
    held_out: list[Clip],
    calibration: Calibration | None = None,
    top_k: int = 3,
) -> list[Ranked]:
    """For each candidate: prepare prompt, synthesize probes, evaluate, rank."""
    raise NotImplementedError
