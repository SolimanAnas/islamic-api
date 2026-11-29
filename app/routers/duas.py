from fastapi import APIRouter, HTTPException, Query

from app.services.blocks import flatten_chapter
from app.services.data_loader import get_store
from app.utils.arabic import matcher
from app.utils.pagination import paginate

router = APIRouter()

BUSTAN = {"id": "bustan", "title": "بستان الدعاء", "title_en": "Bustan ad-Du'a (Garden of Supplication)"}


def _bustan_chapters(category: str | None = None) -> list[dict]:
    book = get_store().dua_book
    return [flatten_chapter(c) for c in book.get("hadiths", []) if not category or c.get("cat") == category]


@router.get("/books", summary="List the dua books")
def list_dua_books():
    store = get_store()
    data = [
        {"id": b["id"], "title": b["title"], "groups": b["groups"], "items_count": len(b["items"])}
        for b in store.dua_books.values()
    ]
    chapters = _bustan_chapters()
    data.insert(0, {**BUSTAN, "chapters": len(chapters),
                    "items_count": sum(len(c["items"]) for c in chapters), "endpoint": "/v1/duas/bustan"})
    return {"success": True, "data": data}


@router.get("/bustan", summary="Bustan ad-Du'a: virtues and etiquette of dua, and duas from the Quran and Sunnah")
def get_bustan(
    category: str | None = Query(None, description="intro, quran or sunnah"),
    raw: bool = Query(False, description="Return the original block structure"),
):
    book = get_store().dua_book
    chapters = (
        [c for c in book.get("hadiths", []) if not category or c.get("cat") == category]
        if raw else _bustan_chapters(category)
    )
    return {"success": True, "data": {**BUSTAN, "categories": book.get("categories", {}), "chapters": chapters}}


@router.get("/bustan/{chapter}", summary="One chapter of Bustan ad-Du'a")
def get_bustan_chapter(chapter: int):
    for c in get_store().dua_book.get("hadiths", []):
        if c.get("n") == chapter:
            return {"success": True, "data": flatten_chapter(c)}
    raise HTTPException(status_code=404, detail="Chapter not found")


@router.get("/search", summary="Search all duas (Arabic, diacritics-insensitive)")
def search_duas(
    q: str = Query(..., min_length=2, description="Search query"),
    mode: str = Query("phrase", pattern="^(phrase|all|any)$"),
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
):
    store = get_store()
    items = []
    for c in _bustan_chapters():
        items.extend({**it, "book": "bustan", "chapter": c["number"], "chapter_title": c.get("title")}
                     for it in c["items"])
    for book in store.dua_books.values():
        items.extend({**it, "book": book["id"]} for it in book["items"])
    hay = store.search_texts("duas", items, ("text", "ar", "arabic", "reference", "ref", "group"))
    test = matcher(q, mode)
    results = [it for it, h in zip(items, hay) if test(h)]
    data, meta = paginate(results, page, per_page)
    return {"success": True, "data": data, "meta": {**meta, "query": q}}


@router.get("/{book_id}", summary="Get a dua book")
def get_dua_book(book_id: str):
    if book_id == "bustan":
        return get_bustan(None, False)
    book = get_store().dua_books.get(book_id)
    if not book:
        raise HTTPException(status_code=404, detail=f"Book '{book_id}' not found")
    return {"success": True, "data": book}
