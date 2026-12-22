"""Load the source recording at the engine sample rate."""

from mimic.audio.io import load
from mimic.voice_build.build_context import BuildContext


class LoadRecordingStage:
    def run(self, context: BuildContext) -> BuildContext:
        context.say(0.02, "Loading recording")
        context.audio = load(context.request.recording, context.engine.sample_rate)
        return context
