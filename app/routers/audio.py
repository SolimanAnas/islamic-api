import random

from fastapi import APIRouter, HTTPException, Query

from app.config import get_settings
from app.services.data_loader import get_store
from app.utils.arabic import matcher, normalize
from app.utils.pagination import paginate

router = APIRouter()


def _photo_url(r: dict) -> str | None:
    return f"{get_settings().APP_URL.rstrip('/')}/static/{r['photo']}" if r.get("photo") else None


def _surah_tracks(r: dict) -> list[dict]:
    store = get_store()
    missing = set(r.get("missing") or [])
    overrides = r.get("overrides") or {}
    tracks = []
    for s in store.quran_surahs:
        n = s["number"]
        if n in missing:
            continue
        key = f"{n:03d}"
        tracks.append({"surah": n, "name_ar": s["name_ar"], "name_en": s["name_transliteration"],
                       "url": overrides.get(key) or f"{r['baseUrl']}{key}.mp3"})
    return tracks


def _summary(r: dict) -> dict:
    out = {
        "id": str(r["id"]),
        "name": r["name"],
        "name_en": r.get("englishName"),
        "short_name": r.get("shortName"),
        "type": r["type"],
        "photo": r.get("photo"),
        "photo_url": _photo_url(r),
    }
    if r.get("deprecated"):
        out["deprecated"] = True
        if r.get("canonical_id"):
            out["canonical_id"] = r["canonical_id"]
    if r["type"] == "surah":
        out["base_url"] = r["baseUrl"]
        out["surah_count"] = 114 - len(r.get("missing") or [])
        if r.get("missing"):
            out["missing_surahs"] = r["missing"]
    else:
        out["track_count"] = len(r.get("items") or [])
    return out


def _reciter(reciter_id: str) -> dict:
    r = get_store().reciters_by_id.get(reciter_id)
    if not r:
        raise HTTPException(status_code=404, detail=f"Reciter '{reciter_id}' not found. See /v1/audio/reciters")
    return r


@router.get("/reciters", summary="List Quran reciters (full-surah and custom recordings)")
def list_reciters(
    q: str | None = Query(None, description="Filter by name (Arabic or English)"),
    type: str | None = Query(None, pattern="^(surah|custom|juz)$", description="surah, custom or juz"),
    complete: bool | None = Query(None, description="true: only reciters with all 114 surahs"),
):
    store = get_store()
    data = []
    test = matcher(q) if q else None
    for r in store.reciters:
        if type and r["type"] != type:
            continue
        if complete and (r["type"] != "surah" or r.get("missing")):
            continue
        if test and not test(normalize(f"{r['name']} {r.get('englishName') or ''} {r['id']}")):
            continue
        data.append(_summary(r))
    return {"success": True, "data": data, "count": len(data)}


@router.get("/reciters/{reciter_id}", summary="A reciter with every track URL")
def get_reciter(reciter_id: str):
    r = _reciter(reciter_id)
    tracks = _surah_tracks(r) if r["type"] == "surah" else [
        {"number": it.get("id"), "name": it.get("name"), "url": it.get("url")} for it in r.get("items") or []
    ]
    return {"success": True, "data": {**_summary(r), "tracks": tracks}}


@router.get("/reciters/{reciter_id}/surah/{surah}", summary="The MP3 URL of one surah by a reciter")
def get_reciter_surah(reciter_id: str, surah: int):
    r = _reciter(reciter_id)
    if not 1 <= surah <= 114:
        raise HTTPException(status_code=400, detail="Surah must be 1-114")
    if r["type"] != "surah":
        raise HTTPException(status_code=400, detail="This reciter has custom tracks; use /v1/audio/reciters/{id}")
    track = next((t for t in _surah_tracks(r) if t["surah"] == surah), None)
    if not track:
        raise HTTPException(status_code=404, detail="This reciter's recording of that surah is not available")
    return {"success": True, "data": {"reciter": _summary(r), **track}}


@router.get("/ayah-reciters", summary="Reciters with ayah-by-ayah audio (everyayah.com)")
def list_ayah_reciters(style: str | None = Query(None, description="murattal, mujawwad, muallim or warsh")):
    ar = get_store().ayah_reciters
    data = [r for r in ar.get("reciters", []) if not style or r.get("style") == style]
    return {"success": True, "data": data, "count": len(data), "url_pattern": ar.get("pattern"),
            "base_url": ar.get("base_url")}


@router.get("/ayah/{reciter_id}/{surah}/{ayah}", summary="The MP3 URL of a single ayah")
def get_ayah_audio(reciter_id: str, surah: int, ayah: int):
    store = get_store()
    ar = store.ayah_reciters
    r = next((x for x in ar.get("reciters", []) if x["id"] == reciter_id), None)
    if not r:
        raise HTTPException(status_code=404, detail="Reciter not found. See /v1/audio/ayah-reciters")
    if not store.ayah(surah, ayah):
        raise HTTPException(status_code=404, detail="Ayah not found")
    return {"success": True, "data": {"reciter": r, "surah": surah, "ayah": ayah,
                                      "url": f"{ar['base_url']}{r['folder']}/{surah:03d}{ayah:03d}.mp3"}}


@router.get("/ayah/{reciter_id}/{surah}", summary="Ayah-by-ayah MP3 URLs for a whole surah")
def get_surah_ayah_audio(reciter_id: str, surah: int):
    store = get_store()
    ar = store.ayah_reciters
    r = next((x for x in ar.get("reciters", []) if x["id"] == reciter_id), None)
    if not r:
        raise HTTPException(status_code=404, detail="Reciter not found. See /v1/audio/ayah-reciters")
    if not 1 <= surah <= 114:
        raise HTTPException(status_code=400, detail="Surah must be 1-114")
    count = store.quran_surahs[surah - 1]["ayah_count"]
    urls = [{"ayah": i, "url": f"{ar['base_url']}{r['folder']}/{surah:03d}{i:03d}.mp3"} for i in range(1, count + 1)]
    return {"success": True, "data": {"reciter": r, "surah": surah, "ayahs": urls}}


@router.get("/stations", summary="Quran radio stations (live streams, with fallback URLs)")
def list_radio_stations(
    q: str | None = Query(None, description="Filter by name (Arabic or English)"),
    page: int = Query(1, ge=1),
    per_page: int = Query(50, ge=1, le=200),
):
    store = get_store()
    items = store.radio_stations
    if q:
        test = matcher(q)
        items = [s for s in items if test(normalize(f"{s['name']} {s.get('name_en') or ''}"))]
    data, meta = paginate(items, page, per_page)
    return {"success": True, "data": data, "meta": meta}


@router.get("/stations/random", summary="A random radio station")
def random_station():
    return {"success": True, "data": random.choice(get_store().radio_stations)}


@router.get("/stations/{station_id}", summary="One radio station")
def get_station(station_id: int):
    station = get_store().radio_stations_by_id.get(station_id)
    if station is None:
        raise HTTPException(status_code=404, detail="Station not found")
    return {"success": True, "data": station}
