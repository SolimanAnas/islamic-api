<div align="center">

![Islamic API — Quran, Hadith and Islamic datasets for developers](og-image.png)

# Islamic API · واجهة برمجة التطبيقات الإسلامية

**Build meaningful Islamic applications with one self-hostable REST API and reusable JSON datasets.**

Quran with translations and tafsir • Hadith • Adhkar and duas • Recitation and radio • Prayer times • Qibla • Hijri calendar

[![Tests](https://github.com/SolimanAnas/islamic-api/actions/workflows/test.yml/badge.svg)](https://github.com/SolimanAnas/islamic-api/actions/workflows/test.yml)
[![MIT code license](https://img.shields.io/badge/code-MIT-059669)](LICENSE)
[![FastAPI](https://img.shields.io/badge/FastAPI-OpenAPI-009688)](https://fastapi.tiangolo.com/)
[![JSON](https://img.shields.io/badge/data-JSON-d4a843)](data/manifest.json)

**[Developer website](https://solimananas.github.io/islamic-api/) · [Search endpoints](https://solimananas.github.io/islamic-api/docs/endpoints.html) · [OpenAPI JSON](docs/openapi.json) · [API reference](docs/ENDPOINTS.md) · [Data sources](docs/DATA.md) · [Self-host](#run-locally) · [Zad Al-Muslim](https://solimananas.github.io/Tasbee7/)**

</div>

## Why Islamic API?

A unified, read-only API built from the data used in [Zad Al-Muslim (زاد المسلم)](https://github.com/SolimanAnas/Tasbee7). Designed for Quran readers, Islamic learning tools, prayer dashboards, research and personal projects.

| Quran | Hadith | Supplications | Audio catalogs |
| :---: | :---: | :---: | :---: |
| **6,236 ayahs** | **44,054 records** | **267 Hisn adhkar** | **260 active recitations** |
| 114 surahs · 5 translations | 13 collections | 132 chapters | 46 ayah reciters · 173 stations |

**No API key required by the software.** Arabic-aware search, pagination, documented JSON responses and offline prayer-time calculation. Data and media retain their individual source terms; the MIT license covers code only.

## Get started in 60 seconds

The [developer site](https://solimananas.github.io/islamic-api/) and public [data catalog](data/) are hosted on GitHub Pages/GitHub. The configured REST host is `https://islamic-api.fly.dev` ([health](https://islamic-api.fly.dev/health), [Swagger](https://islamic-api.fly.dev/docs)). Hosted REST availability has not been verified; the following examples run on your own server.

```bash
git clone https://github.com/SolimanAnas/islamic-api.git
cd islamic-api
python -m venv .venv
# Linux/macOS
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

On Windows PowerShell, use `.venv\Scripts\Activate.ps1` instead of `source`.

Open [Swagger UI](http://127.0.0.1:8000/docs) or use the API directly. Set `APP_URL=http://127.0.0.1:8000` in your environment or a local `.env` file if you want local photo and cover URLs.

```bash
BASE=http://127.0.0.1:8000
curl "$BASE/health"
curl "$BASE/v1/quran/ayah/2/255?translation=en,ur"
curl --get "$BASE/v1/quran/search" --data-urlencode 'q=الحمد لله رب العالمين'
curl "$BASE/v1/tafsir/ayah/2/255"
curl "$BASE/v1/hadith/bukhari/sections/2"
curl "$BASE/v1/azkar/morning"
curl "$BASE/v1/prayer/times?city=Cairo"
curl "$BASE/v1/calendar/occasions?year=1448"
```

### JavaScript / TypeScript

```js
const base = "http://127.0.0.1:8000";
const response = await fetch(`${base}/v1/quran/ayah/2/255?translation=en`);
if (!response.ok) throw new Error(`HTTP ${response.status}`);
const { data } = await response.json();
console.log(data);
```

### Python

```python
import httpx

response = httpx.get(
    "http://127.0.0.1:8000/v1/prayer/times",
    params={"city": "Dubai"},
    timeout=10,
)
response.raise_for_status()
print(response.json()["data"])
```

## Explore the 12 API domains

All routes below are read-only GET endpoints. See the [complete generated endpoint reference](docs/ENDPOINTS.md) for parameters and response conventions.

| Domain | API prefix | Coverage |
|---|---|---|
| 📖 Quran | `/v1/quran` | Uthmani, QPC Hafs and plain text; 5 translations, juz, hizb, page, quarter and Arabic-aware search |
| 🕌 Mushaf | `/v1/mushaf` | 11 page-image editions, line images, fonts and ayah coordinates for highlighting |
| 📝 Tafsir | `/v1/tafsir` | Ibn Kathir, al-Qurtubi, al-Baghawi, as-Sa'di and al-Muyassar |
| 📚 Hadith | `/v1/hadith` | 13 collections, book/chapter metadata, grades and English where available, daily hadith |
| 🤲 Adhkar | `/v1/azkar` | Hisn al-Muslim, daily adhkar, ruqyah, source and virtue |
| 🌿 Duas | `/v1/duas` | Bustan ad-Du'a, 149 Quran and Sunnah duas, five dua books |
| 🎧 Audio | `/v1/audio` | 260 active full-surah, custom and juz recitation entries, 46 ayah-by-ayah reciters, 173 radio stations; legacy IDs retained |
| 🕰️ Prayer | `/v1/prayer` | 12 calculation methods, Shafi'i/Hanafi Asr, monthly calendars, next prayer, Qibla and 639 city entries (including aliases) |
| 🌙 Calendar | `/v1/calendar` | Umm al-Qura Hijri ↔ Gregorian, months, occasions and white days |
| ✍️ Mutun | `/v1/mutun` | Tuhfat al-Atfal, al-Jazariyya, al-Ajurrumiyya and children's grammar lessons |
| 📕 Books | `/v1/books` | 19 Risalat al-Haramain book entries with publisher PDF links |
| 🌱 Thabat | `/v1/thabat` | Repentance and steadfastness: Quran, Hadith and duas in Arabic and English |

Recitation entries are not counts of distinct people. Audio and radio endpoints return catalog metadata/URLs, not proof that third-party streams are online.

## Static JSON datasets

Need to build a static site, offline app or prototype without running FastAPI? Start here. Raw JSON structure differs from REST response envelopes; check each source's usage terms.

| Dataset | JSON file |
|---|---|
| Quran text | [quran.json](https://solimananas.github.io/islamic-api/data/quran/quran.json) |
| Quran structure | [structure.json](https://solimananas.github.io/islamic-api/data/quran/structure.json) |
| Hadith collection index | [index.json](https://solimananas.github.io/islamic-api/data/hadith/index.json) |
| Hisn al-Muslim | [hisn.json](https://solimananas.github.io/islamic-api/data/azkar/hisn.json) |
| Recitation catalog | [reciters.json](https://solimananas.github.io/islamic-api/data/audio/reciters.json) |
| Radio catalog | [stations.json](https://solimananas.github.io/islamic-api/data/audio/stations.json) |
| City coordinates/time zones | [cities.json](https://solimananas.github.io/islamic-api/data/prayer/cities.json) |
| Integrity & provenance | [manifest.json](data/manifest.json) |

## API conventions

- **Responses:** `{"success": true, "data": ...}`, with `meta` pagination on paginated endpoints, or structured `error` and `detail` with the matching HTTP status.
- **Arabic search:** normalizes diacritics, tatweel and letter variants; Quran search also handles Uthmani spelling. Search modes `phrase`, `all`, `any`.
- **Translations:** language codes `en, ur, tr, ku, ar` or exact edition IDs, or `all`. Follow Tanzil's translation terms.
- **Prayer times:** outputs depend on the selected method, date, time zone and local practice. Time zone estimates are identified in `location.tz_source`; actual Hijri dates may vary with local moon sighting.
- **Versioning:** software v2 retains the `/v1` routes. Existing recitation and station IDs remain valid. See [CHANGELOG](CHANGELOG.md).
- **Performance:** gzip and public caching where safe; time-dependent responses are not cached.

## Run locally

Use the quick start above or run `docker-compose up --build`. See [deployment guidance](docs/DEPLOYMENT.md). For tests:

```bash
python -m pytest
```

The prayer-time parity test compares against `data/adhan.js` from a Tasbee7 checkout (set `TASBEE7_DIR`). See [the data audit](docs/TASBEE7-AUDIT.md) and [implementation checklist](docs/IMPLEMENTATION-PLAN.md).

## Data integrity and contributions

Datasets originate in [Tasbee7](https://github.com/SolimanAnas/Tasbee7). The original import and subsequent catalog-only updates are recorded separately in [the manifest](data/manifest.json); checksums protect each tracked data file. The current sync workflow works on metadata only. It does not rewrite any database or copy new media.

Report content corrections with an exact reference, affected ID and source citation. Open API code changes with regression tests. Do not edit Quran text or translations manually.

## License and attribution

[MIT](LICENSE) applies to the software. Data, translations, recordings, portraits, and book publications retain their original authors' and publishers' terms. In particular, the [Tanzil translations](https://tanzil.net/trans/) are for non-commercial use and applications using more than three translations must link to Tanzil. See [the full sources and attribution](docs/DATA.md) before reusing the data.

<div align="center">

**Built for the Ummah · صُنع لخدمة المسلمين**

[Zad Al-Muslim](https://github.com/SolimanAnas/Tasbee7) · [Quran Data Library](https://github.com/SolimanAnas/quran-data-library) · [Report an issue](https://github.com/SolimanAnas/islamic-api/issues)

</div>
