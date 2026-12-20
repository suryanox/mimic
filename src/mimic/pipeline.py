"""End-to-end flows: build a voice from a recording, and generate speech from a preset."""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from mimic import paths
from mimic.audio.io import load, save
from mimic.audio.quality import check
from mimic.audio.segment import segment
from mimic.engines.base import Engine
from mimic.eval.calibration import Calibration, calibrate, load_impostors
from mimic.eval.report import evaluate
from mimic.presets.store import PresetStore
from mimic.selection.candidates import build_candidates, prefilter
from mimic.selection.search import search
from mimic.types import PresetRef, Scores

Progress = Callable[[float, str], None]

PREVIEW_TEXT = "Hello! This is my cloned voice. How does it sound to you?"
MIN_SECONDS = 20.0

QUALITY_PRESETS = {
    "quick": {"max_candidates": 5, "n_probes": 3},
    "thorough": {"max_candidates": 10, "n_probes": 6},
}


@dataclass
class BuildResult:
    preset: PresetRef
    preview_path: Path
    scores: Scores
    calibration: Calibration | None
    n_candidates: int
    warnings: list[str] = field(default_factory=list)

    def summary(self) -> str:
        s = self.scores
        lines = [f"### Voice ready: {self.preset.name}"]
        norm = s.extra.get("similarity_normalized")
        if norm is not None:
            if norm >= 0.90:
                verdict = "very close to your real voice"
            elif norm >= 0.80:
                verdict = "close; small differences"
            else:
                verdict = "noticeable gap; consider re-recording in a quieter room"
            lines.append(f"**Match: {norm * 100:.0f}%** ({verdict})")
        lines.append(f"- speaker similarity: {s.similarity:.3f}")
        if self.calibration:
            floor = "n/a" if self.calibration.floor is None else f"{self.calibration.floor:.3f}"
            lines.append(f"- your own voice vs itself (ceiling): {self.calibration.ceiling:.3f}, floor: {floor}")
        lines.append(f"- word error rate: {s.wer:.1%}")
        if s.naturalness is not None:
            lines.append(f"- naturalness (UTMOS): {s.naturalness:.2f} / 5")
        lines.append(f"- candidates tested: {self.n_candidates}")
        for w in self.warnings:
            lines.append(f"- ⚠️ {w}")
        return "\n".join(lines)


def build_voice(
    recording: str | Path,
    name: str,
    engine: Engine,
    store: PresetStore | None = None,
    quality: str = "quick",
    progress: Progress | None = None,
) -> BuildResult:
    store = store or PresetStore()
    say = progress or (lambda frac, msg: None)
    params = QUALITY_PRESETS[quality]
    warnings: list[str] = []

    say(0.02, "Loading recording")
    audio = load(recording, engine.sample_rate)
    report = check(audio)
    warnings += report.warnings
    if report.duration_s < MIN_SECONDS:
        raise ValueError(f"Recording is only {report.duration_s:.0f}s; need at least {MIN_SECONDS:.0f}s.")

    say(0.05, "Splitting and transcribing (first run downloads Whisper)")
    clips = segment(audio)
    prompt_clips = [c for c in clips if not c.held_out and c.text.strip()]
    held_out = [c for c in clips if c.held_out]
    if not prompt_clips or not held_out:
        raise ValueError("Could not find enough speech segments. Record longer, with short pauses between sentences.")

    say(0.2, "Measuring how consistent your voice is")
    impostors = load_impostors(paths.IMPOSTORS) if paths.IMPOSTORS.exists() else None
    calibration = calibrate(held_out, impostors) if len(held_out) >= 2 else None
    if calibration is None:
        warnings.append("Only one held-out clip; match percentage is unavailable.")

    candidates = prefilter(build_candidates(prompt_clips), params["max_candidates"])
    if not candidates:
        raise ValueError("No usable 3-10 second clips found. Try pausing between sentences.")

    def on_step(done: int, total: int, msg: str) -> None:
        say(0.25 + 0.6 * done / max(total, 1), msg)

    say(0.25, "Loading the voice model (first run downloads it)")
    ranked = search(engine, candidates, held_out, top_k=3, n_probes=params["n_probes"], on_step=on_step)
    best = ranked[0]

    say(0.86, "Saving and rendering a preview")
    preset = store.create(name, engine=engine.name, quality=quality)
    for i, c in enumerate(clips):
        tag = "heldout" if c.held_out else "prompt"
        save(c.audio, preset.path / "clips" / f"{i:02d}_{tag}.wav")
        (preset.path / "clips" / f"{i:02d}.txt").write_text(c.text)
    for i, r in enumerate(ranked):
        engine.save_prompt(r.prompt, preset.path / "prompt" / f"{engine.name}_{i}.pt")

    preview = engine.synthesize(best.prompt, PREVIEW_TEXT)
    preview_path = preset.path / "preview.wav"
    save(preview, preview_path)

    say(0.93, "Scoring the preview")
    try:
        scores = evaluate(preview, PREVIEW_TEXT, held_out, calibration)
    except Exception as exc:  # UTMOS downloads from GitHub; don't fail the whole build on it
        warnings.append(f"Naturalness score unavailable ({type(exc).__name__}).")
        scores = evaluate(preview, PREVIEW_TEXT, held_out, calibration, with_naturalness=False)

    (preset.path / "scores.json").write_text(
        json.dumps(
            {
                "preview": {"similarity": scores.similarity, "wer": scores.wer,
                            "naturalness": scores.naturalness, **scores.extra},
                "ceiling": calibration.ceiling if calibration else None,
                "floor": calibration.floor if calibration else None,
                "ranking": [
                    {"rank": i, "similarity": r.scores.similarity, "wer": r.scores.wer,
                     "total": r.total, "ref_text": r.prompt.ref_text}
                    for i, r in enumerate(ranked)
                ],
            },
            indent=2,
        )
    )
    store.update_meta(
        preset.id,
        similarity=scores.similarity,
        similarity_normalized=scores.extra.get("similarity_normalized"),
        wer=scores.wer,
        warnings=warnings,
    )
    say(1.0, "Done")
    return BuildResult(preset, preview_path, scores, calibration, len(candidates), warnings)


def generate(
    preset_id: str,
    text: str,
    engine: Engine,
    store: PresetStore | None = None,
    speed: float = 1.0,
) -> Path:
    """Synthesize `text` with a preset's best prompt; returns the saved wav path."""
    store = store or PresetStore()
    ref = store.get(preset_id)
    prompt = engine.load_prompt(ref.path / "prompt" / f"{engine.name}_0.pt")
    audio = engine.synthesize(prompt, text, speed=speed)
    out = paths.OUTPUTS / f"{time.strftime('%Y%m%d-%H%M%S')}_{preset_id}.wav"
    save(audio, out)
    return out
