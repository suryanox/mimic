"""Tests for probe selection (no models needed)."""

from mimic.selection.probe import PROBE_SENTENCES
from mimic.selection.search import pick_probes


def test_pick_probes_spread_and_unique():
    assert len(pick_probes(3)) == 3
    assert len(set(pick_probes(6))) == 6
    assert pick_probes(99) == PROBE_SENTENCES
