"""Mushaf images, fonts and coordinates.

Two image hosts:
  * quran-data-library (GitHub raw): the original six page sets, line images and fonts.
  * Zad Al-Muslim / Tasbee7 (GitHub Pages): the five mushaf editions the app ships,
    together with the ayah-highlight rectangles and the calibration the app uses.
"""

import json
import sqlite3
from functools import lru_cache
from pathlib import Path
from typing import Optional
from urllib.parse import quote

DATA_DIR = Path(__file__).resolve().parent.parent.parent / "data" / "quran"

GITHUB_RAW_BASE = "https://raw.githubusercontent.com/SolimanAnas/quran-data-library/main"
TASBEE7_BASE = "https://solimananas.github.io/Tasbee7"

# Reference frames of the two rectangle sets.
WORD_RECTS_FRAME = {"width": 1024, "height": 1636}  # db: ayarects (word level)
MEDINA2_FRAME = {"width": 415, "height": 650}  # json: ayah segments
# Per-page vertical offsets the app applies to the medina2 set (pages with headers).
MEDINA2_PAGE_Y_OFFSETS = {1: -63, 2: -65, 50: -38}

MUSHAF_VERSIONS = {
    "madina-1421": {
        "name": "Madina 1421",
        "format": "webp",
        "dir": "mushaf-pages/madina-1421",
        "description": "King Fahd Complex, Lafz Al-Jalalah highlighted",
    },
    "madina-green": {
        "name": "Madina Green",
        "format": "webp",
        "dir": "mushaf-pages/madina-green",
        "description": "Green-tinted background variant",
    },
    "mushaf-1024": {
        "name": "Standard 1024",
        "format": "png",
        "dir": "mushaf-pages/mushaf-1024",
        "description": "Standard Madina pages at 1024px width",
    },
    "mushaf-madina-1420": {
        "name": "Madina 1420",
        "format": "webp",
        "dir": "mushaf-pages/mushaf-madina-1420",
        "description": "Modern 1420 AH printing style",
    },
    "tajweed-colored": {
        "name": "Tajweed Colored",
        "format": "webp",
        "dir": "mushaf-pages/tajweed-colored",
        "description": "Color-coded Tajweed rules",
    },
    "madina-2-brown-border": {
        "name": "Brown Border",
        "format": "png",
        "dir": "mushaf-pages/Madina-2-Brown-Border",
        "description": "Brown border frame variant",
    },
    # ---- The editions shipped by the Zad Al-Muslim app (hosted on its GitHub Pages).
    "zad-madina-1441": {
        "name": "Madina 1441 (Zad Al-Muslim)",
        "format": "webp",
        "host": TASBEE7_BASE,
        "dir": "mushaf pages/mushaf-madina-1441",
        "description": "King Fahd Complex 1441 AH printing, the app's default mushaf",
        "image_size": {"width": 1080, "height": 2340},
        "highlight_source": "medina2",
        "app_variant": "mushaf-madina1441",
        "calibration": {"refW": 415, "refH": 650, "scaleX": 1.069968, "scaleY": 0.949994,
                        "shiftX": -0.139991, "shiftY": 0.015, "padX": 0.03},
    },
    "zad-madina-1421": {
        "name": "Madina 1421 colored (Zad Al-Muslim)",
        "format": "webp",
        "host": TASBEE7_BASE,
        "dir": "mushaf pages/madina-1421",
        "description": "King Fahd Complex 1421 AH printing, Lafz al-Jalalah coloured",
        "image_size": {"width": 900, "height": 1440},
        "highlight_source": "words",
        "app_variant": "mushaf-colored",
        "calibration": {"refW": 1024, "refH": 1636, "scaleX": 1.089985, "scaleY": 1.0,
                        "shiftX": -0.070002, "shiftY": 0.001038, "padX": 0.03},
    },
    "zad-tajweed": {
        "name": "Tajweed (Zad Al-Muslim)",
        "format": "webp",
        "host": TASBEE7_BASE,
        "dir": "mushaf pages/tajweed",
        "description": "Colour-coded tajweed mushaf",
        "image_size": {"width": 1065, "height": 2340},
        "highlight_source": "medina2",
        "app_variant": "mushaf-tajweed",
        "calibration": {"refW": 415, "refH": 650, "scaleX": 1.049968, "scaleY": 0.919878,
                        "shiftX": -0.129993, "shiftY": 0.029069, "padX": 0.03},
    },
    "zad-madina-green": {
        "name": "Madina green (Zad Al-Muslim)",
        "format": "webp",
        "host": TASBEE7_BASE,
        "dir": "mushaf pages/madina-green",
        "description": "Madina mushaf on a green page",
        "image_size": None,
        "highlight_source": "medina2",
        "app_variant": "mushaf-green",
        "calibration": {"refW": 415, "refH": 650, "scaleX": 0.979976, "scaleY": 0.89,
                        "shiftX": -0.089997, "shiftY": 0.045083, "padX": 0.03},
    },
    "zad-bordered": {
        "name": "Madina bordered (Zad Al-Muslim)",
        "format": "png",
        "host": TASBEE7_BASE,
        "dir": "mushaf-2",
        "description": "Madina mushaf with a decorated border",
        "image_size": {"width": 1080, "height": None},
        "highlight_source": "medina2",
        "app_variant": "mushaf-borderd",
        "calibration": {"refW": 415, "refH": 650, "scaleX": 0.95998, "scaleY": 1.001,
                        "shiftX": -0.089997, "shiftY": -0.013969, "padX": 0.03},
    },
}

FONT_DIR = "mushaf-fonts/qbc-v2"
LINE_DIR = "line-by-line"

_page_coordinates: dict = {}
_line_coordinates: dict = {}
_medina2_by_ayah: dict = {}


def load_coordinates():
    """Load coordinate data at startup."""
    global _page_coordinates, _line_coordinates, _medina2_by_ayah

    page_file = DATA_DIR / "coordinates" / "page-coordinates.json"
    if page_file.exists():
        with open(page_file, "r", encoding="utf-8") as f:
            _page_coordinates = json.load(f).get("pages", {})

    line_file = DATA_DIR / "coordinates" / "line-coordinates.json"
    if line_file.exists():
        with open(line_file, "r", encoding="utf-8") as f:
            _line_coordinates = json.load(f).get("pages", {})

    medina2 = DATA_DIR / "coordinates" / "medina2-ayah-rects.json"
    if medina2.exists():
        with open(medina2, "r", encoding="utf-8") as f:
            by_ayah: dict = {}
            for item in json.load(f):
                # "v{surah}_{ayah}" or "v{surah}_{ayah}_{segment}"
                s, a = item["id"].lstrip("v").split("_")[:2]
                by_ayah.setdefault((int(s), int(a)), []).append(item)
            _medina2_by_ayah = by_ayah


def version_info(vid: str) -> dict:
    v = MUSHAF_VERSIONS[vid]
    out = {"id": vid, "name": v["name"], "format": v["format"], "description": v["description"],
           "host": "zad-al-muslim" if v.get("host") else "quran-data-library",
           "sample_url": page_url(vid, 1)}
    for k in ("image_size", "highlight_source", "app_variant", "calibration"):
        if k in v:
            out[k] = v[k]
    return out


def page_url(version: str, page: int) -> str:
    v = MUSHAF_VERSIONS.get(version)
    if not v:
        raise ValueError(f"Unknown version: {version}. Valid: {', '.join(MUSHAF_VERSIONS)}")
    host = v.get("host", GITHUB_RAW_BASE)
    return f"{host}/{quote(v['dir'])}/{page:03d}.{v['format']}"


def line_url(page: int, line: int) -> str:
    return f"{GITHUB_RAW_BASE}/{LINE_DIR}/{page}/{line}.png"


def font_url(page: int) -> str:
    return f"{GITHUB_RAW_BASE}/{FONT_DIR}/p{page}.woff2"


def get_page_coordinates(page: int) -> Optional[dict]:
    return _page_coordinates.get(f"{page:03d}")


def get_line_coordinates(page: int) -> Optional[dict]:
    return _line_coordinates.get(f"{page:03d}")


def get_line_forayah(page: int, surah: int, ayah: int) -> Optional[dict]:
    page_data = _line_coordinates.get(f"{page:03d}", {})
    for line_num, line_data in page_data.get("lines", {}).items():
        if line_data.get("surah") == surah and line_data.get("ayah_start") <= ayah <= line_data.get("ayah_end", ayah):
            return {"line": int(line_num), **line_data}
    return None


@lru_cache(maxsize=1)
def _word_db() -> sqlite3.Connection | None:
    path = DATA_DIR / "coordinates" / "ayah-word-rects.sqlite"
    if not path.exists():
        return None
    return sqlite3.connect(f"file:{path}?mode=ro", uri=True, check_same_thread=False)


def word_rects(page: int, words: bool = False) -> list[dict]:
    """Ayah rectangles of a page from the word-level set, one per (ayah, line)."""
    db = _word_db()
    if db is None:
        return []
    rows = db.execute(
        "SELECT soraid, ayaid, line, word, minx, maxx, miny, maxy FROM ayarects WHERE page = ? "
        "ORDER BY soraid, ayaid, line, word",
        (page,),
    ).fetchall()
    ayahs: dict[tuple[int, int], dict] = {}
    for s, a, line, word, x0, x1, y0, y1 in rows:
        entry = ayahs.setdefault((s, a), {"surah": s, "ayah": a, "lines": {}})
        ln = entry["lines"].setdefault(line, {"line": line, "x0": x0, "x1": x1, "y0": y0, "y1": y1, "words": []})
        ln["x0"], ln["x1"] = min(ln["x0"], x0), max(ln["x1"], x1)
        ln["y0"], ln["y1"] = min(ln["y0"], y0), max(ln["y1"], y1)
        if words:
            ln["words"].append({"word": word, "x": x0, "y": y0, "w": x1 - x0, "h": y1 - y0})
    out = []
    for entry in ayahs.values():
        rects = []
        for ln in entry["lines"].values():
            r = {"line": ln["line"], "x": ln["x0"], "y": ln["y0"], "w": ln["x1"] - ln["x0"], "h": ln["y1"] - ln["y0"]}
            if words:
                r["words"] = ln["words"]
            rects.append(r)
        out.append({"surah": entry["surah"], "ayah": entry["ayah"], "rects": rects})
    return out


def medina2_rects(page: int, ayahs: list[tuple[int, int]]) -> list[dict]:
    """Ayah rectangles from the medina2 set, segments merged per visual line (as the app does)."""
    y_off = MEDINA2_PAGE_Y_OFFSETS.get(page, 0)
    out = []
    for s, a in ayahs:
        segs = sorted(_medina2_by_ayah.get((s, a), []), key=lambda r: r["top"])
        lines: list[list[dict]] = []
        for seg in segs:
            if lines and abs(seg["top"] - lines[-1][-1]["top"]) < 10:
                lines[-1].append(seg)
            else:
                lines.append([seg])
        rects = []
        for line in lines:
            x0 = min(r["left"] for r in line)
            x1 = max(r["left"] + r["width"] for r in line)
            y0 = min(r["top"] for r in line) + y_off
            y1 = max(r["top"] + r["height"] for r in line) + y_off
            rects.append({"x": x0, "y": y0, "w": x1 - x0, "h": y1 - y0})
        if rects:
            out.append({"surah": s, "ayah": a, "rects": rects})
    return out
