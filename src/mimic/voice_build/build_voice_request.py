"""Input DTO for the voice-build use case."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class BuildVoiceRequest:
    recording: str | Path
    name: str
    quality: str
