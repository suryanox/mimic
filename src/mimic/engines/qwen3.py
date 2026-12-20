"""Qwen3-TTS adapter (challenger engine for A/B comparison)."""

from __future__ import annotations

from pathlib import Path

from mimic.engines.base import Prompt
from mimic.types import Audio


class Qwen3Engine:
    name = "qwen3-tts"
    sample_rate = 24_000  # confirm against the model when implementing

    def __init__(self, variant: str = "Qwen3-TTS-12Hz-0.6B-Base") -> None:
        self.variant = variant

    def prepare_prompt(self, ref_audio: Audio, ref_text: str) -> Prompt:
        raise NotImplementedError

    def synthesize(
        self, prompt: Prompt, text: str, speed: float = 1.0, fast: bool = False
    ) -> Audio:
        raise NotImplementedError

    def save_prompt(self, prompt: Prompt, path: Path) -> None:
        raise NotImplementedError

    def load_prompt(self, path: Path) -> Prompt:
        raise NotImplementedError
