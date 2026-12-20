"""One-call evaluation of a generated sample."""

from __future__ import annotations

from mimic.eval.calibration import Calibration
from mimic.types import Audio, Clip, Scores


def evaluate(
    generated: Audio,
    expected_text: str,
    held_out: list[Clip],
    calibration: Calibration | None = None,
) -> Scores:
    """Similarity vs held-out audio, WER, naturalness, and copy penalty."""
    raise NotImplementedError
