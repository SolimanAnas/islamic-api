"""The metadata sync must never copy a database or publish an unrelated change."""
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def test_database_copy_is_rejected(monkeypatch, tmp_path):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    spec = importlib.util.spec_from_file_location("sync", ROOT / "scripts/sync_from_tasbee7.py")
    sync = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sync)
    monkeypatch.setattr(sync, "DATA", tmp_path)
    with pytest.raises(SystemExit, match="Database copies are not permitted"):
        sync.copy(tmp_path / "never-exists.db", "tafsir/never-created.db")
    assert not list(tmp_path.iterdir())


def test_catalog_provenance_scope():
    manifest = json.loads((ROOT / "data/manifest.json").read_text())
    updates = manifest["catalog_sync"]
    assert updates["source_commit"] != manifest["source_commit"]
    assert set(updates["provenance"]) <= {
        "audio/reciters.json", "audio/stations.json",
        "audio/ayah-reciters.json", "books/risala.json"
    }
    assert {"audio/reciters.json", "audio/stations.json", "books/risala.json"} <= set(updates["provenance"])
    assert all(k in manifest["files"] for k in updates["provenance"])
