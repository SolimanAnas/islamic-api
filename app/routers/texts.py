"""Learning texts (mutun), the PDF library and the thabat (steadfastness) collection."""

from fastapi import APIRouter, HTTPException, Query

from app.config import get_settings
from app.services.data_loader import MUTUN, get_store

mutun_router = APIRouter()
books_router = APIRouter()
thabat_router = APIRouter()

KIDS_ID = "nahw-kids"


def _matn(matn_id: str) -> dict:
    m = get_store().mutun.get(matn_id)
    if not m:
        raise HTTPException(status_code=404, detail=f"Matn '{matn_id}' not found. See /v1/mutun")
    return m


def _units_key(m: dict) -> str:
    return "abyat" if "abyat" in m else "units"


def _summary(matn_id: str, m: dict) -> dict:
    key = _units_key(m)
    return {
        "id": matn_id,
        "subject": MUTUN[matn_id][0],
        "title": m.get("title"),
        "short": m.get("short"),
        "author": m.get("author"),
        "source": m.get("source"),
        "source_url": m.get("sourceUrl"),
        "kind": "nazm" if key == "abyat" else "nathr",
        "count": len(m.get(key, [])),
        "chapters": len(m.get("chapters", [])),
        "audio_reciters": len((m.get("audio") or {}).get("reciters", [])),
    }


@mutun_router.get("", summary="Tajweed and Arabic grammar texts (Tuhfat al-Atfal, al-Jazariyya, al-Ajurrumiyya...)")
def list_mutun():
    store = get_store()
    data = [_summary(k, m) for k, m in store.mutun.items()]
    if store.nahw_kids:
        data.append({"id": KIDS_ID, "subject": "nahw", "title": "النحو للأطفال", "kind": "lessons",
                     "count": sum(len(lv.get("lessons", [])) for lv in store.nahw_kids.get("levels", [])),
                     "chapters": len(store.nahw_kids.get("levels", [])), "note": store.nahw_kids.get("note")})
    return {"success": True, "data": data}


@mutun_router.get("/nahw-kids", summary="Arabic grammar lessons for children, in levels")
def nahw_kids(level: str | None = Query(None, description="Level id, e.g. l1")):
    kids = get_store().nahw_kids
    levels = kids.get("levels", [])
    if level:
        levels = [lv for lv in levels if lv.get("id") == level]
        if not levels:
            raise HTTPException(status_code=404, detail="Level not found")
    return {"success": True, "data": {"note": kids.get("note"), "levels": levels}}


@mutun_router.get("/{matn_id}", summary="A whole matn: text, simplified explanation (sharh) and audio")
def get_matn(matn_id: str, chapter: int | None = Query(None, ge=1, description="Only this chapter (1-based)")):
    m = _matn(matn_id)
    key = _units_key(m)
    units = m.get(key, [])
    chapters = m.get("chapters", [])
    if chapter:
        if chapter > len(chapters):
            raise HTTPException(status_code=404, detail="Chapter not found")
        start = chapters[chapter - 1]["from"]
        end = chapters[chapter]["from"] - 1 if chapter < len(chapters) else len(units)
        units = [u for u in units if start <= u["n"] <= end]
    return {"success": True, "data": {**_summary(matn_id, m), "sharh_note": m.get("sharhNote"),
                                      "audio": m.get("audio"), "chapter_list": chapters, key: units}}


@mutun_router.get("/{matn_id}/{number}", summary="One line (bayt) or passage, with its explanation and audio timing")
def get_matn_unit(matn_id: str, number: int):
    m = _matn(matn_id)
    units = m.get(_units_key(m), [])
    unit = next((u for u in units if u.get("n") == number), None)
    if not unit:
        raise HTTPException(status_code=404, detail=f"Number must be 1-{len(units)}")
    audio = []
    for r in (m.get("audio") or {}).get("reciters", []):
        entry = {"id": r["id"], "name": r["name"], "url": r["url"]}
        timings = r.get("abyat")
        if timings and number <= len(timings):
            entry["start"], entry["end"] = timings[number - 1]
        audio.append(entry)
    return {"success": True, "data": {"matn": matn_id, **unit, "audio": audio}}


# --------------------------------------------------------------------- books
def _cover_url(b: dict) -> str | None:
    return f"{get_settings().APP_URL.rstrip('/')}/static/{b['cover']}" if b.get("cover") else None


@books_router.get("", summary="PDF libraries (titles, authors, descriptions, direct PDF links)")
def list_libraries():
    store = get_store()
    data = [{"id": k, "title": v.get("title"), "publisher": v.get("publisher"), "source": v.get("source"),
             "checked": v.get("checked"), "categories": v.get("cats"), "books": len(v.get("books", []))}
            for k, v in store.books.items()]
    return {"success": True, "data": data}


@books_router.get("/{library_id}", summary="Books of a library")
def get_library(library_id: str, category: str | None = Query(None)):
    lib = get_store().books.get(library_id)
    if not lib:
        raise HTTPException(status_code=404, detail="Library not found")
    books = [{**b, "cover_url": _cover_url(b)} for b in lib.get("books", []) if not category or b.get("cat") == category]
    return {"success": True, "data": {**{k: v for k, v in lib.items() if k != "books"}, "books": books},
            "count": len(books)}


@books_router.get("/{library_id}/{book_id}", summary="One book")
def get_book(library_id: str, book_id: str):
    lib = get_store().books.get(library_id)
    book = next((b for b in (lib or {}).get("books", []) if b["id"] == book_id), None)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    return {"success": True, "data": {**book, "cover_url": _cover_url(book)}}


# --------------------------------------------------------------------- thabat
THABAT_SECTIONS = {
    "ayat": "Ayat on repentance and Allah's mercy",
    "hadith": "Hadith on steadfastness",
    "dua": "Duas for a firm heart",
    "quran": "On reciting and living by the Quran",
}


@thabat_router.get("", summary="Repentance and steadfastness: ayat, hadith and duas")
def get_thabat():
    t = get_store().thabat
    return {"success": True, "data": t,
            "sections": {k: {"title_en": v, "count": len(t.get(k, []))} for k, v in THABAT_SECTIONS.items()}}


@thabat_router.get("/{section}", summary="One thabat section: ayat, hadith, dua or quran")
def get_thabat_section(section: str):
    t = get_store().thabat
    if section not in THABAT_SECTIONS:
        raise HTTPException(status_code=404, detail=f"Use one of: {', '.join(THABAT_SECTIONS)}")
    return {"success": True, "data": t.get(section, []), "count": len(t.get(section, []))}
