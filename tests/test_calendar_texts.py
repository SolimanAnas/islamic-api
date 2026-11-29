"""Hijri calendar, mutun, books and thabat."""


def test_conversions(client):
    h = client.get("/v1/calendar/to-hijri?date=2027-02-08").json()["data"]["hijri"]
    assert (h["year"], h["month"], h["day"]) == (1448, 9, 1)
    assert h["month_name_ar"] == "رمضان"
    g = client.get("/v1/calendar/to-gregorian?year=1448&month=10&day=1").json()["data"]["gregorian"]
    assert g["date"] == "2027-03-09"


def test_adjustment(client):
    h = client.get("/v1/calendar/to-hijri?date=2027-02-08&adjust=-1").json()["data"]["hijri"]
    assert h["day"] == 30 or h["day"] == 29


def test_out_of_range(client):
    assert client.get("/v1/calendar/to-hijri?date=1900-01-01").status_code == 400


def test_occasions(client):
    occ = {o["id"]: o for o in client.get("/v1/calendar/occasions?year=1448").json()["data"]}
    assert occ["ramadan_start"]["gregorian"] == "2027-02-08"
    assert occ["arafah"]["hijri"] == "1448-12-09"


def test_month_and_white_days(client):
    m = client.get("/v1/calendar/month?year=1448&month=9").json()["data"]
    assert len(m["days"]) == m["length"] in (29, 30)
    w = client.get("/v1/calendar/white-days?year=1448").json()["data"]
    assert len(w) == 12 and len(w[0]["gregorian"]) == 3


def test_mutun_list(client):
    ids = [m["id"] for m in client.get("/v1/mutun").json()["data"]]
    assert ids == ["tuhfa", "jazariyya", "ajurrumiyya", "nahw-kids"]


def test_tuhfa_bayt_with_timed_audio(client):
    d = client.get("/v1/mutun/tuhfa/1").json()["data"]
    assert d["a"] and d["b"] and d["sharh"]
    timed = [r for r in d["audio"] if "start" in r]
    assert timed and timed[0]["end"] > timed[0]["start"]


def test_matn_chapter(client):
    d = client.get("/v1/mutun/jazariyya?chapter=1").json()["data"]
    assert d["abyat"][0]["n"] == 1
    assert client.get("/v1/mutun/nope").status_code == 404


def test_nahw_kids(client):
    d = client.get("/v1/mutun/nahw-kids?level=l1").json()["data"]
    assert d["levels"][0]["lessons"]


def test_books(client):
    lib = client.get("/v1/books/risala").json()
    assert lib["count"] == 19
    book = lib["data"]["books"][0]
    assert book["pdf"].endswith(".pdf") and book["cover_url"]


def test_thabat(client):
    d = client.get("/v1/thabat").json()
    assert d["sections"]["ayat"]["count"] == 13
    assert client.get("/v1/thabat/dua").json()["count"] == 10
