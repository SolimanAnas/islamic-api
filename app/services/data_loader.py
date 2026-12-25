"""Loads every dataset in data/ into one in-memory store at startup.

All data is synced from the Zad Al-Muslim app (Tasbee7) by
scripts/sync_from_tasbee7.py; see docs/DATA.md for sources.
"""

from __future__ import annotations

import json
from bisect import bisect_right
from typing import Any

from app.config import DATA_DIR
from app.utils.arabic import normalize

# Sajdah ayahs (Tanzil quran-data metadata: 15 places, with Tanzil's type).
SAJDAS = [
    (7, 206, "recommended"), (13, 15, "recommended"), (16, 50, "recommended"),
    (17, 109, "recommended"), (19, 58, "recommended"), (22, 18, "recommended"),
    (22, 77, "recommended"), (25, 60, "recommended"), (27, 26, "recommended"),
    (32, 15, "obligatory"), (38, 24, "recommended"), (41, 38, "obligatory"),
    (53, 62, "obligatory"), (84, 21, "recommended"), (96, 19, "obligatory"),
]
# Start of each of the 7 manzils (Tanzil quran-data metadata).
MANZILS = [(1, 1), (5, 1), (10, 1), (17, 1), (26, 1), (37, 1), (50, 1)]

HADITH_COLLECTIONS = {
    "bukhari": ("Sahih al-Bukhari", "صحيح البخاري"),
    "muslim": ("Sahih Muslim", "صحيح مسلم"),
    "abudawud": ("Sunan Abi Dawud", "سنن أبي داود"),
    "tirmidhi": ("Jami at-Tirmidhi", "جامع الترمذي"),
    "nasai": ("Sunan an-Nasa'i", "سنن النسائي"),
    "ibnmajah": ("Sunan Ibn Majah", "سنن ابن ماجه"),
    "mishkat": ("Mishkat al-Masabih", "مشكاة المصابيح"),
    "riyad_assalihin": ("Riyad as-Salihin", "رياض الصالحين"),
    "bulugh_almaram": ("Bulugh al-Maram", "بلوغ المرام"),
    "aladab_almufrad": ("Al-Adab Al-Mufrad", "الأدب المفرد"),
    "shamail_muhammadiyah": ("Shama'il Muhammadiyah", "الشمائل المحمدية"),
    "qudsi40": ("40 Hadith Qudsi", "الأحاديث القدسية الأربعون"),
    "nawawi40": ("40 Hadith Nawawi", "الأربعون النووية"),
}

TRANSLATION_ALIASES = {
    "en": "en.sahih", "ur": "ur.junagarhi", "tr": "tr.diyanet",
    "ku": "ku.asan", "ckb": "ku.asan", "ar": "ar.muyassar", "muyassar": "ar.muyassar",
}

MUTUN = {
    "tuhfa": ("tajweed", "mutun/tajweed/tuhfa.json"),
    "jazariyya": ("tajweed", "mutun/tajweed/jazariyya.json"),
    "ajurrumiyya": ("nahw", "mutun/nahw/ajurrumiyya.json"),
}


class DataStore:
    """Central data store holding all loaded Islamic data in memory."""

    def __init__(self):
        # Quran
        self.quran_ayahs: list[dict] = []
        self.ayah_index: dict[tuple[int, int], int] = {}
        self.quran_surahs: list[dict] = []
        self.structure: dict = {}
        self.units: dict[str, list[tuple[int, int]]] = {}
        self.translations: dict[str, dict] = {}
        self.qpc: list[list[str]] = []
        self.popular_ayat: list[dict] = []
        # Hadith
        self.hadith_collections: dict[str, dict] = {}
        self.hadith_matn: dict[str, dict] = {}
        self.hadith_selected: list[dict] = []
        # Adhkar & duas
        self.hisn_chapters: list[dict] = []
        self.hisn_matn: dict = {}
        self.azkar_morning: list[dict] = []
        self.azkar_evening: list[dict] = []
        self.azkar_ruqyah: list[dict] = []
        self.azkar_sleeping: list[dict] = []
        self.salah: list[dict] = []
        self.azkar_audio: dict = {}
        self.dua_books: dict[str, dict] = {}
        self.dua_book: dict = {}
        self.thabat: dict = {}
        # Audio
        self.radio_stations: list[dict] = []
        self.radio_stations_by_id: dict[int, dict] = {}
        self.reciters: list[dict] = []
        self.reciters_by_id: dict[str, dict] = {}
        self.ayah_reciters: dict = {}
        # Prayer
        self.cities: dict[str, dict] = {}
        # Texts
        self.mutun: dict[str, dict] = {}
        self.nahw_kids: dict = {}
        self.books: dict[str, dict] = {}
        self.manifest: dict = {}
        self._search_cache: dict[Any, list[str]] = {}

    # ------------------------------------------------------------------ helpers
    def ayah(self, surah: int, ayah: int) -> dict | None:
        i = self.ayah_index.get((surah, ayah))
        return self.quran_ayahs[i] if i is not None else None

    def unit_ayahs(self, unit: str, number: int) -> list[dict]:
        start, end = self.units[unit][number - 1]
        return self.quran_ayahs[start:end + 1]

    def cached(self, key: Any, build):
        """Return the value cached under `key`, building it on first use."""
        value = self._search_cache.get(key)
        if value is None:
            value = build()
            self._search_cache[key] = value
        return value

    def search_texts(self, key: Any, items: list[dict], fields: tuple[str, ...]) -> list[str]:
        """Normalised haystacks for `items`, built once per key and cached."""
        return self.cached(
            key, lambda: [normalize(" ".join(str(it.get(f) or "") for f in fields)) for it in items]
        )


_store: DataStore | None = None


def get_store() -> DataStore:
    global _store
    if _store is None:
        _store = DataStore()
    return _store


def _load_json(rel: str) -> Any:
    path = DATA_DIR / rel
    if not path.exists():
        print(f"  ! missing {rel}")
        return None
    with open(path, "r", encoding="utf-8-sig") as f:
        return json.load(f)


def load_all_data():
    store = get_store()
    print("Loading Islamic data...")
    _load_quran(store)
    _load_hadith(store)
    _load_azkar(store)
    _load_duas(store)
    _load_audio(store)
    _load_prayer(store)
    _load_texts(store)
    store.manifest = _load_json("manifest.json") or {}
    print("Data loaded.")


def warm_search_indexes():
    """Build the big search indexes ahead of the first search (run in a background thread)."""
    store = get_store()
    from app.utils.arabic import skeleton

    store.cached("quran-ar", lambda: [skeleton(a["text_uthmani"]) for a in store.quran_ayahs])
    for key, col in store.hadith_collections.items():
        store.search_texts(("hadith", key, "ar"), col["hadiths"], ("arabic",))
        if "en" in col["languages"]:
            store.search_texts(("hadith", key, "en"), col["hadiths"], ("english", "narrator"))


# ---------------------------------------------------------------------- Quran
def _unit_ranges(starts: list[list[int]], index: dict, total: int) -> list[tuple[int, int]]:
    begin = [index[(s, a)] for s, a in starts]
    return [(b, (begin[i + 1] - 1) if i + 1 < len(begin) else total - 1) for i, b in enumerate(begin)]


def _load_quran(store: DataStore):
    data = _load_json("quran/quran.json")
    if not data:
        return
    store.structure = _load_json("quran/structure.json") or {}
    qpc = _load_json("quran/quran-qpc.json")
    store.qpc = qpc["surahs"] if qpc else []
    store.popular_ayat = _load_json("quran/popular-ayat.json") or []

    stripped = _strip_prepended_basmala(data)
    for i, a in enumerate(data):
        store.ayah_index[(a["surah"], a["ayah"])] = i
    total = len(data)

    st = store.structure
    units = {}
    if st:
        units["page"] = _unit_ranges(st["pages"], store.ayah_index, total)
        units["juz"] = _unit_ranges(st["juzs"], store.ayah_index, total)
        units["rub"] = _unit_ranges(st["rubs"], store.ayah_index, total)
        units["hizb"] = _unit_ranges(st["rubs"][::4], store.ayah_index, total)
    units["manzil"] = _unit_ranges(MANZILS, store.ayah_index, total)
    store.units = units
    starts = {k: [r[0] for r in v] for k, v in units.items()}
    sajdas = {(s, a): t for s, a, t in SAJDAS}

    medinan = set(st.get("medinan", []))
    names = st.get("surah_names", {})
    surah_map: dict[int, dict] = {}
    for i, a in enumerate(data):
        a["number"] = i + 1
        for unit, st_list in starts.items():
            a[unit] = bisect_right(st_list, i)
        a["hizb_quarter"] = a.pop("rub")
        t = sajdas.get((a["surah"], a["ayah"]))
        a["sajda"] = {"type": t} if t else False
        if store.qpc:
            a["text_qpc"] = store.qpc[a["surah"] - 1][a["ayah"] - 1]
        s = a["surah"]
        if s not in surah_map:
            n = names.get(str(s), {})
            surah_map[s] = {
                "number": s,
                "name_ar": a.get("surah_name", ""),
                "name_en": a.get("surah_name_en", ""),
                "name_transliteration": n.get("en", a.get("surah_name_en", "")),
                "name_tr": n.get("tr", ""),
                "revelation_type": "medinan" if s in medinan else "meccan",
                # Recited/written before ayah 1 (surah 1 counts it as ayah 1; surah 9 has none).
                "bismillah": s not in (1, 9),
                "ayah_count": 0,
                "start_page": a["page"],
                "start_juz": a["juz"],
                "ayahs": [],
            }
        surah_map[s]["ayah_count"] += 1
        surah_map[s]["end_page"] = a["page"]
        surah_map[s]["end_juz"] = a["juz"]
        surah_map[s]["ayahs"].append(a)
    store.quran_ayahs = data
    store.quran_surahs = [surah_map[k] for k in sorted(surah_map)]

    tdir = DATA_DIR / "quran" / "translations"
    if tdir.exists():
        for f in sorted(tdir.glob("*.json")):
            t = _load_json(f"quran/translations/{f.name}")
            store.translations[t["id"]] = t
    print(f"  Quran: {len(store.quran_surahs)} surahs, {total} ayahs, "
          f"{len(store.translations)} translations (basmala split from {stripped} first ayahs)")


def _strip_prepended_basmala(ayahs: list[dict]) -> int:
    """quran.json (Tanzil layout) prefixes ayah 1 of surahs 2-114 with the basmala.

    The basmala is not part of those ayahs, so it is split off here; surahs expose it
    as `bismillah`. Surah 1 keeps it (it is ayah 1) and surah 9 has none.
    """
    count = 0
    for a in ayahs:
        if a["ayah"] != 1 or a["surah"] in (1, 9):
            continue
        for key in ("text_uthmani", "text_clean"):
            words = a[key].split(" ")
            if len(words) > 4 and normalize(" ".join(words[:4])) == "بسم الله الرحمن الرحيم":
                a[key] = " ".join(words[4:])
                if key == "text_uthmani":
                    count += 1
    return count


# --------------------------------------------------------------------- Hadith
def _hadith_sunnah_format(key: str, data: dict, index: dict) -> tuple[list, list, dict]:
    """sunnah.com-style books: Arabic text, grades, numbered sections."""
    md = data.get("metadata", {})
    names_ar = (index.get(key) or {}).get("sections", {})
    details = md.get("section_details", {})
    # Some books (Bukhari) leave reference.book = 0 for a few hundred hadith
    # although section 0 is an empty placeholder; place those by number range.
    placeholder0 = not md.get("sections", {}).get("0") and not details.get("0", {}).get("hadithnumber_first")
    ranges = sorted(
        (d["hadithnumber_first"], d["hadithnumber_last"], int(sid))
        for sid, d in details.items()
        if d.get("hadithnumber_first")
    )
    firsts = [r[0] for r in ranges]

    def section_for(number) -> int | None:
        i = bisect_right(firsts, number) - 1
        if i >= 0 and ranges[i][0] <= number <= ranges[i][1]:
            return ranges[i][2]
        return None

    hadiths = []
    for h in data.get("hadiths", []):
        text = (h.get("text") or "").strip()
        if not text:
            continue
        ref = h.get("reference") or {}
        section_id = ref.get("book")
        if section_id == 0 and placeholder0:
            section_id = section_for(h.get("hadithnumber")) or 0
        hadiths.append({
            "collection": key,
            "number": h.get("hadithnumber"),
            "arabic_number": h.get("arabicnumber"),
            "section_id": section_id,
            "section_hadith": ref.get("hadith"),
            "arabic": text,
            "english": None,
            "narrator": None,
            "grades": h.get("grades") or [],
        })
    counts: dict[int, int] = {}
    for h in hadiths:
        counts[h["section_id"]] = counts.get(h["section_id"], 0) + 1
    sections = []
    for sid, name_en in md.get("sections", {}).items():
        sid_i = int(sid)
        d = details.get(sid, {})
        if not name_en and not names_ar.get(sid) and not counts.get(sid_i):
            continue
        sections.append({
            "id": sid_i,
            "name_ar": names_ar.get(sid, ""),
            "name_en": name_en or "",
            "hadith_count": counts.get(sid_i, 0),
            "hadith_first": d.get("hadithnumber_first"),
            "hadith_last": d.get("hadithnumber_last"),
        })
    about = {"name_en_source": md.get("name")}
    return hadiths, sections, about


def _hadith_json_format(key: str, data: dict) -> tuple[list, list, dict]:
    """hadith-json books: Arabic + English (narrator, text) and chapters."""
    md = data.get("metadata", {})
    hadiths = []
    for h in data.get("hadiths", []):
        en = h.get("english") or {}
        if isinstance(en, str):
            en = {"text": en}
        hadiths.append({
            "collection": key,
            "number": h.get("idInBook"),
            "id": h.get("id"),
            "section_id": h.get("chapterId"),
            "arabic": h.get("arabic", ""),
            "english": en.get("text"),
            "narrator": en.get("narrator"),
            "grades": [],
        })
    counts: dict[int, int] = {}
    first: dict[int, int] = {}
    last: dict[int, int] = {}
    for h in hadiths:
        sid = h["section_id"]
        counts[sid] = counts.get(sid, 0) + 1
        first.setdefault(sid, h["number"])
        last[sid] = h["number"]
    sections = [
        {
            "id": c["id"],
            "name_ar": c.get("arabic", ""),
            "name_en": c.get("english", ""),
            "hadith_count": counts.get(c["id"], 0),
            "hadith_first": first.get(c["id"]),
            "hadith_last": last.get(c["id"]),
        }
        for c in data.get("chapters", [])
    ]
    ar, en = md.get("arabic", {}), md.get("english", {})
    about = {
        "author_ar": ar.get("author"), "author_en": en.get("author"),
        "introduction_ar": ar.get("introduction") or None,
        "introduction_en": en.get("introduction") or None,
    }
    return hadiths, sections, about


def _load_hadith(store: DataStore):
    index = _load_json("hadith/index.json") or {}
    for key, (name_en, name_ar) in HADITH_COLLECTIONS.items():
        data = _load_json(f"hadith/{key}.json")
        if not data:
            continue
        if "chapters" in data:
            hadiths, sections, about = _hadith_json_format(key, data)
            fmt = "ar+en"
        else:
            hadiths, sections, about = _hadith_sunnah_format(key, data, index)
            fmt = "ar+grades"
        store.hadith_collections[key] = {
            "id": key,
            "name_ar": name_ar,
            "name_en": name_en,
            "languages": ["ar", "en"] if fmt == "ar+en" else ["ar"],
            "has_grades": any(h["grades"] for h in hadiths),
            "total_hadith": len(hadiths),
            "about": {k: v for k, v in about.items() if v},
            "sections": sections,
            "hadiths": hadiths,
            "by_number": {h["number"]: h for h in hadiths},
        }
    for key in ("nawawi40", "qudsi40"):
        m = _load_json(f"hadith/matn/{key}.json")
        if m:
            store.hadith_matn[key] = m
    store.hadith_selected = _load_json("hadith/selected.json") or []
    total = sum(c["total_hadith"] for c in store.hadith_collections.values())
    print(f"  Hadith: {len(store.hadith_collections)} collections, {total} hadith")


# --------------------------------------------------------------------- Adhkar
def _load_azkar(store: DataStore):
    data = _load_json("azkar/azkar.json")
    if data:
        store.azkar_morning = data.get("morning", [])
        store.azkar_evening = data.get("night", data.get("evening", []))
        store.azkar_ruqyah = data.get("ruqia", [])
    store.azkar_sleeping = _load_json("azkar/sleeping.json") or []
    store.salah = _load_json("azkar/salah.json") or []
    store.azkar_audio = _load_json("azkar/audio.json") or {}
    store.hisn_chapters = _load_json("azkar/hisn.json") or []
    store.hisn_matn = _load_json("azkar/hisn-matn.json") or {}
    store.thabat = _load_json("thabat/thabat.json") or {}
    print(f"  Adhkar: morning={len(store.azkar_morning)} evening={len(store.azkar_evening)} "
          f"ruqyah={len(store.azkar_ruqyah)} hisn={len(store.hisn_chapters)} chapters")


def _load_duas(store: DataStore):
    for i in range(1, 6):
        data = _load_json(f"duas/duaa-{i:02d}.json")
        if data:
            items = []
            for group in data:
                for it in group.get("items", []):
                    items.append({**it, "group": group.get("title", "")})
            store.dua_books[f"book-{i}"] = {
                "id": f"book-{i}",
                "title": data[0].get("title", f"Book {i}") if data else f"Book {i}",
                "groups": [g.get("title", "") for g in data],
                "items": items,
            }
    store.dua_book = _load_json("duas/duaa-book.json") or {}


# ---------------------------------------------------------------------- Audio
def _load_audio(store: DataStore):
    data = _load_json("audio/stations.json")
    if data:
        store.radio_stations = [{"id": i + 1, **s} for i, s in enumerate(data.get("stations", []))]
        store.radio_stations_by_id = {s["id"]: s for s in store.radio_stations}
    data = _load_json("audio/reciters.json")
    if data:
        all_reciters = data.get("reciters", [])
        store.reciters = [r for r in all_reciters if not r.get("deprecated")]
        store.reciters_by_id = {str(r["id"]): r for r in all_reciters}
    store.ayah_reciters = _load_json("audio/ayah-reciters.json") or {}
    print(f"  Audio: {len(store.reciters)} reciters, {len(store.radio_stations)} stations, "
          f"{len(store.ayah_reciters.get('reciters', []))} ayah-by-ayah reciters")


def _load_prayer(store: DataStore):
    store.cities = _load_json("prayer/cities.json") or {}
    print(f"  Prayer: {len(store.cities)} cities")


def _load_texts(store: DataStore):
    for key, (_, rel) in MUTUN.items():
        d = _load_json(rel)
        if d:
            store.mutun[key] = d
    store.nahw_kids = _load_json("mutun/nahw/kids.json") or {}
    bdir = DATA_DIR / "books"
    if bdir.exists():
        for f in sorted(bdir.glob("*.json")):
            d = _load_json(f"books/{f.name}")
            store.books[d.get("id", f.stem)] = d
