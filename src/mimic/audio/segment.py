"""Split a recording into 3-10 s clips, transcribe them, and mark a held-out subset.

Transcripts come from Whisper per clip (more robust than forced alignment to the script).
Held-out clips are interleaved through the whole recording and are never used as prompts.
"""

from __future__ import annotations

import librosa

from mimic.audio.io import slice_audio
from mimic.types import Audio, Clip

Interval = tuple[int, int]  # sample indices


def group_intervals(
    intervals: list[Interval], sr: int, min_s: float = 3.0, max_s: float = 10.0
) -> list[Interval]:
    """Greedily merge speech intervals into clips of min_s..max_s seconds."""
    max_n = int(max_s * sr)
    clips: list[Interval] = []
    cur: Interval | None = None

    for s, e in intervals:
        # A single stretch longer than max_s (no pauses): hard-cut it.
        while e - s > max_n:
            if cur is not None:
                clips.append(cur)
                cur = None
            clips.append((s, s + max_n))
            s += max_n
        if e <= s:
            continue
        if cur is None:
            cur = (s, e)
        elif e - cur[0] <= max_n:
            cur = (cur[0], e)
        else:
            clips.append(cur)
            cur = (s, e)
    if cur is not None:
        clips.append(cur)

    # Fold short clips into their predecessor when the result stays reasonable.
    merged: list[Interval] = []
    for s, e in clips:
        if merged and (e - s) < min_s * sr and (e - merged[-1][0]) <= (max_s + 2) * sr:
            merged[-1] = (merged[-1][0], e)
        else:
            merged.append((s, e))

    # Drop leftovers that are too short to be useful.
    return [(s, e) for s, e in merged if (e - s) >= 0.5 * min_s * sr]


def mark_held_out(n: int, fraction: float) -> set[int]:
    """Indices of clips to hold out, interleaved through the recording."""
    if n < 2 or fraction <= 0:
        return set()
    step = max(2, round(1 / fraction))
    held = {i for i in range(n) if i % step == step - 1}
    return held or {n - 1}


def segment(
    audio: Audio,
    held_out_fraction: float = 0.3,
    min_s: float = 3.0,
    max_s: float = 10.0,
    top_db: float = 35.0,
    transcribe: bool = True,
) -> list[Clip]:
    sr = audio.sample_rate
    speech = [(int(s), int(e)) for s, e in librosa.effects.split(audio.samples, top_db=top_db)]
    spans = group_intervals(speech, sr, min_s, max_s)
    held = mark_held_out(len(spans), held_out_fraction)

    if transcribe:
        from mimic.eval.intelligibility import transcribe as asr

    pad = int(0.1 * sr)
    clips: list[Clip] = []
    for i, (s, e) in enumerate(spans):
        s, e = max(s - pad, 0), min(e + pad, len(audio.samples))
        clip_audio = slice_audio(audio, s / sr, e / sr)
        text = asr(clip_audio) if transcribe else ""
        clips.append(Clip(audio=clip_audio, text=text, start=s / sr, end=e / sr, held_out=i in held))
    return clips
