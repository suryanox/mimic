"""Mutable state passed between voice-build stages."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from mimic.engines.base import Engine
from mimic.eval.calibration import Calibration
from mimic.presets.store import PresetStore
from mimic.selection.ranked_prompt import RankedPrompt
from mimic.types import Audio, Clip, PresetRef, Scores
from mimic.voice_build.build_result import BuildResult
from mimic.voice_build.build_voice_request import BuildVoiceRequest
from mimic.voice_build.search_policy import SearchPolicy

Progress = Callable[[float, str], None]


@dataclass
class BuildContext:
    request: BuildVoiceRequest
    engine: Engine
    store: PresetStore
    say: Progress
    policy: SearchPolicy
    warnings: list[str] = field(default_factory=list)
    audio: Audio | None = None
    clips: list[Clip] = field(default_factory=list)
    prompt_clips: list[Clip] = field(default_factory=list)
    held_out: list[Clip] = field(default_factory=list)
    calibration: Calibration | None = None
    candidates: list[list[Clip]] = field(default_factory=list)
    ranked: list[RankedPrompt] = field(default_factory=list)
    preset: PresetRef | None = None
    preview: Audio | None = None
    preview_path: Path | None = None
    scores: Scores | None = None

    @property
    def best_prompt(self):
        if not self.ranked:
            raise RuntimeError("prompt search produced no ranked candidates")
        return self.ranked[0].prompt

    def result(self) -> BuildResult:
        if self.preset is None or self.preview_path is None or self.scores is None:
            raise RuntimeError("build is incomplete")
        return BuildResult(
            preset=self.preset,
            preview_path=self.preview_path,
            scores=self.scores,
            calibration=self.calibration,
            n_candidates=len(self.candidates),
            warnings=self.warnings,
        )
