"""Reciters, ayah audio and radio (v2)."""


def test_all_app_reciters(client):
    d = client.get("/v1/audio/reciters").json()
    assert d["count"] == 263
    assert all(r["name_en"] for r in d["data"])


def test_filters(client):
    surah = client.get("/v1/audio/reciters?type=surah").json()["data"]
    assert surah and all(r["type"] == "surah" for r in surah)
    complete = client.get("/v1/audio/reciters?complete=true").json()["data"]
    assert all(r["surah_count"] == 114 for r in complete)
    found = client.get("/v1/audio/reciters?q=المنشاوي").json()["data"]
    assert any(r["id"] == "minshawi_new" for r in found)


def test_reciter_tracks_and_photo(client):
    r = client.get("/v1/audio/reciters/basit_murattal").json()["data"]
    assert len(r["tracks"]) == 114
    assert r["tracks"][0]["url"].endswith("/001.mp3")
    assert r["photo_url"].endswith(".webp")
    assert client.get("/static/" + r["photo"]).status_code == 200


def test_missing_surahs_are_skipped(client):
    r = client.get("/v1/audio/reciters/104").json()["data"]
    assert 5 not in [t["surah"] for t in r["tracks"]]
    assert client.get("/v1/audio/reciters/104/surah/5").status_code == 404


def test_overrides_apply(client):
    t = client.get("/v1/audio/reciters/ahmed-kaseb/surah/99").json()["data"]
    assert t["url"] == "https://media.way2quran.com/ahmed-kaseb/hafs-an-asim/99.mp3"


def test_custom_reciter_tracks(client):
    r = client.get("/v1/audio/reciters/minshawi_new").json()["data"]
    assert r["type"] == "custom" and r["track_count"] == len(r["tracks"]) > 0
    assert all(t["url"].startswith("https://") for t in r["tracks"])


def test_ayah_audio(client):
    d = client.get("/v1/audio/ayah/afasy/2/255").json()["data"]
    assert d["url"] == "https://everyayah.com/data/Alafasy_128kbps/002255.mp3"
    assert len(client.get("/v1/audio/ayah/afasy/1").json()["data"]["ayahs"]) == 7


def test_stations(client):
    d = client.get("/v1/audio/stations?per_page=200").json()
    assert d["meta"]["total"] == 173
    assert any(s.get("fallbacks") for s in d["data"])
    assert client.get("/v1/audio/stations/1").json()["data"]["name_en"]
