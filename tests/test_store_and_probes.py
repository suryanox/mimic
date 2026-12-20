"""Tests for presets and probe selection (no models needed)."""

from mimic.presets.store import PresetStore
from mimic.selection.probe import PROBE_SENTENCES
from mimic.selection.search import pick_probes


def test_store_draft_save_delete(tmp_path):
    store = PresetStore(tmp_path)
    ref = store.create("My Voice!")
    assert ref.id.startswith("my-voice-")
    assert store.list() == []  # drafts are hidden
    assert [r.id for r in store.list(include_drafts=True)] == [ref.id]

    store.mark_saved(ref.id)
    assert [r.id for r in store.list()] == [ref.id]
    assert store.meta(ref.id)["name"] == "My Voice!"

    store.delete(ref.id)
    assert store.list(include_drafts=True) == []


def test_store_get_missing(tmp_path):
    import pytest

    with pytest.raises(KeyError):
        PresetStore(tmp_path).get("nope")


def test_pick_probes_spread_and_unique():
    assert len(pick_probes(3)) == 3
    assert len(set(pick_probes(6))) == 6
    assert pick_probes(99) == PROBE_SENTENCES
