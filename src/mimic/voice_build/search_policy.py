"""Search-budget strategy selected for a voice build."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SearchPolicy:
    max_candidates: int
    n_probes: int
    wer_weight: float = 0.5

    @classmethod
    def for_quality(cls, quality: str) -> SearchPolicy:
        policies = {
            "quick": cls(max_candidates=5, n_probes=3),
            "thorough": cls(max_candidates=10, n_probes=6),
        }
        try:
            return policies[quality]
        except KeyError as exc:
            raise ValueError(f"unknown search quality: {quality}") from exc
