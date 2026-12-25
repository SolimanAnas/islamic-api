import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.config import STATIC_DIR, get_settings
from app.services.data_loader import get_store, load_all_data, warm_search_indexes

settings = get_settings()

# Responses that depend on the current time must not be cached for long.
NO_CACHE_PATHS = ("/v1/prayer/times", "/v1/prayer/next", "/v1/calendar/today", "/health")
RANDOM_PATHS = ("/random", "/daily")


@asynccontextmanager
async def lifespan(app: FastAPI):
    load_all_data()
    from app.services.quran_images import load_coordinates

    load_coordinates()
    threading.Thread(target=warm_search_indexes, name="warm-search", daemon=True).start()
    yield


TAGS = [
    {"name": "Quran", "description": "Text (Uthmani, QPC Hafs, plain), translations, structure, search"},
    {"name": "Mushaf", "description": "Page images of 11 mushaf editions, line images, fonts, ayah rectangles"},
    {"name": "Tafsir", "description": "Ibn Kathir, al-Qurtubi, al-Baghawi, as-Sa'di and al-Muyassar"},
    {"name": "Hadith", "description": "13 collections with sections, grades, English, daily hadith"},
    {"name": "Adhkar", "description": "Morning, evening, sleep, after-prayer, ruqyah and Hisn al-Muslim"},
    {"name": "Duas", "description": "Bustan ad-Du'a and the dua books"},
    {"name": "Audio", "description": "260 active recitation entries, ayah-by-ayah audio and 173 radio stations"},
    {"name": "Prayer", "description": "Offline prayer times (the app's Adhan algorithm), qibla, cities"},
    {"name": "Calendar", "description": "Hijri (Umm al-Qura) conversion and Islamic occasions"},
    {"name": "Mutun", "description": "Tajweed and nahw texts with explanation and timed audio"},
    {"name": "Books", "description": "PDF library"},
    {"name": "Thabat", "description": "Repentance and steadfastness"},
]

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=settings.APP_DESCRIPTION,
    docs_url=settings.DOCS_URL,
    redoc_url=settings.REDOC_URL,
    openapi_tags=TAGS,
    lifespan=lifespan,
)

app.add_middleware(GZipMiddleware, minimum_size=1024)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=False,  # the API is public and cookie-free; "*" with credentials is invalid
    allow_methods=["GET", "HEAD", "OPTIONS"],
    allow_headers=["*"],
)


@app.middleware("http")
async def cache_headers(request: Request, call_next):
    response = await call_next(request)
    path = request.url.path
    if response.status_code == 200 and request.method in ("GET", "HEAD"):
        if path.startswith(NO_CACHE_PATHS) or any(p in path for p in RANDOM_PATHS):
            response.headers.setdefault("Cache-Control", "no-store")
        elif path.startswith(("/v1/", "/static/")):
            response.headers.setdefault("Cache-Control", f"public, max-age={settings.CACHE_MAX_AGE}")
    return response


def _error(status: int, message, request: Request) -> JSONResponse:
    # `detail` is kept for clients written against v1.
    return JSONResponse(
        status_code=status,
        content={"success": False, "error": {"status": status, "message": message, "path": request.url.path},
                 "detail": message},
    )


@app.exception_handler(StarletteHTTPException)
async def http_error(request: Request, exc: StarletteHTTPException):
    return _error(exc.status_code, exc.detail, request)


@app.exception_handler(HTTPException)
async def fastapi_http_error(request: Request, exc: HTTPException):
    return _error(exc.status_code, exc.detail, request)


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    errors = [{"field": ".".join(str(x) for x in e["loc"][1:]), "message": e["msg"]} for e in exc.errors()]
    return _error(422, errors, request)


@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse(url="/docs")


@app.get("/health", tags=["Meta"])
def health():
    return {"status": "ok", "version": settings.APP_VERSION}


@app.get("/v1", tags=["Meta"], summary="API index, counts and data provenance")
def api_info():
    store = get_store()
    hisn_items = sum(len(c.get("items", [])) for c in store.hisn_chapters)
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "description": settings.APP_DESCRIPTION,
        "docs": "/docs",
        "endpoints": {
            "quran": "/v1/quran",
            "mushaf": "/v1/mushaf",
            "tafsir": "/v1/tafsir",
            "hadith": "/v1/hadith",
            "azkar": "/v1/azkar",
            "duas": "/v1/duas",
            "audio": "/v1/audio",
            "prayer": "/v1/prayer",
            "calendar": "/v1/calendar",
            "mutun": "/v1/mutun",
            "books": "/v1/books",
            "thabat": "/v1/thabat",
        },
        "stats": {
            "quran_surahs": len(store.quran_surahs),
            "quran_ayahs": len(store.quran_ayahs),
            "translations": len(store.translations),
            "tafsir_books": 5,
            "hadith_collections": len(store.hadith_collections),
            "hadith": sum(c["total_hadith"] for c in store.hadith_collections.values()),
            "hisn_chapters": len(store.hisn_chapters),
            "hisn_adhkar": hisn_items,
            "azkar_morning": len(store.azkar_morning),
            "azkar_evening": len(store.azkar_evening),
            "azkar_sleeping": len(store.azkar_sleeping),
            "azkar_post_salah": len(store.salah),
            "ruqyah": len(store.azkar_ruqyah),
            "radio_stations": len(store.radio_stations),
            "reciters": len(store.reciters),
            "ayah_reciters": len(store.ayah_reciters.get("reciters", [])),
            "cities": len(store.cities),
            "mutun": len(store.mutun) + (1 if store.nahw_kids else 0),
            "books": sum(len(b.get("books", [])) for b in store.books.values()),
        },
        "data_source": {
            "app": "Zad Al-Muslim (https://github.com/SolimanAnas/Tasbee7)",
            "commit": store.manifest.get("source_commit"),
            "synced_at": store.manifest.get("synced_at"),
            "catalog_sync": store.manifest.get("catalog_sync"),
        },
    }


from app.routers import (  # noqa: E402
    audio,
    azkar,
    calendar,
    duas,
    hadith,
    mushaf,
    prayer,
    quran,
    tafsir,
    texts,
)

app.include_router(quran.router, prefix="/v1/quran", tags=["Quran"])
app.include_router(mushaf.router, prefix="/v1/mushaf", tags=["Mushaf"])
app.include_router(tafsir.router, prefix="/v1/tafsir", tags=["Tafsir"])
app.include_router(hadith.router, prefix="/v1/hadith", tags=["Hadith"])
app.include_router(azkar.router, prefix="/v1/azkar", tags=["Adhkar"])
app.include_router(duas.router, prefix="/v1/duas", tags=["Duas"])
app.include_router(audio.router, prefix="/v1/audio", tags=["Audio"])
app.include_router(prayer.router, prefix="/v1/prayer", tags=["Prayer"])
app.include_router(calendar.router, prefix="/v1/calendar", tags=["Calendar"])
app.include_router(texts.mutun_router, prefix="/v1/mutun", tags=["Mutun"])
app.include_router(texts.books_router, prefix="/v1/books", tags=["Books"])
app.include_router(texts.thabat_router, prefix="/v1/thabat", tags=["Thabat"])

if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
