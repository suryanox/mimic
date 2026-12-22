"""Persist clips, prompts, and the preview as a draft preset."""

from mimic.audio.io import save
from mimic.voice_build.build_context import BuildContext

PREVIEW_TEXT = "Hello! This is my cloned voice. How does it sound to you?"


class PersistDraftStage:
    def run(self, context: BuildContext) -> BuildContext:
        context.say(0.86, "Saving and rendering a preview")
        preset = context.store.create(
            context.request.name,
            engine=context.engine.name,
            quality=context.request.quality,
        )
        context.preset = preset

        for index, clip in enumerate(context.clips):
            tag = "heldout" if clip.held_out else "prompt"
            relative_path = f"clips/{index:02d}_{tag}.wav"
            save(clip.audio, preset.path / relative_path)
            context.store.add_clip(
                preset.id,
                index,
                relative_path,
                clip.text,
                clip.held_out,
                clip.start,
                clip.end,
            )

        for index, ranked in enumerate(context.ranked):
            relative_path = f"prompt/{context.engine.name}_{index}.pt"
            context.engine.save_prompt(ranked.prompt, preset.path / relative_path)
            context.store.add_prompt(
                preset.id,
                index,
                relative_path,
                ranked.prompt.ref_text,
                ranked.scores.similarity,
                ranked.scores.wer,
                ranked.total,
            )

        context.preview = context.engine.synthesize(context.best_prompt, PREVIEW_TEXT)
        context.preview_path = preset.path / "preview.wav"
        save(context.preview, context.preview_path)
        return context
