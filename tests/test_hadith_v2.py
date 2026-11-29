"""Hadith v2: one record shape for every collection, sections, matn, daily."""

import pytest

COLLECTIONS = ["bukhari", "muslim", "abudawud", "tirmidhi", "nasai", "ibnmajah", "mishkat",
               "riyad_assalihin", "bulugh_almaram", "aladab_almufrad", "shamail_muhammadiyah",
               "qudsi40", "nawawi40"]


def test_thirteen_collections(client):
    d = client.get("/v1/hadith/collections").json()
    assert [c["id"] for c in d["data"]] == COLLECTIONS
    assert d["total_hadith"] > 44000


@pytest.mark.parametrize("cid", COLLECTIONS)
def test_sections_account_for_every_hadith(client, cid):
    col = client.get(f"/v1/hadith/{cid}?per_page=1").json()["data"]
    assert sum(s["hadith_count"] for s in col["sections"]) == col["total_hadith"]


@pytest.mark.parametrize("cid", COLLECTIONS)
def test_first_hadith_has_unified_fields(client, cid):
    h = client.get(f"/v1/hadith/{cid}?per_page=1").json()["data"]["hadiths"][0]
    for key in ("collection", "number", "section_id", "arabic", "english", "narrator", "grades"):
        assert key in h
    assert h["arabic"].strip()


def test_bukhari_1_is_in_revelation(client):
    h = client.get("/v1/hadith/bukhari/1").json()["data"]
    assert h["section"]["name_en"] == "Revelation"
    assert h["section"]["name_ar"]


def test_bukhari_unassigned_hadith_were_placed_by_range(client):
    sections = client.get("/v1/hadith/bukhari/sections").json()["data"]
    assert next(s for s in sections if s["id"] == 0)["hadith_count"] < 10


def test_section_endpoint(client):
    d = client.get("/v1/hadith/bukhari/sections/2?per_page=200").json()
    assert d["data"]["section"]["name_en"] == "Belief"
    assert all(h["section_id"] == 2 for h in d["data"]["hadiths"])


def test_grades_present_for_sunan(client):
    h = client.get("/v1/hadith/abudawud/1").json()["data"]
    assert h["grades"]


def test_english_collections(client):
    h = client.get("/v1/hadith/riyad_assalihin/1").json()["data"]
    assert h["english"] and h["narrator"]


def test_arabic_search_ignores_tashkeel(client):
    d = client.get("/v1/hadith/search?q=انما الاعمال بالنيات&collection=bukhari").json()
    assert any(h["number"] == 1 for h in d["data"])


def test_english_search(client):
    d = client.get("/v1/hadith/search?q=intended&collection=nawawi40").json()
    assert d["meta"]["lang"] == "en" and d["meta"]["total"] >= 1


def test_daily_is_stable(client):
    a = client.get("/v1/hadith/daily?date=2027-01-01").json()["data"]
    b = client.get("/v1/hadith/daily?date=2027-01-01").json()["data"]
    assert a == b


def test_matn(client):
    m = client.get("/v1/hadith/nawawi40/matn").json()["data"]
    assert len(m["hadiths"]) == 42
    assert client.get("/v1/hadith/bukhari/matn").status_code == 404


def test_unknown_collection(client):
    r = client.get("/v1/hadith/nope/1")
    assert r.status_code == 404
    assert r.json()["success"] is False
