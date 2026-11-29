"""Quran response helpers shared by the Quran, mushaf and search routers."""

from __future__ import annotations

from fastapi import HTTPException

from app.services.data_loader import TRANSLATION_ALIASES, get_store

AYAH_KEYS = (
    "number", "surah", "ayah", "text_uthmani", "text_qpc", "text_clean",
    "surah_name", "surah_name_en", "page", "juz", "hizb", "hizb_quarter", "manzil", "sajda",
)


def parse_translations(value: str | None) -> list[str]:
    """'en,ur.junagarhi' -> ['en.sahih', 'ur.junagarhi']; 'all' -> every translation."""
    if not value:
        return []
    store = get_store()
    if value.strip().lower() == "all":
        return list(store.translations)
    ids = []
    for part in value.split(","):
        part = part.strip()
        if not part:
            continue
        tid = TRANSLATION_ALIASES.get(part.lower(), part)
        if tid not in store.translations:
            raise HTTPException(
                status_code=400,
                detail=f"Unknown translation '{part}'. Available: {', '.join(store.translations)}",
            )
        if tid not in ids:
            ids.append(tid)
    return ids


def format_ayah(a: dict, translations: list[str] | None = None) -> dict:
    out = {k: a[k] for k in AYAH_KEYS if k in a}
    if translations:
        store = get_store()
        out["translations"] = {
            tid: store.translations[tid]["surahs"][a["surah"] - 1][a["ayah"] - 1]
            for tid in translations
        }
    return out


def format_ayahs(ayahs: list[dict], translations: list[str] | None = None) -> list[dict]:
    return [format_ayah(a, translations) for a in ayahs]


def surah_summary(s: dict) -> dict:
    return {k: v for k, v in s.items() if k != "ayahs"}


def get_surah_or_404(number: int) -> dict:
    store = get_store()
    if not 1 <= number <= len(store.quran_surahs):
        raise HTTPException(status_code=404, detail="Surah not found (1-114)")
    return store.quran_surahs[number - 1]


def translation_info(t: dict) -> dict:
    return {k: v for k, v in t.items() if k != "surahs"}
