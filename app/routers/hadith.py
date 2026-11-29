import random
from datetime import date, datetime, timezone

from fastapi import APIRouter, HTTPException, Query

from app.services.data_loader import get_store
from app.utils.arabic import is_arabic, matcher
from app.utils.pagination import paginate

router = APIRouter()


def _collection(collection: str) -> dict:
    col = get_store().hadith_collections.get(collection)
    if not col:
        raise HTTPException(
            status_code=404,
            detail=f"Collection '{collection}' not found. See /v1/hadith/collections",
        )
    return col


def _summary(c: dict) -> dict:
    return {
        "id": c["id"],
        "name_ar": c["name_ar"],
        "name_en": c["name_en"],
        "total_hadith": c["total_hadith"],
        "sections_count": len(c["sections"]),
        "languages": c["languages"],
        "has_grades": c["has_grades"],
        "has_matn": c["id"] in get_store().hadith_matn,
        **({"about": c["about"]} if c["about"] else {}),
    }


def _with_section(h: dict, col: dict) -> dict:
    sec = next((s for s in col["sections"] if s["id"] == h["section_id"]), None)
    out = dict(h)
    if sec:
        out["section"] = {"id": sec["id"], "name_ar": sec["name_ar"], "name_en": sec["name_en"]}
    return out


@router.get("/collections", summary="List all hadith collections")
def list_collections():
    store = get_store()
    data = [_summary(c) for c in store.hadith_collections.values()]
    return {"success": True, "data": data, "total_hadith": sum(c["total_hadith"] for c in data)}


@router.get("/search", summary="Search hadith (Arabic diacritics-insensitive, or English)")
def search_hadith(
    q: str = Query(..., min_length=2, description="Search query"),
    collection: str | None = Query(None, description="Limit to one collection id"),
    lang: str | None = Query(None, pattern="^(ar|en)$", description="ar or en; detected from the query when omitted"),
    mode: str = Query("phrase", pattern="^(phrase|all|any)$"),
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
):
    store = get_store()
    cols = [_collection(collection)] if collection else list(store.hadith_collections.values())
    lang = lang or ("ar" if is_arabic(q) else "en")
    field = ("arabic",) if lang == "ar" else ("english", "narrator")
    test = matcher(q, mode)
    results = []
    for col in cols:
        hay = store.search_texts(("hadith", col["id"], lang), col["hadiths"], field)
        results.extend(h for h, t in zip(col["hadiths"], hay) if test(t))
    data, meta = paginate(results, page, per_page)
    return {"success": True, "data": data, "meta": {**meta, "query": q, "lang": lang}}


@router.get("/random", summary="A random hadith from any (or one) collection")
def random_any(collection: str | None = Query(None)):
    store = get_store()
    col = _collection(collection) if collection else random.choice(
        [c for c in store.hadith_collections.values() if c["hadiths"]]
    )
    return {"success": True, "data": _with_section(random.choice(col["hadiths"]), col)}


@router.get("/random/{collection}", summary="A random hadith from a collection")
def random_hadith(collection: str):
    col = _collection(collection)
    return {"success": True, "data": _with_section(random.choice(col["hadiths"]), col)}


@router.get("/daily", summary="Hadith of the day (same hadith for everyone on a given date)")
def daily_hadith(day: date | None = Query(None, alias="date", description="YYYY-MM-DD, default today (UTC)")):
    store = get_store()
    pool = store.hadith_selected
    if not pool:
        raise HTTPException(status_code=404, detail="No selected hadith available")
    d = day or datetime.now(timezone.utc).date()
    h = pool[d.toordinal() % len(pool)]
    return {"success": True, "data": {"date": d.isoformat(), **h}}


@router.get("/selected", summary="The curated hadith list used by the app's hadith card")
def selected_hadith():
    pool = get_store().hadith_selected
    return {"success": True, "data": pool, "count": len(pool)}


@router.get("/{collection}/sections", summary="List the books/chapters of a collection")
def list_sections(collection: str):
    col = _collection(collection)
    return {"success": True, "data": col["sections"], "count": len(col["sections"])}


@router.get("/{collection}/sections/{section_id}", summary="Hadith in one book/chapter")
def get_section(
    collection: str,
    section_id: int,
    page: int = Query(1, ge=1),
    per_page: int = Query(50, ge=1, le=200),
):
    col = _collection(collection)
    sec = next((s for s in col["sections"] if s["id"] == section_id), None)
    if not sec:
        raise HTTPException(status_code=404, detail="Section not found")
    items = [h for h in col["hadiths"] if h["section_id"] == section_id]
    data, meta = paginate(items, page, per_page)
    return {"success": True, "data": {"collection": col["id"], "section": sec, "hadiths": data}, "meta": meta}


@router.get("/{collection}/matn", summary="Structured matn with audio (nawawi40, qudsi40)")
def get_matn(collection: str):
    _collection(collection)
    m = get_store().hadith_matn.get(collection)
    if not m:
        raise HTTPException(status_code=404, detail="A structured matn is available for nawawi40 and qudsi40")
    return {"success": True, "data": m}


@router.get("/{collection}/{hadith_number}", summary="Get one hadith by its number")
def get_hadith(collection: str, hadith_number: int):
    col = _collection(collection)
    h = col["by_number"].get(hadith_number)
    if not h:
        raise HTTPException(status_code=404, detail="Hadith not found")
    return {"success": True, "data": _with_section(h, col)}


@router.get("/{collection}", summary="Get a collection (paginated hadith)")
def get_collection(
    collection: str,
    section: int | None = Query(None, description="Only hadith of this section"),
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
):
    col = _collection(collection)
    items = col["hadiths"]
    if section is not None:
        items = [h for h in items if h["section_id"] == section]
    data, meta = paginate(items, page, per_page)
    return {
        "success": True,
        "data": {**_summary(col), "sections": col["sections"], "hadiths": data},
        "meta": meta,
    }
