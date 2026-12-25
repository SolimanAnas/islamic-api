"""Verify crawlable static documentation without fetching external media."""
from html import unescape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://solimananas.github.io/islamic-api/"
PAGES = [ROOT / "index.html", ROOT / "ar/index.html", *sorted((ROOT / "docs").glob("*.html"))]


class Page(HTMLParser):
    def __init__(self, source):
        super().__init__(convert_charrefs=True)
        self.meta = {}
        self.links = []
        self.canonical = []
        self.schema = []
        self.h1_count = 0
        self.title = ""
        self._title = False
        self._schema = None
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "meta":
            self.meta[a.get("name") or a.get("property")] = a.get("content", "")
        elif tag == "link" and a.get("rel") == "canonical":
            self.canonical.append(a.get("href"))
        elif tag == "a" and "href" in a:
            self.links.append(a["href"])
        elif tag == "h1":
            self.h1_count += 1
        elif tag == "title":
            self._title = True
        elif tag == "script" and a.get("type") == "application/ld+json":
            self._schema = ""

    def handle_endtag(self, tag):
        if tag == "title":
            self._title = False
        elif tag == "script" and self._schema is not None:
            self.schema.append(json.loads(self._schema))
            self._schema = None

    def handle_data(self, data):
        if self._title:
            self.title += data
        if self._schema is not None:
            self._schema += data


def canonical(path):
    rel = path.relative_to(ROOT).as_posix()
    return BASE + (rel.removesuffix("index.html") if rel.endswith("index.html") else rel)


def local_target(origin, href):
    if href.startswith(("http://", "https://", "#", "mailto:")):
        return None
    parts = urlsplit(href)
    assert not parts.path.startswith("/"), (origin, href)
    if not parts.path:
        return None
    target = (origin.parent / unquote(parts.path)).resolve()
    assert target.is_relative_to(ROOT)
    return target / "index.html" if target.is_dir() else target


def test_static_metadata_sitemap_and_links():
    titles, descriptions, expected, reached = set(), set(), set(), {ROOT / "index.html"}
    parsed = {}
    for path in PAGES:
        p = Page(path.read_text(encoding="utf-8"))
        parsed[path] = p
        url = canonical(path)
        assert p.h1_count == 1, path
        assert p.title and p.title not in titles, path
        titles.add(p.title)
        assert p.meta["description"] and p.meta["description"] not in descriptions
        descriptions.add(p.meta["description"])
        assert p.canonical == [url], path
        assert p.meta["og:url"] == url
        assert p.meta["og:title"] == p.title
        assert p.meta["twitter:title"] == p.title
        assert p.meta["og:description"] == p.meta["description"]
        assert p.meta["twitter:description"] == p.meta["description"]
        assert p.meta["og:image"] == BASE + "og-image.png"
        assert p.schema and all(s.get("@context") == "https://schema.org" for s in p.schema)
        expected.add(url)
        for href in p.links:
            target = local_target(path, href)
            if target:
                assert target.exists(), (path, href)
    while True:
        found = reached | {
            target for path in reached
            for href in parsed[path].links
            if (target := local_target(path, href)) in parsed
        }
        if found == reached:
            break
        reached = found
    assert reached == set(PAGES), "Orphaned documentation page"
    ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    urls = {loc.text for loc in ET.parse(ROOT / "sitemap.xml").findall("s:url/s:loc", ns)}
    assert urls == expected
    assert BASE + "sitemap.xml" in (ROOT / "robots.txt").read_text()


def test_examples_use_existing_routes():
    markdown = (ROOT / "docs/ENDPOINTS.md").read_text(encoding="utf-8")
    tick = chr(96)
    patterns = re.findall("^### " + tick + "GET ([^" + tick + "]+)" + tick, markdown, re.M)
    routes = [re.compile("^" + "/".join("[^/]+" if p.startswith("{") else re.escape(p) for p in route.split("/")) + "$") for route in patterns]
    assert routes
    for path in PAGES:
        source = unescape(path.read_text(encoding="utf-8"))
        for example in re.findall(r'http://localhost:8000(/v1/[^"<>\s]+)', source):
            route = urlsplit(example).path
            assert any(r.match(route) for r in routes), (path, route)


def test_documented_example_requests_return_success(client):
    routes = set()
    for path in PAGES:
        if path.name == "endpoints.html":  # generated template paths, not literal examples
            continue
        source = unescape(path.read_text(encoding="utf-8"))
        for route in re.findall(r"GET (/v1/[^\s<>\"']+)", source):
            if "{" not in route and "..." not in route:
                routes.add(route)
    assert len(routes) >= 30
    for route in routes:
        assert client.get(route).status_code == 200, route
