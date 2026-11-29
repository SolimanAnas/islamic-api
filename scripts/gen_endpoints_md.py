#!/usr/bin/env python3
"""Write docs/ENDPOINTS.md from the app's OpenAPI schema.

    python scripts/gen_endpoints_md.py

tests/test_docs.py fails when the file is out of date.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.main import TAGS, app  # noqa: E402

OUT = ROOT / "docs" / "ENDPOINTS.md"
BASE = "https://islamic-api.fly.dev"

HEADER = f"""# Endpoint reference

Generated from the OpenAPI schema by `scripts/gen_endpoints_md.py`; the interactive version is at
<{BASE}/docs>. Every endpoint is a `GET`, needs no key, and returns JSON.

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


if __name__ == "__main__":
    OUT.write_text(render(), encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}")
