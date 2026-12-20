"""Filesystem locations. Override the data directory with MIMIC_DATA_DIR."""

from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]  # repo root (editable install)
DATA = Path(os.environ.get("MIMIC_DATA_DIR") or ROOT / "data")
PRESETS = DATA / "presets"
OUTPUTS = DATA / "outputs"
IMPOSTORS = DATA / "impostors"  # optional: other speakers' wavs, enables the calibration floor
SCRIPT = ROOT / "scripts" / "recording_script.txt"
