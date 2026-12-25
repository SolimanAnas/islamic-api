#!/usr/bin/env python3
"""Write docs/ENDPOINTS.md from the app's OpenAPI schema.

    python scripts/gen_endpoints_md.py

tests/test_docs.py fails when the file is out of date.
"""

from __future__ import annotations

import sys
import json
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.main import TAGS, app  # noqa: E402

OUT = ROOT / "docs" / "ENDPOINTS.md"
SCHEMA_OUT = ROOT / "docs" / "openapi.json"
CATALOG_OUT = ROOT / "docs" / "endpoints.html"
BASE = "https://islamic-api.fly.dev"

HEADER = f"""# Endpoint reference

Generated from the OpenAPI schema by `scripts/gen_endpoints_md.py`; the interactive version is available at `http://127.0.0.1:8000/docs` when self-hosting.
The configured hosted endpoint is <{BASE}/docs>; availability may vary. Each endpoint below is a
`GET` and needs no key.

Successful responses: `{{"success": true, "data": ..., "meta": {{...}}}}` (`meta` on paginated lists:
`page`, `per_page`, `total`, `total_pages`). Errors: `{{"success": false, "error": {{"status", "message",
"path"}}, "detail": ...}}` with the HTTP status (400 bad parameter, 404 not found, 422 invalid type).
"""


def _param(p: dict) -> str:
    schema = dict(p.get("schema", {}))
    if "anyOf" in schema:  # Optional[...] parameters: merge the non-null branch
        branches = [s for s in schema.pop("anyOf") if s.get("type") != "null"]
        for b in branches:
            schema = {**b, **schema}
        typ = "/".join(b.get("type", "") for b in branches if b.get("type"))
    else:
        typ = schema.get("type", "")
    bits = [f"`{p['name']}`", typ or "string"]
    if p.get("required"):
        bits.append("**required**")
    default = schema.get("default")
    if default not in (None, ""):
        bits.append(f"default `{default}`")
    if "pattern" in schema:
        bits.append("one of `" + schema["pattern"].strip("^$()").replace("|", "`, `") + "`")
    for lo, hi in (("minimum", "maximum"),):
        if lo in schema or hi in schema:
            bits.append(f"{schema.get(lo, '')}..{schema.get(hi, '')}")
    desc = p.get("description") or schema.get("description") or ""
    return " · ".join(bits) + (f" — {desc}" if desc else "")


def render() -> str:
    spec = app.openapi()
    by_tag: dict[str, list[tuple[str, dict]]] = {}
    for path, ops in spec["paths"].items():
        op = ops.get("get")
        if not op:
            continue
        tag = (op.get("tags") or ["Meta"])[0]
        by_tag.setdefault(tag, []).append((path, op))
    order = [t["name"] for t in TAGS] + ["Meta"]
    lines = [HEADER]
    lines.append("## Contents\n")
    for tag in order:
        if tag in by_tag:
            lines.append(f"- [{tag}](#{tag.lower()}) ({len(by_tag[tag])})")
    lines.append("")
    desc = {t["name"]: t["description"] for t in TAGS}
    for tag in order:
        if tag not in by_tag:
            continue
        lines.append(f"## {tag}\n")
        if tag in desc:
            lines.append(desc[tag] + ".\n")
        for path, op in by_tag[tag]:
            summary = op.get("summary") or (op.get("description") or "").split("\n")[0]
            lines.append(f"### `GET {path}`\n")
            if summary:
                lines.append(summary.rstrip(".") + ".\n")
            params = [p for p in op.get("parameters", []) if p["in"] == "query"]
            if params:
                lines.append("Query parameters:\n")
                lines.extend(f"- {_param(p)}" for p in params)
                lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def render_schema() -> str:
    """Stable, offline machine-readable OpenAPI; the default server is local."""
    spec = app.openapi().copy()
    spec["servers"] = [{"url": "http://127.0.0.1:8000", "description": "Self-hosted REST server"}]
    return json.dumps(spec, ensure_ascii=False, sort_keys=True, indent=2) + "\n"


def render_catalog() -> str:
    """Static endpoint index with optional client-side search; all routes visible without JS."""
    title = "Islamic REST API Endpoint Directory | Search all routes"
    description = "Search the Islamic API endpoint directory: Quran, Hadith, Tafsir, Adhkar, Dua, Audio, Radio, Prayer and Hijri calendar. Download OpenAPI JSON."
    url = "https://solimananas.github.io/islamic-api/docs/endpoints.html"
    image_url = "https://solimananas.github.io/islamic-api/og-image.png"
    groups = {}
    for path, methods in app.openapi()["paths"].items():
        if op := methods.get("get"):
            tag = (op.get("tags") or ["Meta"])[0]
            summary = op.get("summary") or path
            groups.setdefault(tag, []).append((path, summary))
    sections = []
    for tag in [t["name"] for t in TAGS] + ["Meta"]:
        rows = groups.get(tag, [])
        if not rows:
            continue
        items = "".join(f'<li data-endpoint><code>GET {escape(path)}</code><p>{escape(summary)}</p></li>' for path, summary in rows)
        sections.append(f'<section data-group><h2>{escape(tag)}</h2><ul class="endpoint-list">{items}</ul></section>')
    count = sum(map(len, groups.values()))
    ld = json.dumps({"@context": "https://schema.org", "@type": "WebPage", "name": title, "description": description, "url": url, "inLanguage": "en"}, ensure_ascii=False)
    return f"""<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)}</title><meta name="description" content="{escape(description)}">
<meta name="robots" content="index, follow, max-image-preview:large">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:url" content="{url}"><meta property="og:title" content="{escape(title)}">
<meta property="og:description" content="{escape(description)}"><meta property="og:image" content="{image_url}">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Islamic API project branding">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{escape(title)}">
<meta name="twitter:description" content="{escape(description)}"><meta name="twitter:image" content="{image_url}">
<script type="application/ld+json">{ld}</script><link rel="stylesheet" href="../static/docs.css">
<script src="../static/endpoint-search.js" defer></script></head>
<body><a class="skip" href="#main">Skip to content</a>
<header><nav aria-label="Primary navigation"><a class="brand" href="../">☪ Islamic API</a><a href="./">Guides</a><a href="datasets.html">Datasets</a><a href="../ar/">العربية</a><a href="https://github.com/SolimanAnas/islamic-api">GitHub</a></nav></header>
<main id="main"><p class="eyebrow">API reference</p><h1>Explore {count} REST endpoints</h1>
<p class="lead">Find a route by name, domain or path. All routes use GET; the local server does not require an API key.</p>
<p><a href="openapi.json">Download OpenAPI JSON</a> · <a href="./#quickstart">Run locally</a> · <a href="https://github.com/SolimanAnas/islamic-api/blob/main/docs/ENDPOINTS.md">Complete parameter reference</a></p>
<div class="endpoint-search" hidden><label for="endpoint-query">Search API endpoints</label><input id="endpoint-query" type="search" placeholder="e.g. hadith, qibla, surah" autocomplete="off"><p id="endpoint-count" role="status" aria-live="polite">{count} endpoints</p></div>
{''.join(sections)}
</main><footer><a href="https://github.com/SolimanAnas/islamic-api/blob/main/docs/DATA.md">Sources and licenses</a> · <a href="./">Developer guides</a></footer></body></html>
"""




if __name__ == "__main__":
    OUT.write_text(render(), encoding="utf-8")
    SCHEMA_OUT.write_text(render_schema(), encoding="utf-8")
    CATALOG_OUT.write_text(render_catalog(), encoding="utf-8")
    print("wrote", OUT.relative_to(ROOT), SCHEMA_OUT.relative_to(ROOT), CATALOG_OUT.relative_to(ROOT))
