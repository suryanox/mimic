"""Ordered stage runner for the voice-build workflow."""

from __future__ import annotations

from collections.abc import Callable, Sequence

from mimic.engines.base import Engine
from mimic.presets.store import PresetStore
from mimic.voice_build.build_context import BuildContext
from mimic.voice_build.build_result import BuildResult
from mimic.voice_build.build_voice_request import BuildVoiceRequest
from mimic.voice_build.pipeline_stage import PipelineStage
from mimic.voice_build.search_policy import SearchPolicy

Progress = Callable[[float, str], None]


class VoiceBuildPipeline:
    def __init__(
        self,
        engine: Engine,
        store: PresetStore,
        stages: Sequence[PipelineStage],
        progress: Progress | None = None,
    ):
        self.engine = engine
        self.store = store
        self.stages = stages
        self.say = progress or (lambda fraction, message: None)

    def run(self, request: BuildVoiceRequest) -> BuildResult:
        context = BuildContext(
            request=request,
            engine=self.engine,
            store=self.store,
            say=self.say,
            policy=SearchPolicy.for_quality(request.quality),
        )
        for stage in self.stages:
            context = stage.run(context)
        return context.result()
