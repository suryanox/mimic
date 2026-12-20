"""Score every candidate prompt by probe synthesis and rank them.

For each candidate: encode it as a prompt, synthesize a few probe sentences, and score the
output against held-out real audio (speaker similarity) and Whisper WER.
total = mean_similarity - wer_weight * mean_wer
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import numpy as np

from mimic.audio.io import concat
from mimic.engines.base import Engine, Prompt
from mimic.eval.intelligibility import wer
from mimic.eval.similarity import embed_many, similarity_to_embeddings
from mimic.selection.probe import PROBE_SENTENCES
from mimic.types import Clip, Scores

StepCallback = Callable[[int, int, str], None]  # (done, total, message)


@dataclass
class Ranked:
    prompt: Prompt
    clips: list[Clip]
    scores: Scores
    total: float


def pick_probes(n: int) -> list[str]:
    """n probe sentences spread across the list (short, long, questions, ...)."""
    if n >= len(PROBE_SENTENCES):
        return list(PROBE_SENTENCES)
    idx = np.linspace(0, len(PROBE_SENTENCES) - 1, n).round().astype(int)
    return [PROBE_SENTENCES[i] for i in idx]


def search(
    engine: Engine,
    candidates: list[list[Clip]],
    held_out: list[Clip],
    top_k: int = 3,
    n_probes: int = 4,
    wer_weight: float = 0.5,
    on_step: StepCallback | None = None,
) -> list[Ranked]:
    """Rank candidates (best first). Candidates that fail are skipped."""
    ref_embs = embed_many([c.audio for c in held_out])
    probes = pick_probes(n_probes)
    ranked: list[Ranked] = []
    errors: list[str] = []

    for i, clips in enumerate(candidates):
        if on_step:
            on_step(i, len(candidates), f"Testing candidate {i + 1} of {len(candidates)}")
        try:
            audio = concat([c.audio for c in clips])
            text = " ".join(c.text.strip() for c in clips)
            prompt = engine.prepare_prompt(audio, text)
            sims: list[float] = []
            wers: list[float] = []
            for sentence in probes:
                generated = engine.synthesize(prompt, sentence, fast=True)
                sims.append(similarity_to_embeddings(generated, ref_embs))
                wers.append(wer(generated, sentence))
        except Exception as exc:  # one bad candidate should not sink the run
            errors.append(f"candidate {i + 1}: {exc}")
            continue

        scores = Scores(similarity=float(np.mean(sims)), wer=float(np.mean(wers)))
        scores.extra["probes"] = float(len(probes))
        ranked.append(Ranked(prompt, clips, scores, scores.similarity - wer_weight * scores.wer))

    if on_step:
        on_step(len(candidates), len(candidates), "Ranking candidates")
    if not ranked:
        raise RuntimeError("every candidate failed. First errors: " + "; ".join(errors[:3]))
    ranked.sort(key=lambda r: r.total, reverse=True)
    return ranked[:top_k]
