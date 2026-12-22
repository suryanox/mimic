"""Default ranking strategy for prompt candidates."""

from __future__ import annotations


class SimilarityWerScorer:
    def __init__(self, wer_weight: float = 0.5):
        self.wer_weight = wer_weight

    def score(self, similarity: float, wer: float) -> float:
        return similarity - self.wer_weight * wer
