"""Recording quality checks. Cheap heuristics, meant to catch bad takes early."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from mimic.types import Audio


@dataclass
class QualityReport:
    duration_s: float
    snr_db: float  # crude estimate: loud-frame level minus quiet-frame level
    clipping_ratio: float
    silence_ratio: float
    rms_dbfs: float
    ok: bool
    warnings: list[str]


def check(
    audio: Audio,
    min_duration_s: float = 90.0,
    min_snr_db: float = 20.0,
    max_clipping: float = 0.001,
    max_silence: float = 0.6,
    min_rms_dbfs: float = -35.0,
) -> QualityReport:
    y = audio.samples
    sr = audio.sample_rate
    frame = max(int(0.05 * sr), 1)
    n = len(y) // frame
    if n == 0:
        return QualityReport(len(y) / sr, 0.0, 0.0, 1.0, -120.0, False, ["recording is empty"])

    frames = y[: n * frame].reshape(n, frame)
    db = 20 * np.log10(np.sqrt((frames**2).mean(axis=1)) + 1e-10)
    signal_db = float(np.percentile(db, 90))
    noise_db = float(np.percentile(db, 10))

    snr = signal_db - noise_db
    clipping = float((np.abs(y) >= 0.99).mean())
    silence = float((db < signal_db - 40).mean())
    rms = float(20 * np.log10(np.sqrt((y**2).mean()) + 1e-10))
    duration = len(y) / sr

    warnings: list[str] = []
    if duration < min_duration_s:
        warnings.append(f"recording is short ({duration:.0f}s, want at least {min_duration_s:.0f}s)")
    if snr < min_snr_db:
        warnings.append(f"background noise is high (estimated SNR {snr:.0f} dB)")
    if clipping > max_clipping:
        warnings.append("audio is clipping; lower your mic gain")
    if silence > max_silence:
        warnings.append("too much silence in the recording")
    if rms < min_rms_dbfs:
        warnings.append("recording is very quiet; move closer to the mic")

    return QualityReport(duration, snr, clipping, silence, rms, not warnings, warnings)
