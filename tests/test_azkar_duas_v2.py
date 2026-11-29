"""Adhkar, Hisn al-Muslim and duas (v2)."""


def test_morning_adhkar_have_virtue_and_source(client):
    d = client.get("/v1/azkar/morning").json()
    assert d["count"] == 31
    assert all("source" in z and "fadl" in z for z in d["data"])
    assert d["section"]["audio"].endswith(".mp3")


def test_ruqyah(client):
    d = client.get("/v1/azkar/ruqyah").json()
    assert d["count"] == 34


def test_sections(client):
    ids = [s["id"] for s in client.get("/v1/azkar/sections").json()["data"]]
    assert ids == ["morning", "evening", "sleeping", "post-salah", "ruqyah", "hisn"]


def test_sleeping_audio_is_absolute(client):
    for z in client.get("/v1/azkar/sleeping").json()["data"]:
        if z.get("audio"):
            assert z["audio"].startswith("https://")


def test_hisn_is_complete(client):
    chapters = client.get("/v1/azkar/hisn/chapters").json()["data"]
    assert len(chapters) == 132
    assert sum(c["items_count"] for c in chapters) == 267
    assert all(c["items_count"] > 0 for c in chapters)


def test_hisn_items_carry_references(client):
    ch = client.get("/v1/azkar/hisn/1").json()["data"]
    item = ch["items"][0]
    assert item["number"] == 1 and item["reference"] and item["source_short"]
    assert item["audio"].startswith("https://")
    assert ch["category"] == "sleep"


def test_hisn_v1_slug_still_works(client):
    assert client.get("/v1/azkar/hisn/ch-27").json()["data"]["id"] == 27


def test_hisn_categories(client):
    cats = client.get("/v1/azkar/hisn/categories").json()["data"]
    assert sum(c["chapters"] for c in cats) == 132
    assert all(c["name_ar"] and c["name_en"] for c in cats)


def test_azkar_search_spans_hisn(client):
    d = client.get("/v1/azkar/search?q=اللهم بك اصبحنا").json()
    assert d["meta"]["total"] >= 1


def test_bustan(client):
    d = client.get("/v1/duas/bustan").json()["data"]
    assert len(d["chapters"]) == 15
    assert set(d["categories"]) == {"intro", "quran", "sunnah"}
    ch = client.get("/v1/duas/bustan/4").json()["data"]
    assert ch["items"][0]["text"].startswith("﴿")
    assert ch["items"][0]["reference"]


def test_dua_search_covers_bustan(client):
    d = client.get("/v1/duas/search?q=ربنا تقبل منا").json()
    assert any(it["book"] == "bustan" for it in d["data"])
