"""Tests for logic that needs no models: grouping, held-out marking, calibration, text, quality."""

import numpy as np

from mimic.audio.quality import check
from mimic.audio.segment import group_intervals, mark_held_out
from mimic.eval.calibration import Calibration
from mimic.eval.intelligibility import normalize_text
from mimic.types import Audio

SR = 16_000


def s(seconds: float) -> int:
    return int(seconds * SR)


def test_group_merges_close_intervals_up_to_max():
    # 4s + 4s fit in 10s together (with the 1s gap), the third starts a new clip.
    intervals = [(s(0), s(4)), (s(5), s(9)), (s(10), s(14))]
    out = group_intervals(intervals, SR, min_s=3, max_s=10)
    assert out == [(s(0), s(9)), (s(10), s(14))]


def test_group_hard_cuts_long_stretch():
    out = group_intervals([(0, s(25))], SR, min_s=3, max_s=10)
    assert all((e - st) <= s(10) for st, e in out)
    assert len(out) >= 2


def test_group_drops_tiny_leftovers():
    out = group_intervals([(0, s(5)), (s(30), s(30.5))], SR, min_s=3, max_s=10)
    assert out == [(0, s(5))]


def test_held_out_is_interleaved_and_nonempty():
    held = mark_held_out(10, 0.3)
    assert held and held != set(range(10))
    assert 0 not in held
    assert mark_held_out(1, 0.3) == set()
    assert mark_held_out(2, 0.3) == {1}


def test_calibration_with_floor():
    cal = Calibration(ceiling=0.9, floor=0.3)
    assert abs(cal.normalize(0.9) - 1.0) < 1e-9
    assert abs(cal.normalize(0.3) - 0.0) < 1e-9
    assert abs(cal.normalize(0.6) - 0.5) < 1e-9


def test_calibration_without_floor_is_fraction_of_ceiling():
    assert abs(Calibration(ceiling=0.8).normalize(0.4) - 0.5) < 1e-9


def test_normalize_text():
    assert normalize_text("Hello, World! It's 3:45.") == "hello world it's 3 45"


def test_quality_flags_clipping_and_short():
    y = np.clip(np.random.default_rng(0).normal(0, 1.0, SR * 5), -1, 1).astype(np.float32)
    report = check(Audio(y, SR))
    assert not report.ok
    assert any("clipping" in w for w in report.warnings)
    assert any("short" in w for w in report.warnings)
