"""Offline prayer times, qibla and cities."""


def times(client, query):
    r = client.get(f"/v1/prayer/times?{query}")
    assert r.status_code == 200, r.text
    return r.json()["data"]


def test_cairo_known_day(client):
    d = times(client, "city=القاهرة&date=2026-11-29")
    # Same minutes as the app's adhan.js for this date (Egyptian method).
    assert (d["fajr"], d["sunrise"], d["dhuhr"], d["asr"], d["maghrib"], d["isha"]) == (
        "05:00", "06:32", "11:44", "14:35", "16:55", "18:17")
    assert d["method"]["id"] == "Egyptian"
    assert d["location"]["tz"] == "Africa/Cairo"
    assert d["iso"]["fajr"].startswith("2026-11-29T05:00")


def test_english_city_name(client):
    d = times(client, "city=Karachi&date=2026-11-29")
    assert d["location"]["country_code"] == "PK"
    assert d["method"]["id"] == "Karachi" and d["madhab"] == "hanafi"


def test_makkah_umm_al_qura_isha_interval(client):
    d = times(client, "city=Makkah&date=2026-03-20")
    assert d["method"]["id"] == "UmmAlQura"
    h, m = map(int, d["maghrib"].split(":"))
    h2, m2 = map(int, d["isha"].split(":"))
    assert (h2 * 60 + m2) - (h * 60 + m) == 90


def test_coordinates_use_nearest_city_zone(client):
    d = times(client, "lat=51.51&lon=-0.13&date=2026-06-21")
    assert d["location"]["tz"] == "Europe/London" and d["location"]["tz_source"] == "nearest-city"
    # High latitude: the recommended rule keeps Fajr and Isha apart.
    assert d["method"]["high_latitude_rule"] == "seventhofthenight"
    assert d["fajr"] != d["isha"]


def test_explicit_tz_and_estimated_tz(client):
    assert times(client, "lat=0&lon=0&tz=UTC")["location"]["tz"] == "UTC"
    d = times(client, "lat=-40&lon=-120")  # open ocean: no city nearby
    assert d["location"]["tz_source"] == "estimated-from-longitude"


def test_method_and_adjustments(client):
    base = times(client, "city=Dubai&date=2026-11-29&method=MWL")
    adj = times(client, "city=Dubai&date=2026-11-29&method=MWL&adjustments=fajr:2")
    fh, fm = map(int, base["fajr"].split(":"))
    ah, am = map(int, adj["fajr"].split(":"))
    assert (ah * 60 + am) - (fh * 60 + fm) == 2
    assert base["method"]["id"] == "MuslimWorldLeague"


def test_errors(client):
    assert client.get("/v1/prayer/times").status_code == 400
    assert client.get("/v1/prayer/times?city=Atlantis").status_code == 404
    assert client.get("/v1/prayer/times?city=Cairo&method=Nope").status_code == 400
    assert client.get("/v1/prayer/times?city=Cairo&tz=Mars/Base").status_code == 400
    assert client.get("/v1/prayer/times?city=Cairo&adjustments=bad").status_code == 400


def test_hijri_date_included(client):
    d = times(client, "city=Riyadh&date=2027-02-08")
    assert d["date"]["hijri"]["date"] == "1448-09-01"


def test_calendar(client):
    d = client.get("/v1/prayer/calendar?city=Dubai&year=2027&month=2").json()["data"]
    assert len(d["days"]) == 28
    assert d["days"][0]["date"] == "2027-02-01"


def test_next(client):
    n = client.get("/v1/prayer/next?city=Riyadh").json()["data"]["next"]
    assert n["prayer"] in ("fajr", "sunrise", "dhuhr", "asr", "maghrib", "isha")
    assert n["in_minutes"] >= 0


def test_qibla(client):
    d = client.get("/v1/prayer/qibla?city=London").json()["data"]
    assert 118 < d["bearing"] < 120 and d["compass"] == "ESE"
    assert 4700 < d["distance_km"] < 4900


def test_methods(client):
    ids = [m["id"] for m in client.get("/v1/prayer/methods").json()["data"]]
    assert {"MuslimWorldLeague", "Egyptian", "UmmAlQura", "Dubai", "Karachi", "Turkey"} <= set(ids)


def test_cities_by_country_and_english_search(client):
    eg = client.get("/v1/prayer/cities?country=EG").json()
    assert eg["count"] > 100
    assert client.get("/v1/prayer/cities?q=karachi").json()["count"] >= 1
    assert client.get("/v1/prayer/countries").json()["count"] > 40
