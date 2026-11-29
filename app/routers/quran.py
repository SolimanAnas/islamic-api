import random

from fastapi import APIRouter, HTTPException, Query

from app.services.data_loader import SAJDAS, get_store
from app.services.quran import (
    format_ayah,
    format_ayahs,
    get_surah_or_404,
    parse_translations,
    surah_summary,
    translation_info,
)
from app.utils.arabic import is_arabic, matcher, normalize, skeleton
from app.utils.pagination import paginate

router = APIRouter()

TRANSLATION_Q = Query(
    None,
    description="Comma-separated translation ids or language codes "
    "(en, ur, tr, ku, ar = Tafsir al-Muyassar), or 'all'",
)

UNITS = {
    "juz": (30, "Juz"),
    "hizb": (60, "Hizb"),
    "hizb_quarter": (240, "Hizb quarter (rub')"),
    "page": (604, "Mushaf page"),
    "manzil": (7, "Manzil"),
}


def _unit_response(unit: str, number: int, translation: str | None):
    total, label = UNITS[unit]
    if not 1 <= number <= total:
        raise HTTPException(status_code=400, detail=f"{label} must be 1-{total}")
    store = get_store()
    key = "rub" if unit == "hizb_quarter" else unit
    ayahs = store.unit_ayahs(key, number)
    tr = parse_translations(translation)
    first, last = ayahs[0], ayahs[-1]
    return {
        "success": True,
        "data": {
            unit: number,
            "start": {"surah": first["surah"], "ayah": first["ayah"]},
            "end": {"surah": last["surah"], "ayah": last["ayah"]},
            "surahs": sorted({a["surah"] for a in ayahs}),
            "ayah_count": len(ayahs),
            "ayahs": format_ayahs(ayahs, tr),
        },
    }


@router.get("/surahs", summary="List all 114 surahs with metadata")
def list_surahs(revelation_type: str | None = Query(None, pattern="^(meccan|medinan)$")):
    store = get_store()
    data = [surah_summary(s) for s in store.quran_surahs]
    if revelation_type:
        data = [s for s in data if s["revelation_type"] == revelation_type]
    return {"success": True, "data": data, "count": len(data)}


@router.get("/surah/{surah_id}", summary="Get a surah with its ayahs")
def get_surah(
    surah_id: int,
    translation: str | None = TRANSLATION_Q,
    from_ayah: int | None = Query(None, alias="from", ge=1, description="First ayah (inclusive)"),
    to_ayah: int | None = Query(None, alias="to", ge=1, description="Last ayah (inclusive)"),
):
    surah = get_surah_or_404(surah_id)
    tr = parse_translations(translation)
    ayahs = surah["ayahs"]
    lo, hi = from_ayah or 1, to_ayah or surah["ayah_count"]
    if lo > hi or lo > surah["ayah_count"]:
        raise HTTPException(status_code=400, detail=f"Ayah range must be within 1-{surah['ayah_count']}")
    ayahs = ayahs[lo - 1:hi]
    return {"success": True, "data": {**surah_summary(surah), "ayahs": format_ayahs(ayahs, tr)}}


@router.get("/ayah/{number}", summary="Get an ayah by its number in the mushaf (1-6236)")
def get_ayah_by_number(number: int, translation: str | None = TRANSLATION_Q):
    store = get_store()
    if not 1 <= number <= len(store.quran_ayahs):
        raise HTTPException(status_code=404, detail="Ayah number must be 1-6236")
    return {"success": True, "data": format_ayah(store.quran_ayahs[number - 1], parse_translations(translation))}


@router.get("/ayah/{surah_id}/{ayah_id}", summary="Get a single ayah")
def get_ayah(surah_id: int, ayah_id: int, translation: str | None = TRANSLATION_Q):
    a = get_store().ayah(surah_id, ayah_id)
    if not a:
        raise HTTPException(status_code=404, detail="Ayah not found")
    return {"success": True, "data": format_ayah(a, parse_translations(translation))}


@router.get("/juz/{juz_id}", summary="Get the ayahs of a juz (1-30)")
def get_juz(juz_id: int, translation: str | None = TRANSLATION_Q):
    return _unit_response("juz", juz_id, translation)


@router.get("/hizb/{hizb_id}", summary="Get the ayahs of a hizb (1-60)")
def get_hizb(hizb_id: int, translation: str | None = TRANSLATION_Q):
    return _unit_response("hizb", hizb_id, translation)


@router.get("/hizb-quarter/{quarter_id}", summary="Get the ayahs of a hizb quarter / rub' (1-240)")
def get_hizb_quarter(quarter_id: int, translation: str | None = TRANSLATION_Q):
    return _unit_response("hizb_quarter", quarter_id, translation)


@router.get("/page/{page_number}", summary="Get the ayahs on a Madinah mushaf page (1-604)")
def get_page(page_number: int, translation: str | None = TRANSLATION_Q):
    return _unit_response("page", page_number, translation)


@router.get("/manzil/{manzil_id}", summary="Get the ayahs of a manzil (1-7)")
def get_manzil(manzil_id: int, translation: str | None = TRANSLATION_Q):
    return _unit_response("manzil", manzil_id, translation)


@router.get("/structure", summary="Where every juz, hizb, quarter, page and manzil starts")
def get_structure():
    store = get_store()

    def starts(unit: str):
        return [
            {"number": i + 1, "surah": store.quran_ayahs[b]["surah"], "ayah": store.quran_ayahs[b]["ayah"],
             "end_surah": store.quran_ayahs[e]["surah"], "end_ayah": store.quran_ayahs[e]["ayah"],
             "ayah_count": e - b + 1}
            for i, (b, e) in enumerate(store.units[unit])
        ]

    return {
        "success": True,
        "data": {
            "counts": {"surahs": 114, "ayahs": len(store.quran_ayahs), "juz": 30, "hizb": 60,
                       "hizb_quarters": 240, "pages": 604, "manzils": 7, "sajdas": len(SAJDAS)},
            "juz": starts("juz"),
            "hizb": starts("hizb"),
            "hizb_quarters": starts("rub"),
            "pages": starts("page"),
            "manzils": starts("manzil"),
            "source": store.structure.get("source"),
        },
    }


@router.get("/sajdas", summary="The 15 ayahs of prostration (sajdat at-tilawah)")
def list_sajdas(translation: str | None = TRANSLATION_Q):
    store = get_store()
    tr = parse_translations(translation)
    return {
        "success": True,
        "data": [format_ayah(store.ayah(s, a), tr) for s, a, _ in SAJDAS],
        "count": len(SAJDAS),
        "source": "Tanzil quran-data metadata",
    }


@router.get("/random", summary="A random ayah")
def random_ayah(translation: str | None = TRANSLATION_Q, surah: int | None = Query(None, ge=1, le=114)):
    store = get_store()
    pool = get_surah_or_404(surah)["ayahs"] if surah else store.quran_ayahs
    return {"success": True, "data": format_ayah(random.choice(pool), parse_translations(translation))}


@router.get("/popular", summary="Curated well-known ayat (Ayat al-Kursi, closing ayat, duas...)")
def popular_ayat(
    category: str | None = Query(None, description="famous | surahs | duas | comfort"),
    translation: str | None = TRANSLATION_Q,
    include_text: bool = Query(True, description="Include the ayahs' text"),
):
    store = get_store()
    tr = parse_translations(translation)
    items = [p for p in store.popular_ayat if not category or p.get("cat") == category]
    data = []
    for p in items:
        entry = {"category": p["cat"], "surah": p["s"], "from": p["from"], "to": p["to"],
                 "title_ar": p.get("ar"), "title_en": p.get("en")}
        if include_text:
            entry["ayahs"] = format_ayahs(get_surah_or_404(p["s"])["ayahs"][p["from"] - 1:p["to"]], tr)
        data.append(entry)
    return {"success": True, "data": data, "count": len(data),
            "categories": sorted({p["cat"] for p in store.popular_ayat})}


@router.get("/search", summary="Search the Quran (Arabic, diacritics-insensitive) or a translation")
def search_quran(
    q: str = Query(..., min_length=2, description="Search text. Arabic matches with or without tashkeel."),
    mode: str = Query("phrase", pattern="^(phrase|all|any)$", description="phrase, all words, or any word"),
    translation: str | None = Query(
        None, description="Search inside this translation instead of the Arabic (e.g. en, ur, tr)"
    ),
    surah: int | None = Query(None, ge=1, le=114),
    juz: int | None = Query(None, ge=1, le=30),
    lang: str | None = Query(None, description="Deprecated: use `translation`"),
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
):
    store = get_store()
    tr_ids = parse_translations(translation or (lang if lang and lang != "ar" else None))
    if not tr_ids and not is_arabic(q) and q.isascii():
        tr_ids = ["en.sahih"]  # a Latin query can only match a translation
    test = matcher(q, mode) if tr_ids else matcher(q, mode, fold=skeleton)
    if tr_ids:
        tid = tr_ids[0]
        texts = store.translations[tid]["surahs"]
        hay = store.cached(
            ("quran-tr", tid),
            lambda: [normalize(texts[a["surah"] - 1][a["ayah"] - 1]) for a in store.quran_ayahs],
        )
    else:
        hay = store.cached("quran-ar", lambda: [skeleton(a["text_uthmani"]) for a in store.quran_ayahs])
    results = [
        a for a, h in zip(store.quran_ayahs, hay)
        if (not surah or a["surah"] == surah) and (not juz or a["juz"] == juz) and test(h)
    ]
    data, meta = paginate(results, page, per_page)
    return {
        "success": True,
        "data": format_ayahs(data, tr_ids),
        "meta": {**meta, "query": q, "mode": mode, "searched": tr_ids[0] if tr_ids else "arabic"},
    }


@router.get("/translations", summary="List available translations")
def list_translations():
    store = get_store()
    return {"success": True, "data": [translation_info(t) for t in store.translations.values()]}


@router.get("/translations/{translation_id}/{surah_id}", summary="A surah in one translation")
def get_translation_surah(translation_id: str, surah_id: int):
    tid = parse_translations(translation_id)[0]
    surah = get_surah_or_404(surah_id)
    t = get_store().translations[tid]
    return {
        "success": True,
        "data": {
            "translation": translation_info(t),
            "surah": surah_summary(surah),
            "ayahs": [{"ayah": i + 1, "text": text} for i, text in enumerate(t["surahs"][surah_id - 1])],
        },
    }


@router.get("/translations/{translation_id}/{surah_id}/{ayah_id}", summary="One ayah in one translation")
def get_translation_ayah(translation_id: str, surah_id: int, ayah_id: int):
    tid = parse_translations(translation_id)[0]
    surah = get_surah_or_404(surah_id)
    if not 1 <= ayah_id <= surah["ayah_count"]:
        raise HTTPException(status_code=404, detail="Ayah not found")
    t = get_store().translations[tid]
    return {
        "success": True,
        "data": {"translation": tid, "surah": surah_id, "ayah": ayah_id,
                 "text": t["surahs"][surah_id - 1][ayah_id - 1]},
    }
