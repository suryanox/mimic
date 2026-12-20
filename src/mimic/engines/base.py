"""The engine interface every TTS backend implements."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

from mimic.types import Audio


@dataclass
class Prompt:
    """An engine-specific encoded voice prompt (reference audio + transcript)."""

    engine: str
    payload: Any  # opaque to callers; only the owning engine reads it
    ref_text: str
    ref_duration: float


class Engine(Protocol):
    name: str
    sample_rate: int

    def prepare_prompt(self, ref_audio: Audio, ref_text: str) -> Prompt:
        """Encode a reference clip + its transcript into a reusable prompt."""
        ...

    def synthesize(
        self, prompt: Prompt, text: str, speed: float = 1.0, fast: bool = False
    ) -> Audio:
        """Generate speech for `text` in the prompt's voice. `fast` trades quality for speed
        (used while searching for the best prompt)."""
        ...

    def save_prompt(self, prompt: Prompt, path: Path) -> None: ...

    def load_prompt(self, path: Path) -> Prompt: ...
