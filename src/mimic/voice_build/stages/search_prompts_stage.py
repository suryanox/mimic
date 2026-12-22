"""Build, prefilter, and rank voice-prompt candidates."""

from mimic.selection.candidates import build_candidates, prefilter
from mimic.selection.search import search
from mimic.selection.similarity_wer_scorer import SimilarityWerScorer
from mimic.voice_build.build_context import BuildContext


class SearchPromptsStage:
    def run(self, context: BuildContext) -> BuildContext:
        context.candidates = prefilter(
            build_candidates(context.prompt_clips), context.policy.max_candidates
        )
        if not context.candidates:
            raise ValueError("No usable 3-10 second clips found. Try pausing between sentences.")

        def on_step(done: int, total: int, message: str) -> None:
            context.say(0.25 + 0.6 * done / max(total, 1), message)

        context.say(0.25, "Loading the voice model (first run downloads it)")
        context.ranked = search(
            context.engine,
            context.candidates,
            context.held_out,
            top_k=3,
            n_probes=context.policy.n_probes,
            scorer=SimilarityWerScorer(context.policy.wer_weight).score,
            on_step=on_step,
        )
        return context
