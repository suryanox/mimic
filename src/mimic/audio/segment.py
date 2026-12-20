"""Split a recording into 3-10 s clips aligned to the script text."""

from __future__ import annotations

from mimic.types import Audio, Clip


def segment(audio: Audio, script_text: str, held_out_fraction: float = 0.3) -> list[Clip]:
    """Silence/VAD-based segmentation; mark a fraction of clips as held out.

    Held-out clips are used only for scoring, never as prompts.
    """
    raise NotImplementedError
