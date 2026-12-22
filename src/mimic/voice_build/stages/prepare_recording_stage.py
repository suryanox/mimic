"""Validate, segment, and transcribe the source recording."""

from mimic.audio.quality import check
from mimic.audio.segment import segment
from mimic.voice_build.build_context import BuildContext

MIN_SECONDS = 20.0


class PrepareRecordingStage:
    def run(self, context: BuildContext) -> BuildContext:
        if context.audio is None:
            raise RuntimeError("recording has not been loaded")

        report = check(context.audio)
        context.warnings.extend(report.warnings)
        if report.duration_s < MIN_SECONDS:
            raise ValueError(
                f"Recording is only {report.duration_s:.0f}s; need at least {MIN_SECONDS:.0f}s."
            )

        context.say(0.05, "Splitting and transcribing (first run downloads Whisper)")
        context.clips = segment(context.audio)
        context.prompt_clips = [clip for clip in context.clips if not clip.held_out and clip.text.strip()]
        context.held_out = [clip for clip in context.clips if clip.held_out]
        if not context.prompt_clips or not context.held_out:
            raise ValueError(
                "Could not find enough speech segments. Record longer, with short pauses "
                "between sentences."
            )
        return context
