"""Create, list, load and delete presets under data/presets/."""

from __future__ import annotations

from pathlib import Path

from mimic.types import PresetRef

DEFAULT_ROOT = Path("data/presets")


class PresetStore:
    def __init__(self, root: Path = DEFAULT_ROOT) -> None:
        self.root = root

    def list(self) -> list[PresetRef]:
        raise NotImplementedError

    def create(self, name: str) -> PresetRef:
        raise NotImplementedError

    def get(self, preset_id: str) -> PresetRef:
        raise NotImplementedError

    def delete(self, preset_id: str) -> None:
        raise NotImplementedError
