#!/usr/bin/env python3
"""Refresh reviewable audio and book catalog metadata from a committed Tasbee7 checkout.

Usage: python scripts/sync_from_tasbee7.py /path/to/Tasbee7

The Quran, Hadith, translations, other datasets, databases and static
media remain untouched. Historical conversion helpers below document the
original import; the command never invokes them. No media URLs are fetched.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import shutil
import sqlite3
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from city_names_en import CITY_NAMES_EN

API_ROOT = Path(__file__).resolve().parent.parent
DATA = API_ROOT / "data"
STATIC = API_ROOT / "static"

# Where Tasbee7 publishes its files (GitHub Pages). Relative media paths in the
# app's data ("../assets/media/...") are rewritten to absolute URLs on this host.
TASBEE7_PAGES = "https://solimananas.github.io/Tasbee7/"

HADITH_COLLECTIONS = {
    # API id: Tasbee7 file name (assets/hadith/<name>.json)
    "bukhari": "bukhari",
    "muslim": "muslim",
    "abudawud": "abudawud",
    "tirmidhi": "tirmidhi",
    "nasai": "nasai",
    "ibnmajah": "ibnmajah",
    "mishkat": "mishkat_almasabih",
    "riyad_assalihin": "riyad_assalihin",
    "bulugh_almaram": "bulugh_almaram",
    "aladab_almufrad": "aladab_almufrad",
    "shamail_muhammadiyah": "shamail_muhammadiyah",
    "qudsi40": "qudsi40",
    "nawawi40": "nawawi40",
}

TRANSLATIONS = ["ar.muyassar", "en.sahih", "tr.diyanet", "ur.junagarhi", "ku.asan"]

# ---------------------------------------------------------------------------
# Cities: Tasbee7 groups data/cities.js by country under "// ===== X =====".
# Each group maps to a country and an IANA time zone; groups that span several
# countries or zones are resolved per city.
# ---------------------------------------------------------------------------
SECTION_COUNTRY = {
    "السعودية": ("SA", "Saudi Arabia", "Asia/Riyadh"),
    "الإمارات": ("AE", "United Arab Emirates", "Asia/Dubai"),
    "مصر": ("EG", "Egypt", "Africa/Cairo"),
    "الأردن": ("JO", "Jordan", "Asia/Amman"),
    "لبنان": ("LB", "Lebanon", "Asia/Beirut"),
    "سوريا": ("SY", "Syria", "Asia/Damascus"),
    "فلسطين": ("PS", "Palestine", "Asia/Hebron"),
    "العراق": ("IQ", "Iraq", "Asia/Baghdad"),
    "قطر": ("QA", "Qatar", "Asia/Qatar"),
    "الكويت": ("KW", "Kuwait", "Asia/Kuwait"),
    "البحرين": ("BH", "Bahrain", "Asia/Bahrain"),
    "عُمان": ("OM", "Oman", "Asia/Muscat"),
    "اليمن": ("YE", "Yemen", "Asia/Aden"),
    "المغرب": ("MA", "Morocco", "Africa/Casablanca"),
    "الجزائر": ("DZ", "Algeria", "Africa/Algiers"),
    "تونس": ("TN", "Tunisia", "Africa/Tunis"),
    "ليبيا": ("LY", "Libya", "Africa/Tripoli"),
    "موريتانيا": ("MR", "Mauritania", "Africa/Nouakchott"),
    "السودان وجنوب السودان": ("SD", "Sudan", "Africa/Khartoum"),
    "الصومال": ("SO", "Somalia", "Africa/Mogadishu"),
    "تركيا": ("TR", "Turkey", "Europe/Istanbul"),
    "إيران": ("IR", "Iran", "Asia/Tehran"),
    "باكستان": ("PK", "Pakistan", "Asia/Karachi"),
    "ماليزيا": ("MY", "Malaysia", "Asia/Kuala_Lumpur"),
    "إندونيسيا": ("ID", "Indonesia", "Asia/Jakarta"),
    "بنغلاديش": ("BD", "Bangladesh", "Asia/Dhaka"),
}

CITY_OVERRIDES = {
    # Palestine
    "غزة": ("PS", "Palestine", "Asia/Gaza"),
    "رفح": ("PS", "Palestine", "Asia/Gaza"),
    "خان يونس": ("PS", "Palestine", "Asia/Gaza"),
    "دير البلح": ("PS", "Palestine", "Asia/Gaza"),
    "يافا": ("PS", "Palestine", "Asia/Jerusalem"),
    "حيفا": ("PS", "Palestine", "Asia/Jerusalem"),
    "الناصرة": ("PS", "Palestine", "Asia/Jerusalem"),
    "عكا": ("PS", "Palestine", "Asia/Jerusalem"),
    # South Sudan
    "جوبا": ("SS", "South Sudan", "Africa/Juba"),
    "واو": ("SS", "South Sudan", "Africa/Juba"),
    "ملكال": ("SS", "South Sudan", "Africa/Juba"),
    # Malaysia (Sabah)
    "كوتا كينابالو": ("MY", "Malaysia", "Asia/Kuching"),
    # Djibouti, the Horn of Africa and the rest of Africa
    "جيبوتي": ("DJ", "Djibouti", "Africa/Djibouti"),
    "تاجورة": ("DJ", "Djibouti", "Africa/Djibouti"),
    "علي صبيح": ("DJ", "Djibouti", "Africa/Djibouti"),
    "أسمرة": ("ER", "Eritrea", "Africa/Asmara"),
    "مصوع": ("ER", "Eritrea", "Africa/Asmara"),
    "أديس أبابا": ("ET", "Ethiopia", "Africa/Addis_Ababa"),
    "جيجيغا": ("ET", "Ethiopia", "Africa/Addis_Ababa"),
    "موروني": ("KM", "Comoros", "Indian/Comoro"),
    "نجامينا": ("TD", "Chad", "Africa/Ndjamena"),
    "كانو": ("NG", "Nigeria", "Africa/Lagos"),
    "أبوجا": ("NG", "Nigeria", "Africa/Lagos"),
    "لاغوس": ("NG", "Nigeria", "Africa/Lagos"),
    "داكار": ("SN", "Senegal", "Africa/Dakar"),
    "باماكو": ("ML", "Mali", "Africa/Bamako"),
    "نيامي": ("NE", "Niger", "Africa/Niamey"),
    "واغادوغو": ("BF", "Burkina Faso", "Africa/Ouagadougou"),
    "كوناكري": ("GN", "Guinea", "Africa/Conakry"),
    "نيروبي": ("KE", "Kenya", "Africa/Nairobi"),
    "مومباسا": ("KE", "Kenya", "Africa/Nairobi"),
    "دار السلام": ("TZ", "Tanzania", "Africa/Dar_es_Salaam"),
    "كمبالا": ("UG", "Uganda", "Africa/Kampala"),
    # Europe and Russia
    "لندن": ("GB", "United Kingdom", "Europe/London"),
    "باريس": ("FR", "France", "Europe/Paris"),
    "برلين": ("DE", "Germany", "Europe/Berlin"),
    "مدريد": ("ES", "Spain", "Europe/Madrid"),
    "روما": ("IT", "Italy", "Europe/Rome"),
    "أمستردام": ("NL", "Netherlands", "Europe/Amsterdam"),
    "بروكسل": ("BE", "Belgium", "Europe/Brussels"),
    "فيينا": ("AT", "Austria", "Europe/Vienna"),
    "زيورخ": ("CH", "Switzerland", "Europe/Zurich"),
    "ستوكهولم": ("SE", "Sweden", "Europe/Stockholm"),
    "أوسلو": ("NO", "Norway", "Europe/Oslo"),
    "كوبنهاجن": ("DK", "Denmark", "Europe/Copenhagen"),
    "موسكو": ("RU", "Russia", "Europe/Moscow"),
    "سانت بطرسبرغ": ("RU", "Russia", "Europe/Moscow"),
    # North America
    "نيويورك": ("US", "United States", "America/New_York"),
    "واشنطن": ("US", "United States", "America/New_York"),
    "لوس أنجلوس": ("US", "United States", "America/Los_Angeles"),
    "شيكاغو": ("US", "United States", "America/Chicago"),
    "هيوستن": ("US", "United States", "America/Chicago"),
    "فينيكس": ("US", "United States", "America/Phoenix"),
    "فيلادلفيا": ("US", "United States", "America/New_York"),
    "سان أنطونيو": ("US", "United States", "America/Chicago"),
    "سان دييغو": ("US", "United States", "America/Los_Angeles"),
    "دالاس": ("US", "United States", "America/Chicago"),
    "سان فرانسيسكو": ("US", "United States", "America/Los_Angeles"),
    "تورونتو": ("CA", "Canada", "America/Toronto"),
    "مونتريال": ("CA", "Canada", "America/Toronto"),
    "فانكوفر": ("CA", "Canada", "America/Vancouver"),
    "أوتاوا": ("CA", "Canada", "America/Toronto"),
    # Australia
    "سيدني": ("AU", "Australia", "Australia/Sydney"),
    "ملبورن": ("AU", "Australia", "Australia/Melbourne"),
    "بريسبان": ("AU", "Australia", "Australia/Brisbane"),
    "بيرث": ("AU", "Australia", "Australia/Perth"),
    "أديلايد": ("AU", "Australia", "Australia/Adelaide"),
}

ALIAS_SECTION = "English aliases"
REPLACEMENT_CHAR = "\ufffd"  # what broken UTF-8 decodes to

_NODE_EVAL = r"""
const vm = require('vm'), fs = require('fs');
const [files, expr] = JSON.parse(process.argv[1]);
const ctx = { console: { log() {}, warn() {}, error() {} } };
ctx.window = ctx; ctx.self = ctx; ctx.globalThis = ctx;
ctx.module = { exports: {} };
vm.createContext(ctx);
for (const f of files) vm.runInContext(fs.readFileSync(f, 'utf8'), ctx, { filename: f, timeout: 1000 });
const out = vm.runInContext('(' + expr + ')', ctx, { timeout: 1000 });
process.stdout.write(JSON.stringify(out));
"""


def node_eval(files: list[Path], expr: str):
    """Evaluate Tasbee7 JS files in a sandbox and return `expr` as Python data."""
    arg = json.dumps([[str(f) for f in files], expr])
    res = subprocess.run(
        ["node", "-e", _NODE_EVAL, arg], capture_output=True, text=True, check=True, timeout=15
    )
    return json.loads(res.stdout)


def load(path: Path):
    with open(path, encoding="utf-8-sig") as f:
        return json.load(f)


def dump(obj, rel: str, *, indent: int | None = None) -> Path:
    out = DATA / rel
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        if indent is None:
            json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))
        else:
            json.dump(obj, f, ensure_ascii=False, indent=indent)
        f.write("\n")
    return out


def copy_json(src: Path, rel: str):
    """Copy a JSON file byte for byte after checking that it parses; return the data."""
    data = load(src)
    if src.read_bytes().startswith(b"\xef\xbb\xbf"):
        raise SystemExit(f"{src} starts with a BOM")
    copy(src, rel)
    return data


def copy(src: Path, rel: str) -> Path:
    out = DATA / rel
    if src.suffix.lower() in {".db", ".sqlite", ".sqlite3"} or out.suffix.lower() in {".db", ".sqlite", ".sqlite3"}:
        raise SystemExit("Database copies are not permitted by this sync")
    out.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, out)
    return out


def absolute_media(url: str | None) -> str | None:
    """'../assets/media/x.mp3' -> Tasbee7 Pages URL; http hisnmuslim -> https."""
    if not url:
        return url
    if url.startswith("http://www.hisnmuslim.com/"):
        return "https://" + url[len("http://"):]
    if url.startswith(("http://", "https://")):
        return url
    return TASBEE7_PAGES + re.sub(r"^(\.\./|\./)+", "", url)


# ---------------------------------------------------------------------------
# Quran
# ---------------------------------------------------------------------------
def sync_quran(t7: Path):
    ayahs = copy_json(t7 / "data/quran.json", "quran/quran.json")
    assert len(ayahs) == 6236, len(ayahs)
    assert not any(a["text_uthmani"].startswith("\ufeff") for a in ayahs)

    qpc = copy_json(t7 / "data/quran-qpc.json", "quran/quran-qpc.json")
    assert len(qpc["surahs"]) == 114

    meta = node_eval([t7 / "js/quran-structure.js"], "window.QURAN_META")
    pages_json = load(t7 / "data/quran-pages.json")
    surah_map = node_eval([t7 / "js/surah-map.js"], "SURAH_MAP")
    names = node_eval(
        [t7 / "js/radio-stations.js", t7 / "js/i18n/names.js"], "window.I18N_NAMES"
    )
    assert meta["pages"] == pages_json["pages"], "quran-pages.json and quran-structure.js disagree"
    structure = {
        "source": "api.alquran.cloud /v1/meta (via Tasbee7 js/quran-structure.js)",
        "note": "Each entry is the START [surah, ayah] of a unit; a unit ends one ayah before the next unit starts.",
        "pages": meta["pages"],
        "juzs": meta["juzs"],
        "rubs": meta["rubs"],
        "medinan": pages_json["medinan"],
        "surah_start_page": {str(s["number"]): s["page"] for s in surah_map},
        "surah_names": {k: v for k, v in names["surahs"].items()},
    }
    assert len(structure["pages"]) == 604 and len(structure["juzs"]) == 30 and len(structure["rubs"]) == 240
    dump(structure, "quran/structure.json")

    for tid in TRANSLATIONS:
        tr = copy_json(t7 / f"data/translations/{tid}.json", f"quran/translations/{tid}.json")
        assert len(tr["surahs"]) == 114, tid

    popular = node_eval([t7 / "js/popular-ayat.js"], "window.POPULAR_AYAT")
    dump(popular, "quran/popular-ayat.json", indent=1)

    # Mushaf highlighting rectangles.
    copy(t7 / "db/quranpages.sqlite", "quran/coordinates/ayah-word-rects.sqlite")
    copy(t7 / "json/medina2_coords.json", "quran/coordinates/medina2-ayah-rects.json")
    print(f"  quran: 6236 ayahs, {len(TRANSLATIONS)} translations, {len(popular)} popular ayat")


# ---------------------------------------------------------------------------
# Hadith
# ---------------------------------------------------------------------------
def sync_hadith(t7: Path):
    src = t7 / "assets/hadith"
    for api_id, name in HADITH_COLLECTIONS.items():
        copy_json(src / f"{name}.json", f"hadith/{api_id}.json")
        bad = (src / f"{name}.json").read_text(encoding="utf-8").count(REPLACEMENT_CHAR)
        if bad:
            print(f"  ! {name}.json has {bad} U+FFFD (broken UTF-8) characters")
    copy_json(src / "Index-translated.json", "hadith/index.json")
    copy_json(src / "rand-hadith.json", "hadith/selected.json")
    copy_json(src / "nawawi40-matn.json", "hadith/matn/nawawi40.json")
    copy_json(src / "qudsi40-matn.json", "hadith/matn/qudsi40.json")
    print(f"  hadith: {len(HADITH_COLLECTIONS)} collections + index, matn, selected")


# ---------------------------------------------------------------------------
# Adhkar, Hisn al-Muslim, duas, thabat
# ---------------------------------------------------------------------------
def sync_azkar(t7: Path):
    azkar = copy_json(t7 / "assets/azkar.json", "azkar/azkar.json")
    copy_json(t7 / "assets/salah.json", "azkar/salah.json")

    sleeping = load(t7 / "assets/sleeping-zikr.json")
    for z in sleeping:
        z["audio"] = absolute_media(z.get("audio"))
    dump(sleeping, "azkar/sleeping.json", indent=1)

    # Session recordings played by pages/azkar.html for whole sections.
    dump(
        {
            "morning": absolute_media("../assets/media/Azkar-morning.mp3"),
            "evening": absolute_media("../assets/media/Azkar-night.mp3"),
            "ruqyah": absolute_media("../assets/media/rokia06.mp3"),
        },
        "azkar/audio.json",
        indent=1,
    )

    # Hisn al-Muslim: hisn_complete.json (132 chapters, 267 items with English
    # and transliteration) enriched with hisn-matn.json (category, the global
    # item number, the grading summary and the full reference of each item).
    hisn = load(t7 / "assets/hisn_complete.json")
    matn = load(t7 / "assets/hisn-matn.json")
    by_n = {c["n"]: c for c in matn["hadiths"]}
    assert len(hisn) == 132
    for ch in hisn:
        ch["audio"] = absolute_media(ch.get("audio"))
        m = by_n.get(ch["id"])
        heads = []
        if m:
            ch["category"] = m.get("cat")
            cur = None
            for b in m["blocks"]:
                if "head" in b:
                    cur = {"head": b["head"], "src": None}
                    heads.append(cur)
                elif "src" in b and cur is not None and cur["src"] is None:
                    cur["src"] = b["src"]
        items = ch.get("items", [])
        if len(heads) != len(items):
            print(f"  ! hisn chapter {ch['id']}: {len(items)} items vs {len(heads)} matn heads")
        for item, h in zip(items, heads):
            item["audio"] = absolute_media(item.get("audio"))
            item["number"] = h["head"].get("n")
            item["source_short"] = h["head"].get("short")
            item["reference"] = h["src"]
    dump(hisn, "azkar/hisn.json")
    matn["audio"]["base"] = absolute_media(matn["audio"]["base"])
    matn["categories"] = book_categories(t7, "hisn.html", "hb_hisn_cat")
    dump(matn, "azkar/hisn-matn.json")

    th = node_eval([t7 / "js/thabat-content.js"], "window.THABAT_CONTENT")
    dump(th, "thabat/thabat.json", indent=1)
    items = sum(len(c.get("items", [])) for c in hisn)
    print(f"  azkar: hisn {len(hisn)} chapters / {items} items, morning {len(azkar['morning'])}, "
          f"evening {len(azkar['night'])}, ruqyah {len(azkar['ruqia'])}")


def book_categories(t7: Path, page: str, i18n_prefix: str) -> dict:
    """Category labels of a hadith-book page: Arabic from the page, English from i18n/en.js."""
    html = (t7 / f"pages/{page}").read_text(encoding="utf-8")
    m = re.search(r"cats:\s*\{(.*?)\}", html, re.S)
    if not m:
        raise SystemExit(f"no category labels in pages/{page}")
    ar = dict(re.findall(r"(\w+):\s*'([^']*)'", m.group(1)))
    en_src = (t7 / "js/i18n/en.js").read_text(encoding="utf-8")
    en = dict(re.findall(rf'"{i18n_prefix}_(\w+)":\s*"([^"]*)"', en_src))
    return {k: {"ar": v, "en": en.get(k, "")} for k, v in ar.items()}


def sync_duas(t7: Path):
    for i in range(1, 6):
        copy_json(t7 / f"assets/duaa-0{i}.json", f"duas/duaa-0{i}.json")
    book = load(t7 / "assets/duaa-book.json")
    book["categories"] = book_categories(t7, "duaa.html", "hb_duaa_cat")
    dump(book, "duas/duaa-book.json")
    print("  duas: 5 books + the structured dua book")


# ---------------------------------------------------------------------------
# Audio
# ---------------------------------------------------------------------------
def sync_audio(t7: Path) -> list[str]:
    """Update metadata only, preserving published station and reciter IDs."""
    aliases = {"220": "9", "92": "dosari", "245": "mansour-al-salmi"}
    names = node_eval([t7 / "js/radio-stations.js", t7 / "js/i18n/names.js"], "window.I18N_NAMES")
    old_reciters = load(DATA / "audio/reciters.json")["reciters"]
    by_id = {str(r["id"]): r for r in old_reciters}
    reciters = []
    for f in sorted((t7 / "json").glob("audio-*.json")):
        for r in load(f)["reciters"]:
            rid = str(r["id"])
            old = by_id.get(rid, {})
            if not r.get("englishName"):
                latin = old.get("englishName") or names["reciters"].get(rid, {}).get("en")
                if latin:
                    r["englishName"] = latin
            photo = r.pop("photo", None)
            if photo:
                rel = f"reciters/{Path(photo).name}"
                if (STATIC / rel).is_file():
                    r["photo"] = rel
            elif old.get("photo") and (STATIC / old["photo"]).is_file():
                r["photo"] = old["photo"]
            if not r.get("englishName"):
                raise SystemExit(f"Review missing English name for {rid}")
            reciters.append(r)
    ids = [str(r["id"]) for r in reciters]
    if not ids or len(ids) != len(set(ids)):
        raise SystemExit("Empty or duplicate source reciter IDs")
    for old in old_reciters:
        rid = str(old["id"])
        if rid not in ids:
            legacy = {**old, "deprecated": True}
            if aliases.get(rid) in ids:
                legacy["canonical_id"] = aliases[rid]
            reciters.append(legacy)
    old_stations = load(DATA / "audio/stations.json")["stations"]
    by_name = {s["name"]: {"id": i, **s} for i, s in enumerate(old_stations, 1)}
    stations = node_eval([t7 / "js/radio-stations.js"], "RADIO_STATIONS")
    station_names = [s["name"] for s in stations]
    if len(set(station_names)) != len(station_names) or not stations:
        raise SystemExit("Empty or duplicate source radio station names")
    missing = set(by_name) - set(station_names)
    if missing:
        raise SystemExit(f"Review removed/renamed radio stations to preserve public IDs: {sorted(missing)}")
    for station in stations:
        previous = by_name.get(station["name"])
        if previous:
            station["id"] = previous["id"]
            # Existing bilingual labels are keyed by identity, not by source order.
            if previous.get("name_en"):
                station["name_en"] = previous["name_en"]
        else:
            # Positional upstream translations cannot establish an identity for new stations.
            raise SystemExit(f"Review English name and stable ID for new station {station['name']}")
    ayah_reciters = node_eval([t7 / "js/reciters.js"], "window.EVERYAYAH_RECITERS")
    old_ayah = load(DATA / "audio/ayah-reciters.json")
    if set(r["id"] for r in old_ayah["reciters"]) - set(r["id"] for r in ayah_reciters):
        raise SystemExit("Review removed ayah reciter IDs before publishing")
    # Keep publisher URLs and existing covers; adopt only checksum metadata for
    # exactly matching book identities/content. Never expose alternate PDF mirrors.
    books_rel = "books/risala.json"
    source_books = load(t7 / "data/books/risala.json")
    books = load(DATA / books_rel)
    old_book_ids = {r["id"] for r in books["books"]}
    source_by_id = {r["id"]: r for r in source_books["books"]}
    if old_book_ids != set(source_by_id) or len(source_by_id) != len(source_books["books"]):
        raise SystemExit("Review changed Haramain book IDs before publishing")
    for record in books["books"]:
        upstream = source_by_id[record["id"]]
        for field in ("id", "pdf", "size", "pages", "title", "author"):
            if record.get(field) != upstream.get(field):
                raise SystemExit(f"Review changed book metadata: {record['id']} ({field})")
        checksum = upstream.get("sha256")
        if checksum:
            if not re.fullmatch(r"[a-f0-9]{64}", checksum):
                raise SystemExit(f"Invalid checksum: {record['id']}")
            record["sha256"] = checksum
    updates = {
        books_rel: books,
        "audio/reciters.json": {"reciters": reciters},
        "audio/stations.json": {"stations": stations},
        "audio/ayah-reciters.json": {**old_ayah, "reciters": ayah_reciters},
    }
    changed = []
    for rel, value in updates.items():
        if load(DATA / rel) != value:
            dump(value, rel, indent=1)
            changed.append(rel)
    print(f"Audio: {len(ids)} active recitations, {len(reciters)-len(ids)} deprecated IDs, {len(stations)} stations, {len(ayah_reciters)} ayah reciters")
    return changed


# ---------------------------------------------------------------------------
# Prayer: cities
# ---------------------------------------------------------------------------
def _haversine(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(h))


def sync_cities(t7: Path):
    src = (t7 / "data/cities.js").read_text(encoding="utf-8")
    coords = node_eval([t7 / "data/cities.js"], "cityCoordinatesMap")
    section = None
    sections: dict[str, str] = {}
    for line in src.splitlines():
        m = re.match(r"\s*//\s*=====\s*(.+?)\s*=====", line)
        if m:
            section = m.group(1)
            continue
        m = re.match(r'\s*"([^"]+)"\s*:\s*\{', line)
        if m and section:
            sections.setdefault(m.group(1), section)

    cities: dict[str, dict] = {}
    aliases = []
    for name, c in coords.items():
        sec = sections.get(name)
        if sec == ALIAS_SECTION:
            aliases.append(name)
            continue
        info = CITY_OVERRIDES.get(name) or SECTION_COUNTRY.get(sec)
        if not info:
            raise SystemExit(f"no country/time zone for city {name!r} (section {sec!r})")
        code, country, tz = info
        cities[name] = {"lat": c["lat"], "lng": c["lng"], "country": country,
                        "country_code": code, "tz": tz}
    for name in aliases:
        c = coords[name]
        nearest = min(cities.items(), key=lambda kv: _haversine((c["lat"], c["lng"]), (kv[1]["lat"], kv[1]["lng"])))
        dist = _haversine((c["lat"], c["lng"]), (nearest[1]["lat"], nearest[1]["lng"]))
        if dist > 400:
            raise SystemExit(f"alias {name!r} has no Arabic city within 400 km")
        cities[name] = {"lat": c["lat"], "lng": c["lng"], "country": nearest[1]["country"],
                        "country_code": nearest[1]["country_code"], "tz": nearest[1]["tz"],
                        "alias_of": nearest[0] if dist < 1 else None}
        if cities[name]["alias_of"] is None:
            cities[name].pop("alias_of")
        else:
            cities[nearest[0]].setdefault("name_en", name)
    unknown = sorted(set(CITY_NAMES_EN) - set(cities))
    if unknown:
        raise SystemExit(f"city_names_en.py names cities that are not in cities.js: {unknown}")
    for ar, en in CITY_NAMES_EN.items():
        cities[ar].setdefault("name_en", en)
    dump(cities, "prayer/cities.json", indent=1)
    print(f"  prayer: {len(cities)} cities ({len(aliases)} English aliases)")


# ---------------------------------------------------------------------------
# Learning texts (mutun) and the PDF library
# ---------------------------------------------------------------------------
def sync_tafsir(t7: Path):
    for src, dest in (("tafsir-ibn-kathir", "tafsir-ibn-kathir"), ("tafsir-qortobi", "tafsir-qurtobi"),
                      ("tafsir-baghawi", "tafsir-baghawi"), ("tafsir-saadi", "tafsir-saadi")):
        copy(t7 / f"db/{src}.db", f"tafsir/{dest}.db")
    print("  tafsir: ibn kathir, qurtubi, baghawi, sa'di")


def sync_texts(t7: Path):
    for rel in ("tajweed/tuhfa", "tajweed/jazariyya", "nahw/ajurrumiyya", "nahw/kids"):
        copy_json(t7 / f"data/{rel}.json", f"mutun/{rel}.json")
    for f in sorted((t7 / "data/books").glob("*.json")):
        lib = load(f)
        for b in lib.get("books", []):
            cover = t7 / b["cover"] if b.get("cover") else None
            if cover and cover.exists():
                dest = STATIC / "books" / cover.name
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(cover, dest)
                b["cover"] = f"books/{cover.name}"
            else:
                b.pop("cover", None)
        dump(lib, f"books/{f.name}", indent=1)
    print("  mutun: tuhfa, jazariyya, ajurrumiyya, nahw kids; books library")


# ---------------------------------------------------------------------------
def git_head(repo: Path) -> str | None:
    try:
        return subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"],
                              capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        return None


def write_manifest(t7: Path):
    files = {}
    for p in sorted(DATA.rglob("*")):
        if p.is_file() and p.name != "manifest.json":
            h = hashlib.sha256(p.read_bytes()).hexdigest()
            files[p.relative_to(DATA).as_posix()] = {"size": p.stat().st_size, "sha256": h}
    manifest = {
        "source": "https://github.com/SolimanAnas/Tasbee7",
        "source_commit": git_head(t7),
        "synced_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "files": files,
    }
    dump(manifest, "manifest.json", indent=1)


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    t7 = Path(sys.argv[1]).resolve()
    if not (t7 / "json/audio-01.json").is_file() or not (t7 / "js/radio-stations.js").is_file():
        raise SystemExit(f"{t7} lacks Tasbee7 audio catalog sources")
    commit = git_head(t7)
    if not commit:
        raise SystemExit("Expected a Git checkout for exact source provenance")
    dirty = subprocess.run(["git", "-C", str(t7), "status", "--porcelain", "--", "json", "js", "data/books/risala.json"], capture_output=True, text=True, check=True).stdout
    if dirty.strip():
        raise SystemExit("Source catalog checkout is dirty; use a committed revision")
    changed = sync_audio(t7)
    if not changed:
        print("Catalog metadata already current; nothing written.")
        return
    manifest = load(DATA / "manifest.json")
    previous = manifest.get("catalog_sync", {})
    provenance = dict(previous.get("provenance", {}))
    for rel in previous.get("files", []):
        provenance.setdefault(rel, {"source_commit": previous.get("source_commit"), "synced_at": previous.get("synced_at")})
    now = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    for rel in changed:
        raw = (DATA / rel).read_bytes()
        manifest["files"][rel] = {"size": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
        provenance[rel] = {"source_commit": commit, "synced_at": now}
    manifest["catalog_sync"] = {"source_commit": commit, "synced_at": now, "files": changed,
        "provenance": provenance, "scope": "Audio and book catalog metadata only; other datasets retain baseline provenance."}
    dump(manifest, "manifest.json", indent=1)
    print("Updated:", ", ".join(changed))


if __name__ == "__main__":
    main()
