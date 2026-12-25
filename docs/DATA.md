# Data sources and attribution

The existing files in `data/` and `static/` originated in the **Zad Al-Muslim** app
([SolimanAnas/Tasbee7](https://github.com/SolimanAnas/Tasbee7)) by
`scripts/sync_from_tasbee7.py`. `data/manifest.json` records the Tasbee7 commit, the sync time and a
SHA-256 of every file, and `/v1` reports the original import plus the separate catalog-only sync provenance.
The current sync command updates audio and book metadata only; other datasets and DB files are untouched.
The table below describes the historical import and transformations. Source corrections are reported upstream
and reviewed before syncing.

| API file | Tasbee7 source | How it is synced |
|---|---|---|
| `quran/quran.json` | `data/quran.json` | copied byte for byte |
| `quran/quran-qpc.json` | `data/quran-qpc.json` | copied |
| `quran/structure.json` | `js/quran-structure.js`, `data/quran-pages.json`, `js/surah-map.js`, `js/i18n/names.js` | evaluated with Node.js, merged |
| `quran/translations/*.json` | `data/translations/*.json` | copied |
| `quran/popular-ayat.json` | `js/popular-ayat.js` | evaluated |
| `quran/coordinates/ayah-word-rects.sqlite` | `db/quranpages.sqlite` | copied |
| `quran/coordinates/medina2-ayah-rects.json` | `json/medina2_coords.json` | copied |
| `tafsir/*.db` | `db/tafsir-*.db` | copied |
| `hadith/*.json`, `hadith/index.json`, `hadith/selected.json`, `hadith/matn/*` | `assets/hadith/*` | copied |
| `azkar/azkar.json`, `azkar/salah.json` | `assets/azkar.json`, `assets/salah.json` | copied |
| `azkar/sleeping.json`, `azkar/audio.json` | `assets/sleeping-zikr.json`, `pages/azkar.html` | audio paths made absolute |
| `azkar/hisn.json` | `assets/hisn_complete.json` + `assets/hisn-matn.json` | merged: references, grading, categories |
| `azkar/hisn-matn.json` | `assets/hisn-matn.json`, `pages/hisn.html`, `js/i18n/en.js` | category labels added |
| `duas/duaa-0[1-5].json` | `assets/duaa-0[1-5].json` | copied |
| `duas/duaa-book.json` | `assets/duaa-book.json`, `pages/duaa.html` | category labels added |
| `audio/reciters.json` | `json/audio-*.json`, `js/i18n/names.js`, `images/reciters/` | English names filled in, photos copied to `static/reciters/` |
| `audio/ayah-reciters.json` | `js/reciters.js` | evaluated |
| `audio/stations.json` | `js/radio-stations.js`, `js/i18n/names.js` | evaluated, English names added |
| `prayer/cities.json` | `data/cities.js` | evaluated; country and IANA time zone added per city, English names from `scripts/city_names_en.py` |
| `mutun/**` | `data/tajweed/*.json`, `data/nahw/*.json` | copied |
| `books/risala.json` | `data/books/risala.json`, `images/books/` | covers copied to `static/books/` |
| `thabat/thabat.json` | `js/thabat-content.js` | evaluated |

---

## Quran

* **Text** — Uthmani script, Hafs 'an 'Asim, 6,236 ayahs, from the [Tanzil Project](https://tanzil.net)
  Uthmani text (identical to the `quran-uthmani` edition of [alquran.cloud](https://alquran.cloud)).
  Tasbee7 checks the file's SHA-256 in CI. `text_clean` is derived for search only.
  The file prefixes ayah 1 of surahs 2–114 (except 9) with the basmala; the API splits it off, so
  ayah 1 holds only the ayah, and marks the surah with `"bismillah": true`.
* **QPC Hafs** (`text_qpc`) — the King Fahd Complex "QPC Hafs" encoding as served by the
  [Quran.com](https://quran.com) API, verified letter for letter against the Uthmani text. Render it
  with the KFGQPC Hafs font.
* **Structure** — the start of every page (Madinah mushaf, 604 pages), juz and hizb quarter, from
  `api.alquran.cloud/v1/meta`; manzils and the 15 sajdahs from Tanzil's quran-data metadata.
* **Translations** — from [Tanzil](https://tanzil.net/trans/), as published: Saheeh International
  (`en.sahih`), Diyanet İşleri (`tr.diyanet`), Muhammad Junagarhi (`ur.junagarhi`), Burhan
  Muhammad-Amin (`ku.asan`; its text has no translation of 108:3) and at-Tafsir al-Muyassar
  (`ar.muyassar`, King Fahd Quran Complex). **Tanzil's terms:** non-commercial use only, and
  applications using more than three translations link back to <https://tanzil.net/trans/>. Keep
  that link if you build on this API.
* **Mushaf images** — the six `quran-data-library` editions
  ([SolimanAnas/quran-data-library](https://github.com/SolimanAnas/quran-data-library)) and the five
  editions shipped by Zad Al-Muslim on its GitHub Pages. Ayah rectangles: the word-level set
  (`ayah-word-rects.sqlite`, 88,246 words, 1024×1636 frame) and the ayah-segment set
  (`medina2-ayah-rects.json`, 415×650 frame) the app uses for highlighting.

## Tafsir

Ibn Kathir (تفسير القرآن العظيم), al-Qurtubi (الجامع لأحكام القرآن), al-Baghawi (معالم التنزيل) and
as-Sa'di (تيسير الكريم الرحمن), one row per ayah (al-Qurtubi has 6,234 rows); at-Tafsir al-Muyassar
from the Tanzil translation above. Ibn Kathir's text contains light HTML markup (`<span>`, `<br>`).

## Hadith

| Collection | Hadith | Books / chapters | Arabic | English | Grades |
|---|---:|---:|:-:|:-:|:-:|
| Sahih al-Bukhari | 7,580 | 98 | ✓ | | |
| Sahih Muslim | 7,360 | 57 | ✓ | | |
| Sunan Abi Dawud | 5,272 | 43 | ✓ | | ✓ |
| Jami' at-Tirmidhi | 3,924 | 49 | ✓ | | ✓ |
| Sunan an-Nasa'i | 5,679 | 51 | ✓ | | ✓ |
| Sunan Ibn Majah | 4,338 | 38 | ✓ | | ✓ |
| Mishkat al-Masabih | 4,428 | 25 | ✓ | ✓ | |
| Riyad as-Salihin | 1,896 | 20 | ✓ | ✓ | |
| Bulugh al-Maram | 1,767 | 16 | ✓ | ✓ | |
| Al-Adab al-Mufrad | 1,326 | 57 | ✓ | ✓ | |
| Ash-Shama'il al-Muhammadiyyah | 402 | 57 | ✓ | ✓ | |
| Forty Hadith Qudsi | 40 | 1 | ✓ | ✓ | |
| An-Nawawi's Forty | 42 | 1 | ✓ | ✓ | |

The six books come in the [sunnah.com](https://sunnah.com) / fawazahmed0 hadith-api layout (numbered
books, Arabic text, gradings for the Sunan); the other seven in the AhmedBaset hadith-json layout
(chapters, Arabic and English). Records with no text are left out. Tasbee7 repaired 75 hadith in six
collections whose text had 152 broken UTF-8 characters (U+FFFD) in the copies v1 of this API served. An-Nawawi's Forty and the Forty
Qudsi also come as a structured matn (with the audio of Abu Malik as-Salafi for an-Nawawi's Forty,
archive.org).

## Adhkar and duas

* **Hisn al-Muslim** (حصن المسلم) by Sa'id ibn Wahf al-Qahtani: 132 chapters, 267 adhkar, Arabic,
  English, transliteration and the official recordings from [hisnmuslim.com](https://www.hisnmuslim.com);
  the full references (takhrij) and grading summaries from the app's edition of the book.
* **Morning, evening, after prayer, sleep, ruqyah** — the app's verified lists with source and virtue
  (fadl); session recordings hosted with the app.
* **Bustan ad-Du'a** (بستان الدعاء) and the five dua books — the app's collections; each dua's source as
  given by the author.
* **Thabat** — ayat quoted verbatim from the Quran text above, hadith and duas with their sources.

## Audio

* **Reciters** — 260 active recitation entries (not distinct people); legacy IDs 220, 92, 245 remain available via direct lookup. Full-surah recordings from [mp3quran.net](https://mp3quran.net),
  [way2quran.com](https://way2quran.com), archive.org and this repository's own release
  (Muhammad Siddiq al-Minshawi, the new murattal); the recitations remain the work of their reciters.
  Photos from way2quran.com, square, ≤ 320 px; the pictures remain the property of their owners.
* **Ayah by ayah** — [everyayah.com](https://everyayah.com) folders.
* **Radio** — 173 station metadata records; stable IDs, updated Cairo metadata and Makkah listed first. Provider URL reachability is not verified in this release.

## Prayer times, qibla, calendar

* Prayer times are computed in the API with a Python port of [Adhan](https://github.com/batoulapps/adhan-js)
  (MIT), the library the app runs; `tests/test_adhan_parity.py` checks the port against the app's
  `data/adhan.js`. Qibla uses the same library's formula (Kaaba at 21.4225241, 39.8261818).
* Cities: 639 entries (552 Arabic names, 87 English aliases) with coordinates from the app. Country
  and IANA time zone were assigned by the sync script from the app's country sections.
* The Hijri calendar uses the Umm al-Qura tables of [hijridate](https://github.com/dralshehri/hijridate)
  (1343–1500 AH). Occasions are computed from those dates; actual dates follow local moon sighting.

## Mutun and books

* **تحفة الأطفال** (al-Jamzuri) — text from al-Maktaba al-Shamela, book 9632, with Sheikh Ali Muhammad
  ad-Dabba's notes; per-bayt timed recordings from «مكتبة قرآني» (archive.org).
* **المقدمة الجزرية** (Ibn al-Jazari) — text from the qiraat-api repository, matching the Shamela critical
  edition (book 581); recordings from «مكتبة قرآني».
* **المقدمة الآجرومية** (Ibn Ajurrum) — text from Shamela book 11371 (Dar as-Sumay'i), vowelled and checked.
* The simple explanations were written for the app from the classical commentaries and are marked for
  review with a qualified teacher.
* **رسالة الحرمين** — 19 PDF books of the Presidency of Religious Affairs at the two Holy Mosques
  ([risala.prh.gov.sa](https://risala.prh.gov.sa)); titles, authors and summaries as published there,
  PDFs linked from the publisher, small cover copies served with the source credited. SHA-256 values are supplied by the Tasbee7 source catalog; this update did not download PDFs or add mirror URLs.

## Suggested attribution

> Islamic data from [Islamic API](https://github.com/SolimanAnas/islamic-api), built on the
> [Zad Al-Muslim](https://github.com/SolimanAnas/Tasbee7) app. Quran translations:
> [Tanzil](https://tanzil.net/trans/).
