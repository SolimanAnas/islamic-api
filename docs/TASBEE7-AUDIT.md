# Tasbee7 data alignment audit

**Reviewed:** 25 December 2026. Source: [Tasbee7 v310 at 2c4d064](https://github.com/SolimanAnas/Tasbee7/tree/2c4d064989cbc9e5035e4620cd19a4787c206463).
API baseline: [Tasbee7 at 578a3a1](https://github.com/SolimanAnas/Tasbee7/tree/578a3a1ef3140e7499ead5cd19c195783b6befee), 29 November 2026.
Both repositories were inspected. Compared tracked Git blob hashes and transformed JSON catalog records; no audio streams or PDFs downloaded or played.

| Dataset | Evidence | Decision |
|---|---|---|
| Quran and QPC, 114 surahs / 6,236 ayahs | Exact blob match | Preserve |
| Five translations | Exact blob matches; source Kurdish edition omits 108:3 | Preserve and respect source terms |
| 13 Hadith collections, index, 2 matn and selected hadith | Exact blob matches | Preserve |
| Four learning texts (tajweed, nahw) | Exact blob matches | Preserve |
| Quran structure/popular ayat, cities, prayer JS, adhkar, Hisn, duas, Thabat | Source blobs unchanged since baseline; API normalization/enrichment retained | Preserve |
| 46 per-ayah reciters | Same IDs, names, styles and folders | Preserve |
| 260 active full-surah/custom/juz recitation records | Three older public API IDs are absent upstream; surviving recording fields match | Deprecate, keep direct lookup and original tracks |
| 173 radio station metadata rows | Makkah first; Cairo URL changed | Preserve explicit public IDs, existing English names |
| 19 Haramain books | Publisher links and bibliographic fields match; source added mirror and SHA-256 | Adopt upstream checksum metadata only, preserve publisher URLs, do not publish the mirrors |
| Five SQLite/tafsir database files | Exact Git blob matches | No database writes, copying, or import |
| Reciter portraits | Two upstream references not present in API | No new photo imports |

## Tasbee7 findings (report only)

- The English station translations in `js/i18n/names.js` are built from positional arrays, but Cairo/Makkah switched order in `js/radio-stations.js`. The first two English labels can therefore be swapped. Recommend a keyed identity mapping, not a positional mapping.
- `json/radio-01.json` retains the older Cairo stream and order; `js/radio-stations.js` is the current app source. Recommend one catalog/source of truth.
- The source Kurdish translation omits Quran 108:3 (previously documented), and additional reciter photos and Haramain mirror redistribution rights are not verified. Preserve publisher links, source credits, original text and license restrictions; review separately if a source change is desired.

**No Tasbee7 changes were made.** Stream/PDF availability and source rights are not confirmed by metadata inspection.

## Compatibility

- Deprecated IDs `220`, `92` and `245` still resolve with original recordings. Their active alternatives are `9`, `dosari` and `mansour-al-salmi`; the last alternative is a different provider. Deprecated entries are excluded from active REST listing/count, but remain in raw JSON with `deprecated: true`.
- Cairo is still ID 1, Makkah ID 2, even though Makkah leads the catalog. Station list order is not identity. Cairo exposes the updated primary/fallback URLs and previous URL as legacy metadata.
- Haramain book checksums are inherited from Tasbee7, not recalculated from a new PDF download. No new mirror URL is exposed.
- The baseline manifest records the original full data import; catalog updates have separate per-file provenance.
- The sync workflow only updates allowed audio/book JSON and manifest files, opens a PR without force pushing, and requires review of station renames/removals or book identity differences.

## Attribution

MIT applies to code, not all Islamic data or media. Preserve [Tasbee7 attribution](https://github.com/SolimanAnas/Tasbee7/blob/main/ATTRIBUTION.md), Tanzil translation non-commercial terms, original authors' recitation and portrait rights, and Haramain publisher links. The Quran speech-recognition models are outside the API scope. Counts describe selectable recitation records, not distinct people. No external audio fetching or playback was attempted.
