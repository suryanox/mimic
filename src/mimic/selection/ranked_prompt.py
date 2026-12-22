"""Ranked prompt value object."""

from __future__ import annotations

from dataclasses import dataclass

from mimic.engines.base import Prompt
from mimic.types import Clip, Scores


@dataclass
class RankedPrompt:
    prompt: Prompt
    clips: list[Clip]
    scores: Scores
    total: float
