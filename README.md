<div align="center">

# ☪ Islamic API

### Free, open Islamic data API: Quran, tafsir, hadith, adhkar, duas, audio, prayer times and the Hijri calendar

The data of the **[Zad Al-Muslim (زاد المسلم)](https://github.com/SolimanAnas/Tasbee7)** app, served as one REST API.

**[Live API](https://islamic-api.fly.dev)** · **[Interactive docs](https://islamic-api.fly.dev/docs)** · **[Endpoint reference](docs/ENDPOINTS.md)** · **[Data sources](docs/DATA.md)**

---

![Quran](https://img.shields.io/badge/Quran-6%2C236%20ayahs%20%C2%B7%205%20translations-059669?style=for-the-badge)
![Tafsir](https://img.shields.io/badge/Tafsir-5%20books-ec4899?style=for-the-badge)
![Hadith](https://img.shields.io/badge/Hadith-44%2C054%20in%2013%20collections-d4a843?style=for-the-badge)
![Adhkar](https://img.shields.io/badge/Hisn%20al--Muslim-132%20chapters%20%C2%B7%20267%20adhkar-8b5cf6?style=for-the-badge)
![Audio](https://img.shields.io/badge/Audio-263%20reciters%20%C2%B7%20173%20stations-f59e0b?style=for-the-badge)
![Prayer](https://img.shields.io/badge/Prayer%20times-offline%20%C2%B7%20639%20cities-3b82f6?style=for-the-badge)

</div>

---

## Quick start

[![Islamic API landing page with the API introduction and links to documentation and source code](docs/screenshots/api-overview.jpg)](https://solimananas.github.io/islamic-api/)

No API key, no sign-up. Every endpoint is a `GET`.

```bash
# Ayat al-Kursi with English and Urdu, and its page, juz and hizb
curl "https://islamic-api.fly.dev/v1/quran/ayah/2/255?translation=en,ur"

# Search the Quran in everyday spelling: matches the Uthmani text, with or without tashkeel
curl "https://islamic-api.fly.dev/v1/quran/search?q=الحمد لله رب العالمين"

# All five tafsir books for one ayah
curl "https://islamic-api.fly.dev/v1/tafsir/ayah/2/255"

# A chapter of Sahih al-Bukhari, and the hadith of the day
curl "https://islamic-api.fly.dev/v1/hadith/bukhari/sections/2"
curl "https://islamic-api.fly.dev/v1/hadith/daily"

# Morning adhkar with their virtue (fadl) and source
curl "https://islamic-api.fly.dev/v1/azkar/morning"

# Prayer times, computed offline, for a city name in Arabic or English, or for coordinates
curl "https://islamic-api.fly.dev/v1/prayer/times?city=Cairo"
curl "https://islamic-api.fly.dev/v1/prayer/times?lat=51.5&lon=-0.12&method=MWL&madhab=hanafi"

# When does Ramadan 1448 begin?
curl "https://islamic-api.fly.dev/v1/calendar/occasions?year=1448"
```

---

## What's inside

| Domain | Prefix | Highlights |
|---|---|---|
| 📖 **Quran** | `/v1/quran` | 6,236 ayahs in Uthmani, QPC Hafs and plain text. Every ayah carries its page, juz, hizb, quarter, manzil and sajdah. 5 translations (Saheeh International, Diyanet, Junagarhi, Burhan Muhammad-Amin, al-Muyassar). Juz / hizb / quarter / page / manzil endpoints. Search that ignores diacritics and Uthmani spelling. 47 curated popular ayat. |
| 🕋 **Mushaf** | `/v1/mushaf` | 11 page-image editions (6 from quran-data-library, 5 shipped by Zad Al-Muslim), line images, per-page fonts, and ayah rectangles (word-level, and per line) for tap-to-select and highlighting. |
| 📝 **Tafsir** | `/v1/tafsir` | Ibn Kathir, al-Qurtubi, al-Baghawi, as-Sa'di and at-Tafsir al-Muyassar: by ayah, by surah, all books for one ayah, and diacritics-insensitive search. |
| 📚 **Hadith** | `/v1/hadith` | 13 collections, 44,054 hadith in one record shape. Books and chapters with Arabic and English names, grades for the Sunan, English for 7 collections, the structured matn of an-Nawawi's Forty and the Forty Qudsi (with audio), and a hadith of the day. |
| 🏰 **Adhkar** | `/v1/azkar` | Morning (31), evening (30), sleep (13), after prayer (13) and ruqyah (34), with source and virtue. The complete Hisn al-Muslim: 132 chapters, 267 adhkar, with English, transliteration, audio, grading and full references, in 11 categories. |
| 🤲 **Duas** | `/v1/duas` | Bustan ad-Du'a: the virtues and etiquette of dua and 149 duas from the Quran and Sunnah, each with its source; plus the five dua books. |
| 🎙️ **Audio** | `/v1/audio` | 263 reciters with every track URL and photo, 46 ayah-by-ayah reciters (everyayah.com), and 173 live Quran radio streams with fallback URLs. |
| 🕌 **Prayer** | `/v1/prayer` | Prayer times computed offline with the app's own Adhan algorithm (12 methods, Shafi'i/Hanafi Asr, high-latitude and polar rules, minute adjustments), monthly calendars, next prayer, the middle and last third of the night, qibla, and 639 cities with time zones. |
| 🌙 **Calendar** | `/v1/calendar` | Umm al-Qura Hijri ⇄ Gregorian conversion (1343–1500 AH), Hijri months, the year's occasions (Ramadan, the Eids, Arafah, Ashura...) and the white days. |
| ✍️ **Mutun** | `/v1/mutun` | Tuhfat al-Atfal (61 abyat, timed audio by 15 reciters), al-Muqaddima al-Jazariyya (109 abyat), al-Ajurrumiyya (95 passages), each with a simple explanation, and 51 grammar lessons for children. |
| 📕 **Books** | `/v1/books` | 19 PDF books from Risalat al-Haramain, with covers and direct PDF links. |
| 🌱 **Thabat** | `/v1/thabat` | Repentance and steadfastness: ayat, hadith and duas, in Arabic and English. |

The full list of endpoints and parameters is in **[docs/ENDPOINTS.md](docs/ENDPOINTS.md)** and in the
[interactive docs](https://islamic-api.fly.dev/docs).

---

## Conventions

* **Envelope.** Successful responses are `{"success": true, "data": ...}`, with `meta`
  (`page`, `per_page`, `total`, `total_pages`) on paginated lists. Errors are
  `{"success": false, "error": {"status", "message", "path"}, "detail": ...}` with the matching
  HTTP status.
* **Search.** `q` is matched after folding diacritics, tatweel, alef / yaa / taa marbuta variants and
  punctuation. Quran search also folds Uthmani spelling (العالمين finds ٱلْعَٰلَمِينَ). `mode=phrase`
  (default), `all` (every word, any order) or `any`.
* **Translations.** `translation=` takes ids (`en.sahih`) or language codes (`en`, `ur`, `tr`, `ku`,
  `ar`), comma-separated, or `all`.
* **Prayer times** are local times (`HH:MM`) in the location's time zone, with ISO 8601 timestamps in
  `iso`. The zone comes from `tz=`, else the city, else the nearest known city within 150 km, else
  an estimate from the longitude (flagged in `location.tz_source`).
* **Caching.** Responses carry `Cache-Control: public, max-age=86400`, except time-dependent ones
  (`/prayer/times`, `/prayer/next`, `/calendar/today`, random and daily endpoints). Responses over
  1 KB are gzip-compressed.
* **Versioning.** v2 keeps the `/v1` paths. Changed response shapes are listed in
  [CHANGELOG.md](CHANGELOG.md).

---

## Keeping the data in sync with Zad Al-Muslim

Every dataset in `data/` (and the reciter photos and book covers in `static/`) is generated from a
checkout of the Zad Al-Muslim app by one script:

```bash
git clone https://github.com/SolimanAnas/Tasbee7.git ../Tasbee7
python scripts/sync_from_tasbee7.py ../Tasbee7
python -m pytest
```

The script copies the app's JSON files byte for byte where no change is needed, converts the data
that lives in JavaScript (structure, names, reciters, radio, cities, popular ayat, thabat) by
evaluating it in a sandboxed Node.js `vm`, rewrites relative media paths to absolute URLs, enriches
Hisn al-Muslim with its references and categories, attaches a time zone to every city, and records
the source commit and a SHA-256 of every file in `data/manifest.json`. The tests check the files
against that manifest. The **Sync data from Zad Al-Muslim** GitHub workflow runs the same script
and opens a pull request when anything changed.

---

## Run locally

```bash
git clone https://github.com/SolimanAnas/islamic-api.git
cd islamic-api
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open <http://localhost:8000/docs>. With Docker: `docker-compose up --build`.

Run the tests with `python -m pytest`. The prayer-time parity test also runs the app's `adhan.js`
under Node.js when a Tasbee7 checkout is next to this repository (or at `TASBEE7_DIR`) and checks
that both give the same minutes.

## Deployment

Fly.io (`fly deploy`, using `fly.toml`) — see [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md). The API
holds all data in memory: about 160 MB after start-up and about 300 MB with every search index
built, so the 512 MB VM is enough.

## Project structure

```
islamic-api/
├── app/
│   ├── main.py              # FastAPI app, middleware, error handlers, /v1 index
│   ├── config.py            # Settings (APP_URL, CORS, cache)
│   ├── routers/             # quran, mushaf, tafsir, hadith, azkar, duas, audio,
│   │                        # prayer, calendar, texts (mutun, books, thabat)
│   ├── services/
│   │   ├── data_loader.py   # loads data/ into memory, ayah positions, hadith records
│   │   ├── adhan.py         # prayer times: port of the app's Adhan algorithm
│   │   ├── calendar.py      # Umm al-Qura Hijri calendar and occasions
│   │   ├── quran.py         # ayah formatting and translations
│   │   ├── quran_images.py  # mushaf editions, coordinates, ayah rectangles
│   │   └── blocks.py        # the app's "book" block format -> plain items
│   └── utils/               # Arabic normalisation, pagination
├── data/                    # generated by scripts/sync_from_tasbee7.py
├── static/                  # reciter photos and book covers
├── scripts/                 # sync_from_tasbee7.py, city_names_en.py, Minshawi release script
├── tests/                   # 257 pytest tests
├── docs/                    # ENDPOINTS.md, DATA.md, DEPLOYMENT.md
├── Al-Minshawy-new/         # track list of the Minshawi release assets
└── index.html               # landing page (GitHub Pages)
```

## Contributing

Data corrections belong in [Zad Al-Muslim](https://github.com/SolimanAnas/Tasbee7): fix them there
and re-run the sync. Code changes: open a pull request with tests (`python -m pytest`).

## License and attribution

The code is MIT-licensed ([LICENSE](LICENSE)). The data keeps the terms of its sources, listed in
[docs/DATA.md](docs/DATA.md). In particular the Quran translations come from the
[Tanzil Project](https://tanzil.net/trans/), whose terms allow non-commercial use and ask
applications that use more than three translations to link to <https://tanzil.net/trans/>.

<div align="center">

**Built for the Ummah**

</div>
