"""Score the preview and update the draft metadata."""

from mimic.eval.report import evaluate
from mimic.voice_build.build_context import BuildContext
from mimic.voice_build.stages.persist_draft_stage import PREVIEW_TEXT


class ScorePreviewStage:
    def run(self, context: BuildContext) -> BuildContext:
        if context.preview is None or context.preset is None:
            raise RuntimeError("preview has not been rendered")

        context.say(0.93, "Scoring the preview")
        try:
            context.scores = evaluate(
                context.preview, PREVIEW_TEXT, context.held_out, context.calibration
            )
        except Exception as exc:  # noqa: BLE001 - naturalness is optional
            context.warnings.append(f"Naturalness score unavailable ({type(exc).__name__}).")
            context.scores = evaluate(
                context.preview,
                PREVIEW_TEXT,
                context.held_out,
                context.calibration,
                with_naturalness=False,
            )

        context.store.update_meta(
            context.preset.id,
            similarity=context.scores.similarity,
            similarity_normalized=context.scores.extra.get("similarity_normalized"),
            wer=context.scores.wer,
            naturalness=context.scores.naturalness,
            sim_ceiling=context.calibration.ceiling if context.calibration else None,
            sim_floor=context.calibration.floor if context.calibration else None,
            warnings=context.warnings,
        )
        context.say(1.0, "Done")
        return context
