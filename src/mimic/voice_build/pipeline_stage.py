"""Protocol implemented by every voice-build stage."""

from __future__ import annotations

from typing import Protocol

from mimic.voice_build.build_context import BuildContext


class PipelineStage(Protocol):
    def run(self, context: BuildContext) -> BuildContext:
        ...
