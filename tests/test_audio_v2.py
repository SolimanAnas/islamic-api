"""Reciters, ayah audio and radio (v2)."""


def test_all_app_reciters(client):
    d = client.get("/v1/audio/reciters").json()
    assert d["count"] == 260
    assert not {"220", "92", "245"} & {r["id"] for r in d["data"]}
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

def test_legacy_reciter_ids_preserve_original_recordings(client):
    expected = {"220": ("9", "https://server11.mp3quran.net/ahmad_nu/"),
                "92": ("dosari", "https://server11.mp3quran.net/yasser/"),
                "245": ("mansour-al-salmi", "https://server14.mp3quran.net/mansor/")}
    for old, (canonical, base) in expected.items():
        data = client.get(f"/v1/audio/reciters/{old}").json()["data"]
        assert data["id"] == old and data["deprecated"] and data["canonical_id"] == canonical
        assert client.get(f"/v1/audio/reciters/{old}/surah/1").json()["data"]["url"] == base + "001.mp3"
        assert client.get(f"/v1/audio/reciters/{canonical}").status_code == 200


def test_radio_order_and_legacy_ids(client):
    rows = client.get("/v1/audio/stations?per_page=200").json()["data"]
    assert rows[0]["id"] == 2 and "مكة" in rows[0]["name"] and "Makkah" in rows[0]["name_en"]
    assert rows[1]["id"] == 1 and "القاهرة" in rows[1]["name"] and "Cairo" in rows[1]["name_en"]
    assert {s["id"] for s in rows} == set(range(1, 174))
    cairo = client.get("/v1/audio/stations/1").json()["data"]
    assert cairo == rows[1] and cairo["url"].startswith("https://service.webvideocore.net/")
    assert cairo["fallbacks"] == ["https://radio.xecod.com/station/quran-cairo"]
    assert cairo["legacyUrls"] == ["https://stream.radiojar.com/8s5u5tpdtwzuv"]
    assert client.get("/v1/audio/stations/2").json()["data"] == rows[0]
