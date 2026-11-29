import sqlite3
from functools import lru_cache
from pathlib import Path

from fastapi import APIRouter, HTTPException, Query

from app.config import get_settings
from app.services.data_loader import get_store
from app.utils.arabic import matcher, normalize
from app.utils.pagination import paginate

router = APIRouter()
settings = get_settings()

TAFSIR_BOOKS = {
    "ibn-kathir": {
        "db": "tafsir-ibn-kathir.db",
        "name": "Ibn Kathir",
        "name_ar": "تفسير القرآن العظيم (تفسير ابن كثير)",
        "author_ar": "إسماعيل بن عمر بن كثير (ت ٧٧٤هـ)",
        "author_en": "Isma'il ibn Kathir (d. 774 AH)",
    },
    "qurtubi": {
        "db": "tafsir-qurtobi.db",
        "name": "Al-Qurtubi",
        "name_ar": "الجامع لأحكام القرآن (تفسير القرطبي)",
        "author_ar": "محمد بن أحمد القرطبي (ت ٦٧١هـ)",
        "author_en": "Muhammad ibn Ahmad al-Qurtubi (d. 671 AH)",
    },
    "baghawi": {
        "db": "tafsir-baghawi.db",
        "name": "Al-Baghawi",
        "name_ar": "معالم التنزيل (تفسير البغوي)",
        "author_ar": "الحسين بن مسعود البغوي (ت ٥١٦هـ)",
        "author_en": "Al-Husayn ibn Mas'ud al-Baghawi (d. 516 AH)",
    },
    "saadi": {
        "db": "tafsir-saadi.db",
        "name": "As-Sa'di",
        "name_ar": "تيسير الكريم الرحمن (تفسير السعدي)",
        "author_ar": "عبد الرحمن بن ناصر السعدي (ت ١٣٧٦هـ)",
        "author_en": "Abd al-Rahman ibn Nasir as-Sa'di (d. 1376 AH)",
    },
    "muyassar": {
        "translation": "ar.muyassar",
        "name": "Al-Muyassar",
        "name_ar": "التفسير الميسر",
        "author_ar": "نخبة من العلماء — مجمع الملك فهد لطباعة المصحف الشريف",
        "author_en": "A committee of scholars, King Fahd Quran Complex",
    },
}

# Backwards-compatible name used by older clients/tests.
TAFSIR_DB_MAP = {k: v["db"] for k, v in TAFSIR_BOOKS.items() if "db" in v}


@lru_cache(maxsize=None)
def _conn(book: str) -> tuple[sqlite3.Connection, str] | None:
    db_file = TAFSIR_DB_MAP.get(book)
    if not db_file:
        return None
    path = Path(settings.TAFSIR_DIR) / db_file
    if not path.exists():
        return None
    conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True, check_same_thread=False)
    table = conn.execute("SELECT name FROM sqlite_master WHERE type='table' LIMIT 1").fetchone()[0]
    return conn, table


def _book_or_404(book: str) -> dict:
    info = TAFSIR_BOOKS.get(book)
    if not info:
        raise HTTPException(status_code=404, detail=f"Tafsir '{book}' not available. See /v1/tafsir/books")
    if "db" in info and _conn(book) is None:
        raise HTTPException(status_code=404, detail=f"Tafsir '{book}' not available")
    return info


def _entry(book: str, surah: int, ayah: int, text: str) -> dict:
    return {"book": book, "surah": surah, "ayah": ayah, "text": text,
            # v1 field names, kept for existing clients
            "SURA_num": surah, "AYA_num": ayah, "Tafsir": text}


def _rows(book: str, surah: int | None = None, ayah: int | None = None) -> list[dict]:
    info = TAFSIR_BOOKS[book]
    store = get_store()
    if "translation" in info:
        surahs = store.translations[info["translation"]]["surahs"]
        out = []
        for s in ([surah] if surah else range(1, 115)):
            for i, text in enumerate(surahs[s - 1], start=1):
                if ayah is None or i == ayah:
                    out.append(_entry(book, s, i, text))
        return out
    conn, table = _conn(book)
    sql = f"SELECT SURA_num, AYA_num, Tafsir FROM [{table}]"
    args: tuple = ()
    if surah is not None:
        sql += " WHERE SURA_num = ?"
        args = (surah,)
        if ayah is not None:
            sql += " AND AYA_num = ?"
            args = (surah, ayah)
    sql += " ORDER BY SURA_num, AYA_num"
    return [_entry(book, s, a, t) for s, a, t in conn.execute(sql, args).fetchall()]


@router.get("/books", summary="List available tafsir books")
def list_tafsir_books():
    data = []
    for key, info in TAFSIR_BOOKS.items():
        available = "translation" in info or _conn(key) is not None
        data.append({"id": key, "available": available,
                     **{k: v for k, v in info.items() if k not in ("db", "translation")}})
    return {"success": True, "data": data}


@router.get("/ayah/{surah}/{ayah}", summary="Every tafsir of one ayah")
def get_all_tafsir_for_ayah(
    surah: int,
    ayah: int,
    books: str | None = Query(None, description="Comma-separated book ids (default: all)"),
):
    store = get_store()
    a = store.ayah(surah, ayah)
    if not a:
        raise HTTPException(status_code=404, detail="Ayah not found")
    ids = [b.strip() for b in books.split(",")] if books else list(TAFSIR_BOOKS)
    data = []
    for b in ids:
        info = _book_or_404(b)
        rows = _rows(b, surah, ayah)
        data.append({"book": b, "name_ar": info["name_ar"], "name": info["name"],
                     "text": rows[0]["text"] if rows else None})
    return {"success": True, "data": {"surah": surah, "ayah": ayah, "text_uthmani": a["text_uthmani"],
                                      "tafsir": data}}


@router.get("/{book}/search", summary="Search within a tafsir book (diacritics-insensitive)")
def search_tafsir(
    book: str,
    q: str = Query(..., min_length=2, description="Search query"),
    mode: str = Query("phrase", pattern="^(phrase|all|any)$"),
    surah: int | None = Query(None, ge=1, le=114),
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
):
    _book_or_404(book)
    store = get_store()
    # Only (surah, ayah, normalised text) stays in memory; result texts are read per page.
    index = store.cached(
        ("tafsir-index", book), lambda: [(r["surah"], r["ayah"], normalize(r["text"])) for r in _rows(book)]
    )
    test = matcher(q, mode)
    hits = [(s, a) for s, a, h in index if (not surah or s == surah) and test(h)]
    keys, meta = paginate(hits, page, per_page)
    data = [_rows(book, s, a)[0] for s, a in keys]
    return {"success": True, "data": data, "meta": {**meta, "query": q}}


@router.get("/{book}/{surah}/{ayah}", summary="Get tafsir for a specific ayah")
def get_tafsir_ayah(book: str, surah: int, ayah: int):
    _book_or_404(book)
    rows = _rows(book, surah, ayah)
    if not rows:
        raise HTTPException(status_code=404, detail="Tafsir not found for this ayah")
    return {"success": True, "data": rows[0]}


@router.get("/{book}/{surah}", summary="Get tafsir for a surah")
def get_tafsir_surah(book: str, surah: int):
    _book_or_404(book)
    if not 1 <= surah <= 114:
        raise HTTPException(status_code=404, detail="Surah not found (1-114)")
    rows = _rows(book, surah)
    return {"success": True, "data": rows, "count": len(rows)}
