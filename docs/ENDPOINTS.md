# Endpoint reference

Generated from the OpenAPI schema by `scripts/gen_endpoints_md.py`; the interactive version is available at `http://127.0.0.1:8000/docs` when self-hosting.
The configured hosted endpoint is <https://islamic-api.fly.dev/docs>; availability may vary. Each endpoint below is a
`GET` and needs no key.

Successful responses: `{"success": true, "data": ..., "meta": {...}}` (`meta` on paginated lists:
`page`, `per_page`, `total`, `total_pages`). Errors: `{"success": false, "error": {"status", "message",
"path"}, "detail": ...}` with the HTTP status (400 bad parameter, 404 not found, 422 invalid type).

## Contents

- [Quran](#quran) (17)
- [Mushaf](#mushaf) (9)
- [Tafsir](#tafsir) (5)
- [Hadith](#hadith) (11)
- [Adhkar](#adhkar) (12)
- [Duas](#duas) (5)
- [Audio](#audio) (9)
- [Prayer](#prayer) (7)
- [Calendar](#calendar) (7)
- [Mutun](#mutun) (4)
- [Books](#books) (3)
- [Thabat](#thabat) (2)
- [Meta](#meta) (2)

## Quran

Text (Uthmani, QPC Hafs, plain), translations, structure, search.

### `GET /v1/quran/surahs`

List all 114 surahs with metadata.

Query parameters:

- `revelation_type` · string · one of `meccan`, `medinan`

### `GET /v1/quran/surah/{surah_id}`

Get a surah with its ayahs.

Query parameters:

- `translation` · string — Comma-separated translation ids or language codes (en, ur, tr, ku, ar = Tafsir al-Muyassar), or 'all'
- `from` · integer · 1.. — First ayah (inclusive)
- `to` · integer · 1.. — Last ayah (inclusive)

### `GET /v1/quran/ayah/{number}`

Get an ayah by its number in the mushaf (1-6236).

Query parameters:

- `translation` · string — Comma-separated translation ids or language codes (en, ur, tr, ku, ar = Tafsir al-Muyassar), or 'all'

### `GET /v1/quran/ayah/{surah_id}/{ayah_id}`

Get a single ayah.

Query parameters:

- `translation` · string — Comma-separated translation ids or language codes (en, ur, tr, ku, ar = Tafsir al-Muyassar), or 'all'

### `GET /v1/quran/juz/{juz_id}`

Get the ayahs of a juz (1-30).

Query parameters:

- `translation` · string — Comma-separated translation ids or language codes (en, ur, tr, ku, ar = Tafsir al-Muyassar), or 'all'

### `GET /v1/quran/hizb/{hizb_id}`

Get the ayahs of a hizb (1-60).

Query parameters:

- `translation` · string — Comma-separated translation ids or language codes (en, ur, tr, ku, ar = Tafsir al-Muyassar), or 'all'

### `GET /v1/quran/hizb-quarter/{quarter_id}`

Get the ayahs of a hizb quarter / rub' (1-240).

Query parameters:

- `translation` · string — Comma-separated translation ids or language codes (en, ur, tr, ku, ar = Tafsir al-Muyassar), or 'all'

### `GET /v1/quran/page/{page_number}`

Get the ayahs on a Madinah mushaf page (1-604).

Query parameters:

- `translation` · string — Comma-separated translation ids or language codes (en, ur, tr, ku, ar = Tafsir al-Muyassar), or 'all'

### `GET /v1/quran/manzil/{manzil_id}`

Get the ayahs of a manzil (1-7).

Query parameters:

- `translation` · string — Comma-separated translation ids or language codes (en, ur, tr, ku, ar = Tafsir al-Muyassar), or 'all'

### `GET /v1/quran/structure`

Where every juz, hizb, quarter, page and manzil starts.

### `GET /v1/quran/sajdas`

The 15 ayahs of prostration (sajdat at-tilawah).

Query parameters:

- `translation` · string — Comma-separated translation ids or language codes (en, ur, tr, ku, ar = Tafsir al-Muyassar), or 'all'

### `GET /v1/quran/random`

A random ayah.

Query parameters:

- `translation` · string — Comma-separated translation ids or language codes (en, ur, tr, ku, ar = Tafsir al-Muyassar), or 'all'
- `surah` · integer · 1..114

### `GET /v1/quran/popular`

Curated well-known ayat (Ayat al-Kursi, closing ayat, duas...).

Query parameters:

- `category` · string — famous | surahs | duas | comfort
- `translation` · string — Comma-separated translation ids or language codes (en, ur, tr, ku, ar = Tafsir al-Muyassar), or 'all'
- `include_text` · boolean · default `True` — Include the ayahs' text

### `GET /v1/quran/search`

Search the Quran (Arabic, diacritics-insensitive) or a translation.

Query parameters:

- `q` · string · **required** — Search text. Arabic matches with or without tashkeel.
- `mode` · string · default `phrase` · one of `phrase`, `all`, `any` — phrase, all words, or any word
- `translation` · string — Search inside this translation instead of the Arabic (e.g. en, ur, tr)
- `surah` · integer · 1..114
- `juz` · integer · 1..30
- `lang` · string — Deprecated: use `translation`
- `page` · integer · default `1` · 1..
- `per_page` · integer · default `20` · 1..100

### `GET /v1/quran/translations`

List available translations.

### `GET /v1/quran/translations/{translation_id}/{surah_id}`

A surah in one translation.

### `GET /v1/quran/translations/{translation_id}/{surah_id}/{ayah_id}`

One ayah in one translation.

## Mushaf

Page images of 11 mushaf editions, line images, fonts, ayah rectangles.

### `GET /v1/mushaf/versions`

List Versions.

### `GET /v1/mushaf/page/{page}/lines`

Get Page Lines.

### `GET /v1/mushaf/page/{page}/line/{line}`

Get Line.

### `GET /v1/mushaf/page/{page}/ayah-rects`

Get Page Ayah Rects.

Query parameters:

- `source` · string · default `words` · one of `words`, `medina2` — words (1024x1636 frame) or medina2 (415x650)
- `words` · boolean · default `False` — Include each word's box (source=words only)

### `GET /v1/mushaf/font/{page}`

Get Font.

### `GET /v1/mushaf/ayah-location/{surah}/{ayah}`

Get Ayah Location.

### `GET /v1/mushaf/{version}/pages`

List Page Urls.

### `GET /v1/mushaf/{version}/page/{page}`

Get Page.

### `GET /v1/mushaf/{version}/page/{page}/ayah-rects`

Get Version Ayah Rects.

Query parameters:

- `words` · boolean · default `False`

## Tafsir

Ibn Kathir, al-Qurtubi, al-Baghawi, as-Sa'di and al-Muyassar.

### `GET /v1/tafsir/books`

List available tafsir books.

### `GET /v1/tafsir/ayah/{surah}/{ayah}`

Every tafsir of one ayah.

Query parameters:

- `books` · string — Comma-separated book ids (default: all)

### `GET /v1/tafsir/{book}/search`

Search within a tafsir book (diacritics-insensitive).

Query parameters:

- `q` · string · **required** — Search query
- `mode` · string · default `phrase` · one of `phrase`, `all`, `any`
- `surah` · integer · 1..114
- `page` · integer · default `1` · 1..
- `per_page` · integer · default `20` · 1..100

### `GET /v1/tafsir/{book}/{surah}/{ayah}`

Get tafsir for a specific ayah.

### `GET /v1/tafsir/{book}/{surah}`

Get tafsir for a surah.

## Hadith

13 collections with sections, grades, English, daily hadith.

### `GET /v1/hadith/collections`

List all hadith collections.

### `GET /v1/hadith/search`

Search hadith (Arabic diacritics-insensitive, or English).

Query parameters:

- `q` · string · **required** — Search query
- `collection` · string — Limit to one collection id
- `lang` · string · one of `ar`, `en` — ar or en; detected from the query when omitted
- `mode` · string · default `phrase` · one of `phrase`, `all`, `any`
- `page` · integer · default `1` · 1..
- `per_page` · integer · default `20` · 1..100

### `GET /v1/hadith/random`

A random hadith from any (or one) collection.

Query parameters:

- `collection` · string

### `GET /v1/hadith/random/{collection}`

A random hadith from a collection.

### `GET /v1/hadith/daily`

Hadith of the day (same hadith for everyone on a given date).

Query parameters:

- `date` · string — YYYY-MM-DD, default today (UTC)

### `GET /v1/hadith/selected`

The curated hadith list used by the app's hadith card.

### `GET /v1/hadith/{collection}/sections`

List the books/chapters of a collection.

### `GET /v1/hadith/{collection}/sections/{section_id}`

Hadith in one book/chapter.

Query parameters:

- `page` · integer · default `1` · 1..
- `per_page` · integer · default `50` · 1..200

### `GET /v1/hadith/{collection}/matn`

Structured matn with audio (nawawi40, qudsi40).

### `GET /v1/hadith/{collection}/{hadith_number}`

Get one hadith by its number.

### `GET /v1/hadith/{collection}`

Get a collection (paginated hadith).

Query parameters:

- `section` · integer — Only hadith of this section
- `page` · integer · default `1` · 1..
- `per_page` · integer · default `20` · 1..100

## Adhkar

Morning, evening, sleep, after-prayer, ruqyah and Hisn al-Muslim.

### `GET /v1/azkar/sections`

The adhkar sections and how many adhkar each has.

### `GET /v1/azkar/morning`

Morning adhkar (أذكار الصباح) with virtue and source.

### `GET /v1/azkar/evening`

Evening adhkar (أذكار المساء) with virtue and source.

### `GET /v1/azkar/sleeping`

Adhkar before sleeping (أذكار النوم).

### `GET /v1/azkar/post-salah`

Adhkar after the prayer (أذكار بعد الصلاة).

### `GET /v1/azkar/ruqyah`

Ruqyah (الرقية الشرعية) from the Quran and Sunnah.

### `GET /v1/azkar/random`

A random dhikr.

Query parameters:

- `section` · string — morning, evening, sleeping, post-salah or ruqyah

### `GET /v1/azkar/hisn/categories`

Hisn al-Muslim chapter categories.

### `GET /v1/azkar/hisn/chapters`

List all 132 Hisn al-Muslim chapters.

Query parameters:

- `category` · string — Filter by category id

### `GET /v1/azkar/hisn/matn`

Hisn al-Muslim as a book: every chapter with its full text and references.

Query parameters:

- `category` · string

### `GET /v1/azkar/hisn/{chapter_id}`

Get a Hisn al-Muslim chapter with its adhkar.

### `GET /v1/azkar/search`

Search all adhkar and Hisn al-Muslim (Arabic or English).

Query parameters:

- `q` · string · **required** — Search query
- `mode` · string · default `phrase` · one of `phrase`, `all`, `any`
- `lang` · string — Ignored: Arabic and English are both searched
- `page` · integer · default `1` · 1..
- `per_page` · integer · default `20` · 1..100

## Duas

Bustan ad-Du'a and the dua books.

### `GET /v1/duas/books`

List the dua books.

### `GET /v1/duas/bustan`

Bustan ad-Du'a: virtues and etiquette of dua, and duas from the Quran and Sunnah.

Query parameters:

- `category` · string — intro, quran or sunnah
- `raw` · boolean · default `False` — Return the original block structure

### `GET /v1/duas/bustan/{chapter}`

One chapter of Bustan ad-Du'a.

### `GET /v1/duas/search`

Search all duas (Arabic, diacritics-insensitive).

Query parameters:

- `q` · string · **required** — Search query
- `mode` · string · default `phrase` · one of `phrase`, `all`, `any`
- `page` · integer · default `1` · 1..
- `per_page` · integer · default `20` · 1..100

### `GET /v1/duas/{book_id}`

Get a dua book.

## Audio

260 active recitation entries, ayah-by-ayah audio and 173 radio stations.

### `GET /v1/audio/reciters`

List Quran reciters (full-surah and custom recordings).

Query parameters:

- `q` · string — Filter by name (Arabic or English)
- `type` · string · one of `surah`, `custom`, `juz` — surah, custom or juz
- `complete` · boolean — true: only reciters with all 114 surahs

### `GET /v1/audio/reciters/{reciter_id}`

A reciter with every track URL.

### `GET /v1/audio/reciters/{reciter_id}/surah/{surah}`

The MP3 URL of one surah by a reciter.

### `GET /v1/audio/ayah-reciters`

Reciters with ayah-by-ayah audio (everyayah.com).

Query parameters:

- `style` · string — murattal, mujawwad, muallim or warsh

### `GET /v1/audio/ayah/{reciter_id}/{surah}/{ayah}`

The MP3 URL of a single ayah.

### `GET /v1/audio/ayah/{reciter_id}/{surah}`

Ayah-by-ayah MP3 URLs for a whole surah.

### `GET /v1/audio/stations`

Quran radio stations (live streams, with fallback URLs).

Query parameters:

- `q` · string — Filter by name (Arabic or English)
- `page` · integer · default `1` · 1..
- `per_page` · integer · default `50` · 1..200

### `GET /v1/audio/stations/random`

A random radio station.

### `GET /v1/audio/stations/{station_id}`

One radio station.

## Prayer

Offline prayer times (the app's Adhan algorithm), qibla, cities.

### `GET /v1/prayer/times`

Prayer times for a city or coordinates (computed offline).

Query parameters:

- `city` · string — City name in Arabic or English (see /v1/prayer/cities)
- `lat` · number — Latitude
- `lon` · number — Longitude
- `date` · string — YYYY-MM-DD (default: today at the location)
- `tz` · string — IANA time zone, e.g. Europe/London (default: the city's zone)
- `method` · string · default `auto` — Calculation method id (see /v1/prayer/methods) or 'auto' for the country's usual one
- `madhab` · string · default `auto` · one of `auto`, `shafi`, `hanafi` — Asr: shafi (standard) or hanafi
- `high_latitude_rule` · string · one of `middleofthenight`, `seventhofthenight`, `twilightangle` — Default: seventhofthenight above 48 degrees latitude, else middleofthenight
- `polar` · string · one of `Unresolved`, `AqrabBalad`, `AqrabYaum` — Polar circle resolution
- `adjustments` · string — Minute offsets, e.g. fajr:2,isha:-3
- `fajr_angle` · number · 0..30
- `isha_angle` · number · 0..30
- `isha_interval` · integer · 0..180 — Minutes after maghrib (replaces the isha angle)
- `hijri_adjust` · integer · default `0` · -2..2 — Shift the Hijri date for local moon sighting

### `GET /v1/prayer/calendar`

Prayer times for every day of a month.

Query parameters:

- `city` · string — City name in Arabic or English (see /v1/prayer/cities)
- `lat` · number — Latitude
- `lon` · number — Longitude
- `year` · integer · 1925..2076
- `month` · integer · 1..12
- `tz` · string — IANA time zone, e.g. Europe/London (default: the city's zone)
- `method` · string · default `auto` — Calculation method id (see /v1/prayer/methods) or 'auto' for the country's usual one
- `madhab` · string · default `auto` · one of `auto`, `shafi`, `hanafi` — Asr: shafi (standard) or hanafi
- `high_latitude_rule` · string · one of `middleofthenight`, `seventhofthenight`, `twilightangle` — Default: seventhofthenight above 48 degrees latitude, else middleofthenight
- `polar` · string · one of `Unresolved`, `AqrabBalad`, `AqrabYaum` — Polar circle resolution
- `adjustments` · string — Minute offsets, e.g. fajr:2,isha:-3
- `fajr_angle` · number · 0..30
- `isha_angle` · number · 0..30
- `isha_interval` · integer · 0..180 — Minutes after maghrib (replaces the isha angle)
- `hijri_adjust` · integer · default `0` · -2..2

### `GET /v1/prayer/next`

The next prayer from now at a location.

Query parameters:

- `city` · string — City name in Arabic or English (see /v1/prayer/cities)
- `lat` · number — Latitude
- `lon` · number — Longitude
- `tz` · string — IANA time zone, e.g. Europe/London (default: the city's zone)
- `method` · string · default `auto` — Calculation method id (see /v1/prayer/methods) or 'auto' for the country's usual one
- `madhab` · string · default `auto` · one of `auto`, `shafi`, `hanafi` — Asr: shafi (standard) or hanafi

### `GET /v1/prayer/qibla`

Qibla direction and distance to the Kaaba.

Query parameters:

- `city` · string — City name in Arabic or English (see /v1/prayer/cities)
- `lat` · number — Latitude
- `lon` · number — Longitude

### `GET /v1/prayer/methods`

Calculation methods.

### `GET /v1/prayer/cities`

List cities (Arabic and English names) with coordinates and time zones.

Query parameters:

- `q` · string — Search city name
- `country` · string — Country name or ISO code, e.g. EG or Egypt

### `GET /v1/prayer/countries`

Countries covered by the city list.

## Calendar

Hijri (Umm al-Qura) conversion and Islamic occasions.

### `GET /v1/calendar/today`

Today's Hijri and Gregorian date.

Query parameters:

- `tz` · string — IANA time zone (default UTC); the date changes at local midnight
- `adjust` · integer · default `0` · -2..2 — Shift by whole days for local moon sighting

### `GET /v1/calendar/to-hijri`

Convert a Gregorian date to Hijri (Umm al-Qura).

Query parameters:

- `date` · string · **required** — YYYY-MM-DD
- `adjust` · integer · default `0` · -2..2

### `GET /v1/calendar/to-gregorian`

Convert a Hijri date to Gregorian (Umm al-Qura).

Query parameters:

- `year` · integer · **required** · 1343..1500
- `month` · integer · **required** · 1..12
- `day` · integer · **required** · 1..30

### `GET /v1/calendar/month`

Every day of a Hijri month with its Gregorian date.

Query parameters:

- `year` · integer · 1343..1500 — Hijri year (default: current)
- `month` · integer · 1..12 — Hijri month (default: current)

### `GET /v1/calendar/occasions`

Islamic occasions of a Hijri year (Ramadan, Eids, Arafah, Ashura...).

Query parameters:

- `year` · integer · 1343..1500 — Hijri year (default: current)

### `GET /v1/calendar/white-days`

Ayyam al-Bid (13, 14, 15) of every month of a Hijri year.

Query parameters:

- `year` · integer · 1343..1500

### `GET /v1/calendar/range`

Dates the converter supports.

## Mutun

Tajweed and nahw texts with explanation and timed audio.

### `GET /v1/mutun`

Tajweed and Arabic grammar texts (Tuhfat al-Atfal, al-Jazariyya, al-Ajurrumiyya...).

### `GET /v1/mutun/nahw-kids`

Arabic grammar lessons for children, in levels.

Query parameters:

- `level` · string — Level id, e.g. l1

### `GET /v1/mutun/{matn_id}`

A whole matn: text, simplified explanation (sharh) and audio.

Query parameters:

- `chapter` · integer · 1.. — Only this chapter (1-based)

### `GET /v1/mutun/{matn_id}/{number}`

One line (bayt) or passage, with its explanation and audio timing.

## Books

PDF library.

### `GET /v1/books`

PDF libraries (titles, authors, descriptions, direct PDF links).

### `GET /v1/books/{library_id}`

Books of a library.

Query parameters:

- `category` · string

### `GET /v1/books/{library_id}/{book_id}`

One book.

## Thabat

Repentance and steadfastness.

### `GET /v1/thabat`

Repentance and steadfastness: ayat, hadith and duas.

### `GET /v1/thabat/{section}`

One thabat section: ayat, hadith, dua or quran.

## Meta

### `GET /health`

Health.

### `GET /v1`

API index, counts and data provenance.
