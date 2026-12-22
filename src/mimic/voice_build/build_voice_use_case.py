"""Application service for building a voice."""

from __future__ import annotations

from collections.abc import Callable

from mimic.engines.base import Engine
from mimic.presets.store import PresetStore
from mimic.voice_build.build_result import BuildResult
from mimic.voice_build.build_voice_request import BuildVoiceRequest
from mimic.voice_build.stages.calibrate_recording_stage import CalibrateRecordingStage
from mimic.voice_build.stages.load_recording_stage import LoadRecordingStage
from mimic.voice_build.stages.persist_draft_stage import PersistDraftStage
from mimic.voice_build.stages.prepare_recording_stage import PrepareRecordingStage
from mimic.voice_build.stages.score_preview_stage import ScorePreviewStage
from mimic.voice_build.stages.search_prompts_stage import SearchPromptsStage
from mimic.voice_build.voice_build_pipeline import VoiceBuildPipeline

Progress = Callable[[float, str], None]


class BuildVoiceUseCase:
    def __init__(self, engine: Engine, store: PresetStore, progress: Progress | None = None):
        self.pipeline = VoiceBuildPipeline(
            engine=engine,
            store=store,
            stages=(
                LoadRecordingStage(),
                PrepareRecordingStage(),
                CalibrateRecordingStage(),
                SearchPromptsStage(),
                PersistDraftStage(),
                ScorePreviewStage(),
            ),
            progress=progress,
        )

    def execute(self, request: BuildVoiceRequest) -> BuildResult:
        return self.pipeline.run(request)
