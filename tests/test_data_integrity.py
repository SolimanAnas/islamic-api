"""The data files are intact and match data/manifest.json written by the sync script."""

import hashlib
import json
from zoneinfo import ZoneInfo

import pytest

from app.config import DATA_DIR, STATIC_DIR

MANIFEST = json.loads((DATA_DIR / "manifest.json").read_text(encoding="utf-8"))


def test_manifest_points_at_tasbee7():
    assert MANIFEST["source"].endswith("SolimanAnas/Tasbee7")
    assert len(MANIFEST["files"]) > 40


@pytest.mark.parametrize("rel", sorted(MANIFEST["files"]))
def test_file_matches_manifest(rel):
    path = DATA_DIR / rel
    assert path.exists(), rel
    assert hashlib.sha256(path.read_bytes()).hexdigest() == MANIFEST["files"][rel]["sha256"], rel


def test_no_broken_utf8_anywhere():
    """v1 shipped hadith files with U+FFFD characters; Tasbee7's copies are fixed."""
    for p in DATA_DIR.rglob("*.json"):
        assert "\ufffd" not in p.read_text(encoding="utf-8"), p


def test_quran_has_no_bom():
    data = json.loads((DATA_DIR / "quran/quran.json").read_text(encoding="utf-8"))
    assert not data[0]["text_uthmani"].startswith("\ufeff")
    assert data[0]["text_clean"] == "بسم الله الرحمن الرحيم"


def test_every_city_has_a_valid_time_zone():
    cities = json.loads((DATA_DIR / "prayer/cities.json").read_text(encoding="utf-8"))
    assert len(cities) >= 600
    for name, c in cities.items():
        ZoneInfo(c["tz"])
        assert -90 <= c["lat"] <= 90 and -180 <= c["lng"] <= 180, name
        assert c["country"] and c["country_code"], name


def test_reciter_photos_exist():
    reciters = json.loads((DATA_DIR / "audio/reciters.json").read_text(encoding="utf-8"))["reciters"]
    for r in reciters:
        if r.get("photo"):
            assert (STATIC_DIR / r["photo"]).exists(), r["photo"]


def test_book_covers_exist():
    lib = json.loads((DATA_DIR / "books/risala.json").read_text(encoding="utf-8"))
    for b in lib["books"]:
        if b.get("cover"):
            assert (STATIC_DIR / b["cover"]).exists(), b["cover"]


def test_haramain_checksums_without_mirrors():
    import re

    catalog = json.loads((DATA_DIR / "books/risala.json").read_text(encoding="utf-8"))
    assert len(catalog["books"]) == 19
    for book in catalog["books"]:
        assert re.fullmatch(r"[0-9a-f]{64}", book["sha256"])
        assert book["pdf"].startswith("https://risala.prh.gov.sa/")
        assert "mirror" not in book
