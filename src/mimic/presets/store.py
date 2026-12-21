"""Preset storage: metadata in SQLite, audio and encoded prompts as files.

data/
  mimic.db                  presets, prompts, clips (metadata and scores)
  presets/<id>/
    clips/NN_prompt.wav     the user's recording, split into clips
    clips/NN_heldout.wav
    prompt/<engine>_N.pt    encoded voice prompts (engine-specific binary)
    preview.wav

Binary audio and model prompts stay on disk because that is where the engines read and
write them; SQLite holds everything you would query or list. A preset starts as a "draft"
so the user can preview it, and becomes "saved" on request.
"""

from __future__ import annotations

import json
import re
import shutil
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from mimic import paths
from mimic.types import PresetRef

SCHEMA = """
CREATE TABLE IF NOT EXISTS presets (
    id                    TEXT PRIMARY KEY,
    name                  TEXT NOT NULL,
    status                TEXT NOT NULL DEFAULT 'draft',
    engine                TEXT,
    quality               TEXT,
    created               TEXT NOT NULL,
    similarity            REAL,
    similarity_normalized REAL,
    wer                   REAL,
    naturalness           REAL,
    sim_ceiling           REAL,
    sim_floor             REAL,
    warnings              TEXT NOT NULL DEFAULT '[]'
);
CREATE TABLE IF NOT EXISTS prompts (
    preset_id  TEXT NOT NULL REFERENCES presets(id) ON DELETE CASCADE,
    rank       INTEGER NOT NULL,
    path       TEXT NOT NULL,
    ref_text   TEXT,
    similarity REAL,
    wer        REAL,
    total      REAL,
    PRIMARY KEY (preset_id, rank)
);
CREATE TABLE IF NOT EXISTS clips (
    preset_id TEXT NOT NULL REFERENCES presets(id) ON DELETE CASCADE,
    idx       INTEGER NOT NULL,
    path      TEXT NOT NULL,
    text      TEXT,
    held_out  INTEGER NOT NULL,
    start_s   REAL,
    end_s     REAL,
    PRIMARY KEY (preset_id, idx)
);
"""

# Columns update_meta may change.
_FIELDS = {
    "name", "status", "engine", "quality", "similarity", "similarity_normalized", "wer",
    "naturalness", "sim_ceiling", "sim_floor", "warnings",
}


def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "voice"


class PresetStore:
    def __init__(self, data_dir: str | Path | None = None) -> None:
        self.data_dir = Path(data_dir) if data_dir else paths.DATA
        self.files = self.data_dir / "presets"
        self.db_path = self.data_dir / "mimic.db"
        self.files.mkdir(parents=True, exist_ok=True)
        with self._db() as db:
            db.executescript(SCHEMA)
        self._import_legacy()

    # -- plumbing ---------------------------------------------------------------------------

    @contextmanager
    def _db(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            with conn:  # commit on success, roll back on error
                yield conn
        finally:
            conn.close()

    def _dir(self, preset_id: str) -> Path:
        return self.files / preset_id

    def _import_legacy(self) -> None:
        """Adopt presets created before SQLite (a meta.json file per preset directory)."""
        for d in sorted(self.files.iterdir()):
            meta_file = d / "meta.json"
            if not d.is_dir() or not meta_file.exists():
                continue
            with self._db() as db:
                if db.execute("SELECT 1 FROM presets WHERE id = ?", (d.name,)).fetchone():
                    continue
                m = json.loads(meta_file.read_text())
                db.execute(
                    "INSERT INTO presets (id, name, status, engine, quality, created, similarity,"
                    " similarity_normalized, wer, warnings) VALUES (?,?,?,?,?,?,?,?,?,?)",
                    (
                        d.name, m.get("name", d.name), m.get("status", "draft"), m.get("engine"),
                        m.get("quality"), m.get("created", datetime.now().isoformat(timespec="seconds")),
                        m.get("similarity"), m.get("similarity_normalized"), m.get("wer"),
                        json.dumps(m.get("warnings", [])),
                    ),
                )
                for rank, p in enumerate(sorted((d / "prompt").glob("*.pt"))):
                    db.execute(
                        "INSERT INTO prompts (preset_id, rank, path) VALUES (?,?,?)",
                        (d.name, rank, str(p.relative_to(d))),
                    )

    # -- presets ----------------------------------------------------------------------------

    def create(self, name: str, engine: str | None = None, quality: str | None = None) -> PresetRef:
        preset_id = f"{_slug(name)}-{uuid.uuid4().hex[:6]}"
        path = self._dir(preset_id)
        (path / "prompt").mkdir(parents=True)
        (path / "clips").mkdir()
        with self._db() as db:
            db.execute(
                "INSERT INTO presets (id, name, engine, quality, created) VALUES (?,?,?,?,?)",
                (preset_id, name, engine, quality, datetime.now().isoformat(timespec="seconds")),
            )
        return PresetRef(id=preset_id, name=name, path=path)

    def get(self, preset_id: str) -> PresetRef:
        return PresetRef(id=preset_id, name=self.meta(preset_id)["name"], path=self._dir(preset_id))

    def meta(self, preset_id: str) -> dict:
        with self._db() as db:
            row = db.execute("SELECT * FROM presets WHERE id = ?", (preset_id,)).fetchone()
        if row is None:
            raise KeyError(f"no such preset: {preset_id}")
        meta = dict(row)
        meta["warnings"] = json.loads(meta["warnings"] or "[]")
        return meta

    def update_meta(self, preset_id: str, **fields) -> None:
        unknown = set(fields) - _FIELDS
        if unknown:
            raise ValueError(f"unknown preset fields: {sorted(unknown)}")
        if not fields:
            return
        if "warnings" in fields:
            fields["warnings"] = json.dumps(fields["warnings"])
        assignments = ", ".join(f"{k} = ?" for k in fields)
        with self._db() as db:
            cur = db.execute(
                f"UPDATE presets SET {assignments} WHERE id = ?", (*fields.values(), preset_id)
            )
            if cur.rowcount == 0:
                raise KeyError(f"no such preset: {preset_id}")

    def mark_saved(self, preset_id: str) -> None:
        self.update_meta(preset_id, status="saved")

    def list(self, include_drafts: bool = False) -> list[PresetRef]:
        query = "SELECT id, name FROM presets"
        if not include_drafts:
            query += " WHERE status = 'saved'"
        query += " ORDER BY created DESC, rowid DESC"
        with self._db() as db:
            rows = db.execute(query).fetchall()
        return [PresetRef(id=r["id"], name=r["name"], path=self._dir(r["id"])) for r in rows]

    def delete(self, preset_id: str) -> None:
        with self._db() as db:
            db.execute("DELETE FROM presets WHERE id = ?", (preset_id,))  # cascades
        shutil.rmtree(self._dir(preset_id), ignore_errors=True)

    # -- prompts and clips ------------------------------------------------------------------

    def add_prompt(
        self, preset_id: str, rank: int, path: str, ref_text: str = "",
        similarity: float | None = None, wer: float | None = None, total: float | None = None,
    ) -> None:
        """`path` is relative to the preset directory."""
        with self._db() as db:
            db.execute(
                "INSERT OR REPLACE INTO prompts (preset_id, rank, path, ref_text, similarity, wer, total)"
                " VALUES (?,?,?,?,?,?,?)",
                (preset_id, rank, path, ref_text, similarity, wer, total),
            )

    def prompts(self, preset_id: str) -> list[dict]:
        with self._db() as db:
            rows = db.execute(
                "SELECT * FROM prompts WHERE preset_id = ? ORDER BY rank", (preset_id,)
            ).fetchall()
        return [dict(r) for r in rows]

    def prompt_path(self, preset_id: str, rank: int = 0) -> Path:
        with self._db() as db:
            row = db.execute(
                "SELECT path FROM prompts WHERE preset_id = ? AND rank = ?", (preset_id, rank)
            ).fetchone()
        if row is None:
            raise KeyError(f"preset {preset_id} has no prompt with rank {rank}")
        return self._dir(preset_id) / row["path"]

    def add_clip(
        self, preset_id: str, idx: int, path: str, text: str, held_out: bool,
        start_s: float, end_s: float,
    ) -> None:
        with self._db() as db:
            db.execute(
                "INSERT OR REPLACE INTO clips (preset_id, idx, path, text, held_out, start_s, end_s)"
                " VALUES (?,?,?,?,?,?,?)",
                (preset_id, idx, path, text, int(held_out), start_s, end_s),
            )

    def clips(self, preset_id: str) -> list[dict]:
        with self._db() as db:
            rows = db.execute(
                "SELECT * FROM clips WHERE preset_id = ? ORDER BY idx", (preset_id,)
            ).fetchall()
        return [dict(r) for r in rows]
