"""Quran structure, translations, QPC text and search (v2)."""

import pytest


def data(client, url):
    r = client.get(url)
    assert r.status_code == 200, r.text
    return r.json()["data"]


class TestStructure:
    def test_ayah_carries_its_position(self, client):
        a = data(client, "/v1/quran/ayah/2/255")
        assert a["number"] == 262
        assert (a["page"], a["juz"], a["hizb"], a["hizb_quarter"], a["manzil"]) == (42, 3, 5, 17, 1)
        assert a["text_qpc"]

    def test_ayah_by_number(self, client):
        assert data(client, "/v1/quran/ayah/6236")["surah"] == 114
        assert client.get("/v1/quran/ayah/6237").status_code == 404

    @pytest.mark.parametrize("juz,start", [(1, (1, 1)), (2, (2, 142)), (15, (17, 1)), (30, (78, 1))])
    def test_juz_starts(self, client, juz, start):
        d = data(client, f"/v1/quran/juz/{juz}")
        assert (d["start"]["surah"], d["start"]["ayah"]) == start

    def test_juz_30_ends_with_an_nas(self, client):
        d = data(client, "/v1/quran/juz/30")
        assert d["end"] == {"surah": 114, "ayah": 6}
        assert d["ayah_count"] == 564

    def test_page_was_empty_in_v1(self, client):
        d = data(client, "/v1/quran/page/1")
        assert d["ayah_count"] == 7
        assert data(client, "/v1/quran/page/604")["start"] == {"surah": 112, "ayah": 1}

    def test_units_cover_the_whole_quran(self, client):
        s = data(client, "/v1/quran/structure")
        for unit, n in (("juz", 30), ("hizb", 60), ("hizb_quarters", 240), ("pages", 604), ("manzils", 7)):
            assert len(s[unit]) == n
            assert sum(u["ayah_count"] for u in s[unit]) == 6236

    def test_hizb_and_quarter(self, client):
        assert data(client, "/v1/quran/hizb/1")["end"] == data(client, "/v1/quran/hizb-quarter/4")["end"]
        assert client.get("/v1/quran/hizb/61").status_code == 400

    def test_sajdas(self, client):
        d = client.get("/v1/quran/sajdas").json()
        assert d["count"] == 15
        assert all(a["sajda"] for a in d["data"])
        assert data(client, "/v1/quran/ayah/1/1")["sajda"] is False

    def test_surah_metadata(self, client):
        s = data(client, "/v1/quran/surahs")
        assert len(s) == 114
        baqarah = s[1]
        assert baqarah["revelation_type"] == "medinan"
        assert (baqarah["start_page"], baqarah["end_page"]) == (2, 49)
        assert s[0]["revelation_type"] == "meccan"
        assert len(data(client, "/v1/quran/surahs?revelation_type=medinan")) == 28

    def test_basmala_is_not_part_of_ayah_1(self, client):
        assert data(client, "/v1/quran/ayah/2/1")["text_uthmani"] == "الٓمٓ"
        assert data(client, "/v1/quran/ayah/1/1")["text_clean"] == "بسم الله الرحمن الرحيم"
        assert data(client, "/v1/quran/ayah/9/1")["text_clean"].startswith("براءه")
        surahs = data(client, "/v1/quran/surahs")
        assert surahs[1]["bismillah"] and not surahs[8]["bismillah"] and not surahs[0]["bismillah"]

    def test_surah_range(self, client):
        d = data(client, "/v1/quran/surah/2?from=255&to=257")
        assert [a["ayah"] for a in d["ayahs"]] == [255, 256, 257]
        assert client.get("/v1/quran/surah/2?from=300").status_code == 400


class TestTranslations:
    def test_list(self, client):
        ids = {t["id"] for t in data(client, "/v1/quran/translations")}
        assert ids == {"ar.muyassar", "en.sahih", "tr.diyanet", "ur.junagarhi", "ku.asan"}

    def test_inline_translations_by_language_code(self, client):
        a = data(client, "/v1/quran/ayah/1/1?translation=en,ur")
        assert set(a["translations"]) == {"en.sahih", "ur.junagarhi"}
        assert a["translations"]["en.sahih"].startswith("In the name of Allah")

    def test_all(self, client):
        a = data(client, "/v1/quran/ayah/1/2?translation=all")
        assert len(a["translations"]) == 5

    def test_unknown_translation(self, client):
        assert client.get("/v1/quran/ayah/1/1?translation=xx").status_code == 400

    def test_translation_surah(self, client):
        d = data(client, "/v1/quran/translations/tr/112")
        assert len(d["ayahs"]) == 4


class TestSearch:
    def test_without_tashkeel_finds_uthmani(self, client):
        d = client.get("/v1/quran/search?q=الحمد لله رب العالمين").json()
        assert any(a["surah"] == 1 and a["ayah"] == 2 for a in d["data"])

    @pytest.mark.parametrize("q,surah,ayah", [
        ("السماوات والأرض", 2, 164),
        ("وأقيموا الصلاة وآتوا الزكاة", 2, 43),
        ("إبراهيم", 2, 124),
        ("علم القرآن", 55, 2),
        ("بما أنزل إليك", 2, 4),
    ])
    def test_standard_spelling_finds_uthmani(self, client, q, surah, ayah):
        d = client.get(f"/v1/quran/search?q={q}&surah={surah}&per_page=100").json()
        assert any(a["ayah"] == ayah for a in d["data"]), q

    def test_with_tashkeel(self, client):
        d = client.get("/v1/quran/search?q=ٱلرَّحْمَٰنِ&surah=1").json()
        assert d["meta"]["total"] == 2

    def test_all_words_mode(self, client):
        d = client.get("/v1/quran/search?q=السماوات كرسيه&mode=all").json()
        assert any(a["surah"] == 2 and a["ayah"] == 255 for a in d["data"])

    def test_english_query_searches_translation(self, client):
        d = client.get("/v1/quran/search?q=Lord of the worlds&per_page=5").json()
        assert d["meta"]["searched"] == "en.sahih"
        assert d["data"][0]["translations"]["en.sahih"]

    def test_juz_filter(self, client):
        d = client.get("/v1/quran/search?q=الله&juz=30&per_page=100").json()
        assert d["data"] and all(a["juz"] == 30 for a in d["data"])


class TestExtras:
    def test_popular(self, client):
        d = client.get("/v1/quran/popular").json()
        assert d["count"] >= 40
        kursi = next(p for p in d["data"] if p["surah"] == 2 and p["from"] == 255)
        assert kursi["ayahs"][0]["ayah"] == 255

    def test_random_in_surah(self, client):
        assert data(client, "/v1/quran/random?surah=112")["surah"] == 112
