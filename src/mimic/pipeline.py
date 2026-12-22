"""Stable public API for voice building and speech generation.

The implementation lives in ``mimic.voice_build``. This module stays as a small
compatibility facade for the UI, CLI, and callers that already import ``mimic.pipeline``.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from pathlib import Path

from mimic import paths
from mimic.audio.io import save
from mimic.engines.base import Engine
from mimic.presets.store import PresetStore
from mimic.voice_build.build_result import BuildResult
from mimic.voice_build.build_voice_request import BuildVoiceRequest
from mimic.voice_build.build_voice_use_case import BuildVoiceUseCase

Progress = Callable[[float, str], None]

def build_voice(
    recording: str | Path,
    name: str,
    engine: Engine,
    store: PresetStore | None = None,
    quality: str = "quick",
    progress: Progress | None = None,
) -> BuildResult:
    """Build a voice using the application-level build use case."""
    request = BuildVoiceRequest(recording=recording, name=name, quality=quality)
    use_case = BuildVoiceUseCase(engine, store or PresetStore(), progress)
    return use_case.execute(request)


def generate(
    preset_id: str,
    text: str,
    engine: Engine,
    store: PresetStore | None = None,
    speed: float = 1.0,
) -> Path:
    """Synthesize ``text`` with the best prompt from a saved preset."""
    store = store or PresetStore()
    prompt = engine.load_prompt(store.prompt_path(preset_id, 0))
    audio = engine.synthesize(prompt, text, speed=speed)
    output = paths.OUTPUTS / f"{time.strftime('%Y%m%d-%H%M%S')}_{preset_id}.wav"
    save(audio, output)
    return output
