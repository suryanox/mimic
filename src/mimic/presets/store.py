"""Create, list, load and delete presets under data/presets/.

A preset starts as a "draft" (so the user can preview it) and becomes "saved" on request.
"""

from __future__ import annotations

import json
import re
import shutil
import uuid
from datetime import datetime
from pathlib import Path

from mimic import paths
from mimic.types import PresetRef


def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "voice"


class PresetStore:
    def __init__(self, root: str | Path | None = None) -> None:
        self.root = Path(root) if root else paths.PRESETS

    def _dir(self, preset_id: str) -> Path:
        return self.root / preset_id

    def create(self, name: str, **extra) -> PresetRef:
        preset_id = f"{_slug(name)}-{uuid.uuid4().hex[:6]}"
        path = self._dir(preset_id)
        (path / "prompt").mkdir(parents=True)
        (path / "clips").mkdir()
        meta = {
            "id": preset_id,
            "name": name,
            "created": datetime.now().isoformat(timespec="seconds"),
            "status": "draft",
            **extra,
        }
        (path / "meta.json").write_text(json.dumps(meta, indent=2))
        return PresetRef(id=preset_id, name=name, path=path)

    def get(self, preset_id: str) -> PresetRef:
        path = self._dir(preset_id)
        if not (path / "meta.json").exists():
            raise KeyError(f"no such preset: {preset_id}")
        return PresetRef(id=preset_id, name=self.meta(preset_id)["name"], path=path)

    def meta(self, preset_id: str) -> dict:
        return json.loads((self._dir(preset_id) / "meta.json").read_text())

    def update_meta(self, preset_id: str, **fields) -> None:
        meta = self.meta(preset_id)
        meta.update(fields)
        (self._dir(preset_id) / "meta.json").write_text(json.dumps(meta, indent=2))

    def mark_saved(self, preset_id: str) -> None:
        self.update_meta(preset_id, status="saved")

    def list(self, include_drafts: bool = False) -> list[PresetRef]:
        if not self.root.exists():
            return []
        metas = []
        for d in self.root.iterdir():
            if (d / "meta.json").exists():
                m = json.loads((d / "meta.json").read_text())
                if include_drafts or m.get("status") == "saved":
                    metas.append(m)
        metas.sort(key=lambda m: m.get("created", ""), reverse=True)
        return [PresetRef(id=m["id"], name=m["name"], path=self._dir(m["id"])) for m in metas]

    def delete(self, preset_id: str) -> None:
        shutil.rmtree(self._dir(preset_id), ignore_errors=True)
