"""Preset store tests (SQLite metadata + files on disk)."""

import json
import sqlite3

import pytest

from mimic.presets.store import PresetStore


def test_lifecycle(tmp_path):
    store = PresetStore(tmp_path)
    ref = store.create("My Voice!", engine="omnivoice", quality="quick")
    assert ref.id.startswith("my-voice-")
    assert (ref.path / "prompt").is_dir() and (ref.path / "clips").is_dir()

    assert store.list() == []  # drafts are hidden
    assert [r.id for r in store.list(include_drafts=True)] == [ref.id]

    store.update_meta(ref.id, similarity=0.8, similarity_normalized=0.9, wer=0.03, warnings=["noisy"])
    store.mark_saved(ref.id)
    meta = store.meta(ref.id)
    assert meta["status"] == "saved"
    assert meta["engine"] == "omnivoice"
    assert meta["similarity_normalized"] == 0.9
    assert meta["warnings"] == ["noisy"]
    assert [r.id for r in store.list()] == [ref.id]


def test_prompts_and_clips(tmp_path):
    store = PresetStore(tmp_path)
    ref = store.create("v")
    store.add_prompt(ref.id, 1, "prompt/omnivoice_1.pt", "second", 0.7, 0.1, 0.65)
    store.add_prompt(ref.id, 0, "prompt/omnivoice_0.pt", "first", 0.8, 0.0, 0.8)
    assert [p["ref_text"] for p in store.prompts(ref.id)] == ["first", "second"]
    assert store.prompt_path(ref.id) == ref.path / "prompt/omnivoice_0.pt"
    with pytest.raises(KeyError):
        store.prompt_path(ref.id, 5)

    store.add_clip(ref.id, 0, "clips/00_prompt.wav", "hello there", False, 0.0, 4.2)
    store.add_clip(ref.id, 1, "clips/01_heldout.wav", "good morning", True, 4.3, 8.0)
    clips = store.clips(ref.id)
    assert [c["held_out"] for c in clips] == [0, 1]


def test_delete_removes_rows_and_files(tmp_path):
    store = PresetStore(tmp_path)
    ref = store.create("v")
    store.add_prompt(ref.id, 0, "prompt/x.pt")
    store.add_clip(ref.id, 0, "clips/a.wav", "t", False, 0, 1)
    store.delete(ref.id)

    assert not ref.path.exists()
    assert store.list(include_drafts=True) == []
    with sqlite3.connect(store.db_path) as db:
        assert db.execute("SELECT COUNT(*) FROM prompts").fetchone()[0] == 0
        assert db.execute("SELECT COUNT(*) FROM clips").fetchone()[0] == 0


def test_persists_across_instances(tmp_path):
    ref = PresetStore(tmp_path).create("keep me")
    PresetStore(tmp_path).mark_saved(ref.id)
    assert [r.name for r in PresetStore(tmp_path).list()] == ["keep me"]


def test_rejects_unknown_fields_and_missing_presets(tmp_path):
    store = PresetStore(tmp_path)
    ref = store.create("v")
    with pytest.raises(ValueError):
        store.update_meta(ref.id, bogus=1)
    with pytest.raises(KeyError):
        store.update_meta("nope", wer=0.1)
    with pytest.raises(KeyError):
        store.get("nope")


def test_imports_legacy_meta_json_presets(tmp_path):
    old = tmp_path / "presets" / "old-voice-abc123"
    (old / "prompt").mkdir(parents=True)
    (old / "prompt" / "omnivoice_0.pt").write_bytes(b"x")
    (old / "meta.json").write_text(json.dumps(
        {"id": "old-voice-abc123", "name": "Old voice", "status": "saved",
         "created": "2026-12-01T10:00:00", "similarity_normalized": 0.88, "wer": 0.05}
    ))

    store = PresetStore(tmp_path)
    assert [r.name for r in store.list()] == ["Old voice"]
    assert store.prompt_path("old-voice-abc123") == old / "prompt" / "omnivoice_0.pt"
    assert len(PresetStore(tmp_path).list()) == 1  # not imported twice
