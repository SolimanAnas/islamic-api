# Changelog

## Unreleased

- Align active recitation catalog (260 records), preserve three legacy IDs and each original recording.
- Refresh Cairo radio metadata and place Makkah first without changing station IDs or English labels.
- Add 19 source PDF checksums while retaining publisher links; no mirror or media imports.
- Restrict data sync to catalog metadata, preserve baseline and per-file provenance, and avoid force pushes.
- Refresh API documentation, developer guides, discoverability and API-specific social image.
- No database or Tasbee7 changes.

## 2.0.0

All data is now synced from the Zad Al-Muslim app (Tasbee7) by `scripts/sync_from_tasbee7.py`, with
its source commit and file hashes in `data/manifest.json`. Paths stay under `/v1`.

### New

* **Quran** — QPC Hafs text; page, juz, hizb, hizb quarter, manzil and sajdah on every ayah; 5
  translations (`?translation=en,ur` or `all`); `/hizb/{n}`, `/hizb-quarter/{n}`, `/manzil/{n}`,
  `/ayah/{number}`, `/structure`, `/sajdas`, `/random`, `/popular`, `/translations/...`; surah metadata
  (revelation type, pages, juz, transliterated and Turkish names); search that ignores diacritics and
  Uthmani spelling, with `mode=phrase|all|any`, surah and juz filters, and translation search.
* **Mushaf** — the 5 Zad Al-Muslim editions (`zad-*`), ayah rectangles (`/page/{n}/ayah-rects`,
  `/{version}/page/{n}/ayah-rects`), `/{version}/pages`.
* **Tafsir** — at-Tafsir al-Muyassar, `/tafsir/ayah/{s}/{a}` (all books), author metadata,
  diacritics-insensitive search.
* **Hadith** — one record shape for all 13 collections; section names in Arabic and English;
  `/sections/{id}`, `/matn` (an-Nawawi's Forty, the Forty Qudsi), `/random`, `/daily`, `/selected`.
* **Adhkar** — ruqyah; source and virtue (fadl) on every dhikr; the complete Hisn al-Muslim
  (267 adhkar; v1 had 175, and 92 of its 132 chapters were empty) with references, grading and categories;
  `/sections`, `/random`, `/hisn/categories`, `/hisn/matn`.
* **Duas** — Bustan ad-Du'a (`/duas/bustan`).
* **Audio** — 263 reciters (was 23) with photos and every track URL, `/reciters/{id}`,
  `/reciters/{id}/surah/{n}`, 46 ayah-by-ayah reciters, 173 stations with fallback URLs and English
  names.
* **Prayer** — computed offline (no more aladhan.com dependency), same minutes as the app; 12 methods,
  madhab, high-latitude and polar rules, adjustments, custom angles, any date; `/calendar`, `/next`,
  `/qibla`, `/methods`, `/countries`; 639 cities (was 287) with country and time zone.
* **Calendar** — `/v1/calendar`: Umm al-Qura conversion, months, occasions, white days.
* **Mutun**, **Books**, **Thabat** — new domains.
* gzip, `Cache-Control`, a JSON error envelope, `/v1` reports counts and the data's source commit.

### Fixed

* `/v1/quran/page/{n}` always returned no ayahs.
* 75 hadith in six collections contained broken UTF-8 (U+FFFD); Al-Fatihah 1:1 started with a BOM.
* Ayah 1 of surahs 2–114 included the basmala.
* Hadith sections of the seven English collections were empty, and sections carried no hadith counts or ranges.
* Arabic search needed exact diacritics.
* `prayer/times?lat=0&lon=...` was rejected (0 treated as missing).
* CORS sent `allow_credentials` with `*` origins.

### Changed response shapes

* Hadith records: `{collection, number, arabic_number?, id?, section_id, section_hadith?, arabic,
  english, narrator, grades}` instead of each source's raw fields (`hadithnumber`, `text`,
  `idInBook`, `english: {narrator, text}`...). Look-ups take the hadith number.
* Hisn chapter ids are numbers (`1`–`132`); `ch-27` still works.
* Dua books (`/duas/book-N`): `items` is a flat list (each with its `group`), `groups` lists the titles.
* `/audio/reciters` returns summaries (`name_en`, `photo_url`, `surah_count`...); tracks are at
  `/audio/reciters/{id}`.
* `/prayer/times` keeps `data.fajr` … `data.isha` and adds `iso`, `date`, `location`, `method`, `madhab`,
  `qibla`, `next`, `middle_of_the_night`, `last_third_of_the_night`.
* Tafsir entries add `book`, `surah`, `ayah`, `text` next to the v1 fields.
* Error bodies add `success: false` and `error`; `detail` is kept.
