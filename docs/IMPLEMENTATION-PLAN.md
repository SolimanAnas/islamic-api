# Islamic API modernization checklist

Goal: align Islamic API with Zad Al-Muslim and make it easier to find, understand and use, without modifying Tasbee7 or databases.

## Phase 1 — audit

- [x] Read both repositories and compare dataset blobs, source commits and catalog formats.
- [x] Record source-app findings in [Tasbee7 audit](TASBEE7-AUDIT.md).
- [x] Identify stale counts, deployment and discovery gaps, compatibility risks and source terms.

## Phase 2 — safe data alignment

- [x] Align active recitation count and preserve all three legacy IDs and original track URLs.
- [x] Update Cairo radio, move Makkah first without changing integer station identity or English names.
- [x] Adopt 19 book checksum metadata fields while retaining publisher URLs.
- [x] Keep all five databases and all other matched datasets byte-identical.
- [x] Make manual sync metadata-only, with per-file provenance, no force push and no media imports.
- [x] Verify the same source commit produces a no-op on repeat sync.

## Phase 3 — discoverability

- [x] GitHub About description, website and 20 relevant topics.
- [x] API-specific 1200×630 social image and refreshed bilingual README.
- [x] Semantic landing metadata, crawlable domain guides, canonical URLs, sitemap and structured data.
- [x] Add a searchable 93-route endpoint directory and downloadable OpenAPI JSON.
- [x] Validate metadata, static navigation, API examples and generated endpoint reference.

## Phase 4 — release

- [x] Run full test suite; verify exact database hashes and PR diff.
- [ ] Open review PR; verify CI on its exact head.
- [ ] Merge only after review and green CI.
- [ ] Verify GitHub Pages rollout and canonical indexability.
- [ ] Investigate configured Fly.io host availability separately; avoid unapproved bills/deployment.
- [ ] Submit sitemap to Google Search Console once ownership/access is available.
- [ ] Monitor impressions and clicks over subsequent weeks; SEO changes do not guarantee rankings.

## Scope, constraints and evidence

No Tasbee7 edits, no database writes, no new media copying, no paid services. Preserve existing API endpoints, raw datasets and source attribution. The public documentation site responds; our environment received 503 from the configured Fly REST host, so hosted availability is unverified. An existing separate deployment PR (#5) was not merged or altered.

See [Google Search Central SEO guide](https://developers.google.com/search/docs/fundamentals/seo-starter-guide) and [GitHub topics guide](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/classifying-your-repository-with-topics).
