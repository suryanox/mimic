"""One-call evaluation of a generated sample."""

from __future__ import annotations

from mimic.eval.calibration import Calibration
from mimic.eval.intelligibility import wer
from mimic.eval.naturalness import utmos
from mimic.eval.similarity import similarity
from mimic.types import Audio, Clip, Scores


def evaluate(
    generated: Audio,
    expected_text: str,
    held_out: list[Clip],
    calibration: Calibration | None = None,
    with_naturalness: bool = True,
) -> Scores:
    """Similarity vs held-out real audio, WER, and (optionally) naturalness.

    copy_penalty is left at 0.0 for now (copy detection is not implemented yet).
    """
    sim = similarity(generated, [c.audio for c in held_out])
    scores = Scores(similarity=sim, wer=wer(generated, expected_text))
    if with_naturalness:
        scores.naturalness = utmos(generated)
    if calibration is not None:
        scores.extra["similarity_normalized"] = calibration.normalize(sim)
    return scores
