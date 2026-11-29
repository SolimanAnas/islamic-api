"""Mushaf pages, images, fonts, and coordinates router."""

from fastapi import APIRouter, HTTPException, Query

from app.services.data_loader import get_store
from app.services.quran_images import (
    MEDINA2_FRAME,
    MUSHAF_VERSIONS,
    WORD_RECTS_FRAME,
    font_url,
    get_line_coordinates,
    get_line_forayah,
    get_page_coordinates,
    line_url,
    medina2_rects,
    page_url,
    version_info,
    word_rects,
)

router = APIRouter()


def _check_page(page: int):
    if page < 1 or page > 604:
        raise HTTPException(status_code=400, detail="Page must be between 1 and 604")


def _check_version(version: str):
    if version not in MUSHAF_VERSIONS:
        raise HTTPException(status_code=400, detail=f"Unknown version: {version}. Valid: {', '.join(MUSHAF_VERSIONS)}")


def _page_ayahs(page: int) -> list[dict]:
    return get_store().unit_ayahs("page", page)


def _rects(page: int, source: str, words: bool) -> dict:
    if source == "words":
        data = word_rects(page, words)
        frame = WORD_RECTS_FRAME
        note = "Word-level boxes (King Fahd 1421 page geometry), merged per ayah and line."
    else:
        data = medina2_rects(page, [(a["surah"], a["ayah"]) for a in _page_ayahs(page)])
        frame = MEDINA2_FRAME
        note = "Ayah segments merged per visual line, with the app's per-page offsets applied."
    return {"page": page, "source": source, "frame": frame, "note": note, "ayahs": data}


@router.get("/versions")
def list_versions():
    """List available mushaf visual styles."""
    return {"versions": [version_info(vid) for vid in MUSHAF_VERSIONS]}


@router.get("/page/{page}/lines")
def get_page_lines(page: int):
    """Get all lines on a mushaf page with their ayah mappings."""
    _check_page(page)
    coords = get_line_coordinates(page)
    if not coords:
        return {"page": page, "lines": {}}
    lines = {
        num: {"image_url": line_url(page, int(num)), **data}
        for num, data in coords.get("lines", {}).items()
    }
    return {
        "page": page,
        "surah_start": coords.get("surah_start"),
        "surah_end": coords.get("surah_end"),
        "ayah_start": coords.get("ayah_start"),
        "ayah_end": coords.get("ayah_end"),
        "lines": lines,
    }


@router.get("/page/{page}/line/{line}")
def get_line(page: int, line: int):
    """Get a specific line image URL and ayah mapping."""
    _check_page(page)
    if line < 1 or line > 15:
        raise HTTPException(status_code=400, detail="Line must be between 1 and 15")
    coords = get_line_coordinates(page)
    line_data = (coords or {}).get("lines", {}).get(str(line))
    if not line_data:
        raise HTTPException(status_code=404, detail="Line not found")
    return {"page": page, "line": line, "image_url": line_url(page, line), **line_data}


@router.get("/page/{page}/ayah-rects")
def get_page_ayah_rects(
    page: int,
    source: str = Query("words", pattern="^(words|medina2)$", description="words (1024x1636 frame) or medina2 (415x650)"),
    words: bool = Query(False, description="Include each word's box (source=words only)"),
):
    """Rectangles of every ayah on a page, for tap-to-select and highlighting."""
    _check_page(page)
    return _rects(page, source, words)


@router.get("/font/{page}")
def get_font(page: int):
    """Get WOFF2 font URL for a mushaf page."""
    _check_page(page)
    return {
        "page": page,
        "font_url": font_url(page),
        "format": "woff2",
        "description": "Quran Bihari Calligraphy v2 — renders full page as scalable web font",
    }


@router.get("/ayah-location/{surah}/{ayah}")
def get_ayah_location(surah: int, ayah: int):
    """Find which page (and line) an ayah is on."""
    if surah < 1 or surah > 114:
        raise HTTPException(status_code=400, detail="Surah must be between 1 and 114")
    store = get_store()
    count = store.quran_surahs[surah - 1]["ayah_count"]
    if ayah < 1 or ayah > count:
        raise HTTPException(status_code=400, detail=f"Ayah must be between 1 and {count}")
    a = store.ayah(surah, ayah)
    loc = get_line_forayah(a["page"], surah, ayah)
    return {
        "surah": surah,
        "ayah": ayah,
        "page": a["page"],
        "juz": a["juz"],
        "hizb": a["hizb"],
        "hizb_quarter": a["hizb_quarter"],
        "line": loc["line"] if loc else None,
        "line_image_url": line_url(a["page"], loc["line"]) if loc else None,
        "surah_name_ar": store.quran_surahs[surah - 1]["name_ar"],
        "surah_name_en": store.quran_surahs[surah - 1]["name_en"],
    }


@router.get("/{version}/pages")
def list_page_urls(version: str):
    """All 604 page image URLs of a version (for prefetching or offline download)."""
    _check_version(version)
    return {"version": version, "pages": [{"page": p, "image_url": page_url(version, p)} for p in range(1, 605)]}


@router.get("/{version}/page/{page}")
def get_page(version: str, page: int):
    """Get mushaf page image URL, the ayahs it holds and coordinates."""
    _check_page(page)
    _check_version(version)
    ayahs = _page_ayahs(page)
    return {
        "version": version,
        "page": page,
        "image_url": page_url(version, page),
        "start": {"surah": ayahs[0]["surah"], "ayah": ayahs[0]["ayah"]},
        "end": {"surah": ayahs[-1]["surah"], "ayah": ayahs[-1]["ayah"]},
        "juz": ayahs[0]["juz"],
        "coordinates": get_page_coordinates(page),
    }


@router.get("/{version}/page/{page}/ayah-rects")
def get_version_ayah_rects(version: str, page: int, words: bool = Query(False)):
    """Ayah rectangles in the set (and with the calibration) the app uses for this version."""
    _check_page(page)
    _check_version(version)
    v = MUSHAF_VERSIONS[version]
    out = _rects(page, v.get("highlight_source", "words"), words)
    out["version"] = version
    out["image_url"] = page_url(version, page)
    if v.get("calibration"):
        out["calibration"] = v["calibration"]
    return out
