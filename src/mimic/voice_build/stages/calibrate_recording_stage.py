"""Estimate the speaker's self-similarity ceiling and optional stranger floor."""

from mimic import paths
from mimic.eval.calibration import calibrate, load_impostors
from mimic.voice_build.build_context import BuildContext


class CalibrateRecordingStage:
    def run(self, context: BuildContext) -> BuildContext:
        context.say(0.2, "Measuring how consistent your voice is")
        impostors = load_impostors(paths.IMPOSTORS) if paths.IMPOSTORS.exists() else None
        if len(context.held_out) >= 2:
            context.calibration = calibrate(context.held_out, impostors)
        else:
            context.warnings.append("Only one held-out clip; match percentage is unavailable.")
        return context
