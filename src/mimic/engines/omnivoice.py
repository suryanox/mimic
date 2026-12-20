"""OmniVoice adapter (first engine). Prefers MLX on Apple Silicon, falls back to PyTorch/MPS."""

from __future__ import annotations

from pathlib import Path

from mimic.engines.base import Prompt
from mimic.types import Audio


class OmniVoiceEngine:
    name = "omnivoice"
    sample_rate = 24_000

    def __init__(self, backend: str = "auto") -> None:
        self.backend = backend

    def prepare_prompt(self, ref_audio: Audio, ref_text: str) -> Prompt:
        raise NotImplementedError

    def synthesize(self, prompt: Prompt, text: str, speed: float = 1.0) -> Audio:
        raise NotImplementedError

    def save_prompt(self, prompt: Prompt, path: Path) -> None:
        raise NotImplementedError

    def load_prompt(self, path: Path) -> Prompt:
        raise NotImplementedError
