"""User-facing result for a completed voice build."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from mimic.eval.calibration import Calibration
from mimic.types import PresetRef, Scores


@dataclass
class BuildResult:
    preset: PresetRef
    preview_path: Path
    scores: Scores
    calibration: Calibration | None
    n_candidates: int
    warnings: list[str] = field(default_factory=list)

    def summary(self) -> str:
        lines = [f"### Voice ready: {self.preset.name}"]
        normalized = self.scores.extra.get("similarity_normalized")
        if normalized is not None:
            if normalized >= 0.90:
                verdict = "very close to your real voice"
            elif normalized >= 0.80:
                verdict = "close; small differences"
            else:
                verdict = "noticeable gap; consider re-recording in a quieter room"
            lines.append(f"**Match: {normalized * 100:.0f}%** ({verdict})")
        lines.append(f"- speaker similarity: {self.scores.similarity:.3f}")
        if self.calibration:
            floor = "n/a" if self.calibration.floor is None else f"{self.calibration.floor:.3f}"
            lines.append(
                f"- your own voice vs itself (ceiling): {self.calibration.ceiling:.3f}, "
                f"floor: {floor}"
            )
        lines.append(f"- word error rate: {self.scores.wer:.1%}")
        if self.scores.naturalness is not None:
            lines.append(f"- naturalness (UTMOS): {self.scores.naturalness:.2f} / 5")
        lines.append(f"- candidates tested: {self.n_candidates}")
        lines.extend(f"- ⚠️ {warning}" for warning in self.warnings)
        return "\n".join(lines)
