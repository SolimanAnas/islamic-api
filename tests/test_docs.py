"""docs/ENDPOINTS.md is generated from the OpenAPI schema and must be current."""

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_endpoints_md_is_up_to_date():
    spec = importlib.util.spec_from_file_location("gen", ROOT / "scripts" / "gen_endpoints_md.py")
    gen = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gen)
    current = (ROOT / "docs" / "ENDPOINTS.md").read_text(encoding="utf-8")
    assert current == gen.render(), "Run: python scripts/gen_endpoints_md.py"


def test_offline_schema_and_catalog_are_current():
    spec = importlib.util.spec_from_file_location("gen", ROOT / "scripts" / "gen_endpoints_md.py")
    gen = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gen)
    assert (ROOT / "docs/openapi.json").read_text(encoding="utf-8") == gen.render_schema()
    assert (ROOT / "docs/endpoints.html").read_text(encoding="utf-8") == gen.render_catalog()
