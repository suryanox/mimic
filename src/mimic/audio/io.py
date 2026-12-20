"""Load, save, resample, slice and concatenate audio."""

from __future__ import annotations

from pathlib import Path

import librosa
import numpy as np
import soundfile as sf

from mimic.types import Audio


def load(path: str | Path, sample_rate: int | None = None) -> Audio:
    """Load a file as mono float32, optionally resampled."""
    samples, sr = sf.read(str(path), dtype="float32", always_2d=True)
    audio = Audio(samples=samples.mean(axis=1).astype(np.float32), sample_rate=sr)
    return resample(audio, sample_rate) if sample_rate else audio


def resample(audio: Audio, sample_rate: int) -> Audio:
    if audio.sample_rate == sample_rate:
        return audio
    y = librosa.resample(audio.samples, orig_sr=audio.sample_rate, target_sr=sample_rate)
    return Audio(samples=y.astype(np.float32), sample_rate=sample_rate)


def save(audio: Audio, path: str | Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(path), audio.samples, audio.sample_rate)


def slice_audio(audio: Audio, start_s: float, end_s: float) -> Audio:
    sr = audio.sample_rate
    return Audio(samples=audio.samples[int(start_s * sr) : int(end_s * sr)], sample_rate=sr)


def concat(audios: list[Audio]) -> Audio:
    if not audios:
        raise ValueError("nothing to concatenate")
    sr = audios[0].sample_rate
    if any(a.sample_rate != sr for a in audios):
        raise ValueError("sample rates differ; resample first")
    return Audio(samples=np.concatenate([a.samples for a in audios]), sample_rate=sr)
