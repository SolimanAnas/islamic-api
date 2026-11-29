import random

from fastapi import APIRouter, HTTPException, Query

from app.services.data_loader import get_store
from app.utils.arabic import matcher
from app.utils.pagination import paginate

router = APIRouter()

SECTIONS = {
    # id: (store attribute, Arabic title, English title, session audio key)
    "morning": ("azkar_morning", "أذكار الصباح", "Morning adhkar", "morning"),
    "evening": ("azkar_evening", "أذكار المساء", "Evening adhkar", "evening"),
    "sleeping": ("azkar_sleeping", "أذكار النوم", "Before sleeping", None),
    "post-salah": ("salah", "أذكار بعد الصلاة", "After the obligatory prayer", None),
    "ruqyah": ("azkar_ruqyah", "الرقية الشرعية", "Ruqyah from the Quran and Sunnah", "ruqyah"),
}


def _section(section: str) -> dict:
    store = get_store()
    attr, ar, en, audio_key = SECTIONS[section]
    items = getattr(store, attr)
    return {
        "success": True,
        "data": items,
        "count": len(items),
        "section": {"id": section, "title_ar": ar, "title_en": en,
                    "audio": store.azkar_audio.get(audio_key) if audio_key else None},
    }


def _hisn_chapter(chapter_id: str) -> dict:
    """Accepts '27', or the v1 slug 'ch-27'."""
    key = chapter_id.removeprefix("ch-")
    for ch in get_store().hisn_chapters:
        if str(ch.get("id")) == key:
            return ch
    raise HTTPException(status_code=404, detail="Chapter not found (1-132)")


@router.get("/sections", summary="The adhkar sections and how many adhkar each has")
def list_sections():
    store = get_store()
    data = [
        {"id": sid, "title_ar": ar, "title_en": en, "count": len(getattr(store, attr)),
         "endpoint": f"/v1/azkar/{sid}", "audio": store.azkar_audio.get(ak) if ak else None}
        for sid, (attr, ar, en, ak) in SECTIONS.items()
    ]
    data.append({"id": "hisn", "title_ar": "حصن المسلم", "title_en": "Hisn al-Muslim (Fortress of the Muslim)",
                 "count": len(store.hisn_chapters), "endpoint": "/v1/azkar/hisn/chapters", "audio": None})
    return {"success": True, "data": data}


@router.get("/morning", summary="Morning adhkar (أذكار الصباح) with virtue and source")
def get_morning_adhkar():
    return _section("morning")


@router.get("/evening", summary="Evening adhkar (أذكار المساء) with virtue and source")
def get_evening_adhkar():
    return _section("evening")


@router.get("/sleeping", summary="Adhkar before sleeping (أذكار النوم)")
def get_sleeping_adhkar():
    return _section("sleeping")


@router.get("/post-salah", summary="Adhkar after the prayer (أذكار بعد الصلاة)")
def get_post_salah_adhkar():
    return _section("post-salah")


@router.get("/ruqyah", summary="Ruqyah (الرقية الشرعية) from the Quran and Sunnah")
def get_ruqyah():
    return _section("ruqyah")


@router.get("/random", summary="A random dhikr")
def random_dhikr(section: str | None = Query(None, description="morning, evening, sleeping, post-salah or ruqyah")):
    store = get_store()
    if section and section not in SECTIONS:
        raise HTTPException(status_code=400, detail=f"Unknown section. Use one of: {', '.join(SECTIONS)}")
    sid = section or random.choice(list(SECTIONS))
    item = random.choice(getattr(store, SECTIONS[sid][0]))
    return {"success": True, "data": {**item, "section": sid}}


@router.get("/hisn/categories", summary="Hisn al-Muslim chapter categories")
def hisn_categories():
    store = get_store()
    cats = store.hisn_matn.get("categories", {})
    counts: dict[str, int] = {}
    for ch in store.hisn_chapters:
        counts[ch.get("category")] = counts.get(ch.get("category"), 0) + 1
    data = [{"id": k, "name_ar": v["ar"], "name_en": v["en"], "chapters": counts.get(k, 0)} for k, v in cats.items()]
    return {"success": True, "data": data}


@router.get("/hisn/chapters", summary="List all 132 Hisn al-Muslim chapters")
def list_hisn_chapters(category: str | None = Query(None, description="Filter by category id")):
    store = get_store()
    data = [
        {
            "id": ch.get("id"),
            "title": ch.get("title", ""),
            "title_en": ch.get("title_en", ""),
            "category": ch.get("category"),
            "audio": ch.get("audio"),
            "items_count": len(ch.get("items", [])),
        }
        for ch in store.hisn_chapters
        if not category or ch.get("category") == category
    ]
    return {"success": True, "data": data, "count": len(data)}


@router.get("/hisn/matn", summary="Hisn al-Muslim as a book: every chapter with its full text and references")
def hisn_matn(category: str | None = Query(None)):
    m = get_store().hisn_matn
    chapters = [c for c in m.get("hadiths", []) if not category or c.get("cat") == category]
    return {"success": True, "data": {"audio": m.get("audio"), "categories": m.get("categories"),
                                      "chapters": chapters}, "count": len(chapters)}


@router.get("/hisn/{chapter_id}", summary="Get a Hisn al-Muslim chapter with its adhkar")
def get_hisn_chapter(chapter_id: str):
    return {"success": True, "data": _hisn_chapter(chapter_id)}


@router.get("/search", summary="Search all adhkar and Hisn al-Muslim (Arabic or English)")
def search_azkar(
    q: str = Query(..., min_length=2, description="Search query"),
    mode: str = Query("phrase", pattern="^(phrase|all|any)$"),
    lang: str | None = Query(None, description="Ignored: Arabic and English are both searched"),
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
):
    store = get_store()
    items = []
    for sid, (attr, *_rest) in SECTIONS.items():
        items.extend({**it, "section": sid} for it in getattr(store, attr))
    for ch in store.hisn_chapters:
        items.extend({**it, "section": "hisn", "chapter_id": ch.get("id"), "chapter_title": ch.get("title")}
                     for it in ch.get("items", []))
    hay = store.search_texts(
        "azkar", items, ("arabic", "ar", "english", "en", "transliteration", "fadl", "source")
    )
    test = matcher(q, mode)
    results = [it for it, h in zip(items, hay) if test(h)]
    data, meta = paginate(results, page, per_page)
    return {"success": True, "data": data, "meta": {**meta, "query": q}}
