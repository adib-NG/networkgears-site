"""Check public HTML, structured data, assets and project briefs without a browser."""

from html.parser import HTMLParser
import json
from pathlib import Path
from urllib.parse import parse_qs, urljoin, urlsplit
from urllib.robotparser import RobotFileParser
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
HOST = (ROOT / "CNAME").read_text().strip()
BASE = f"https://{HOST}"


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.route = "/" + path.relative_to(ROOT).as_posix().removesuffix("index.html")
        self.hrefs = []
        self.ids = set()
        self.canonicals = []
        self.titles = []
        self.descriptions = []
        self.assets = []
        self.headings = 0
        self.in_brief = False
        self.brief_fields = []
        self.tabs = {}
        self.panels = {}
        self.in_head = False
        self.graph = []
        self.capture = None
        self.feed(path.read_text())
        self.close()

    def handle_starttag(self, tag, pairs):
        attrs = dict(pairs)
        if tag == "head":
            self.in_head = True
        if tag == "section" and attrs.get("id") == "brief":
            self.in_brief = True
        if attrs.get("role") == "tab" and attrs.get("aria-controls"):
            self.tabs[attrs["id"]] = (attrs["aria-controls"], attrs.get("aria-selected") == "true")
        if attrs.get("role") == "tabpanel" and attrs.get("aria-labelledby"):
            self.panels[attrs["id"]] = (attrs["aria-labelledby"], "on" in attrs.get("class", "").split())
        if attrs.get("id"):
            assert attrs["id"] not in self.ids, (self.route, attrs["id"])
            self.ids.add(attrs["id"])
        if tag == "a" and attrs.get("href"):
            self.hrefs.append(attrs["href"])
        if tag == "link" and attrs.get("rel") == "canonical":
            self.canonicals.append(attrs["href"])
        if tag == "link" and attrs.get("rel") in ("stylesheet", "icon"):
            self.assets.append(attrs["href"])
        if tag in ("script", "img") and attrs.get("src"):
            self.assets.append(attrs["src"])
        if tag == "img":
            assert "alt" in attrs
        if tag == "h1":
            self.headings += 1
        if tag == "meta" and attrs.get("name") == "description":
            self.descriptions.append(attrs["content"])
        if tag == "meta" and attrs.get("name") == "robots":
            assert "noindex" not in attrs.get("content", "").lower()
        if ((tag == "title" and self.in_head) or (tag == "li" and self.in_brief)
                or (tag == "script" and attrs.get("type") == "application/ld+json")):
            self.capture = tag
            self.buffer = ""

    def handle_data(self, data):
        if self.capture:
            self.buffer += data

    def handle_endtag(self, tag):
        if tag == "head":
            self.in_head = False
        if tag == "section":
            self.in_brief = False
        if tag != self.capture:
            return
        if tag == "title":
            self.titles.append(self.buffer.strip())
        elif tag == "li":
            self.brief_fields.append(self.buffer.strip())
        else:
            schema = json.loads(self.buffer)
            assert schema["@context"] == "https://schema.org"
            self.graph.extend(schema["@graph"])
        self.capture = None


def check():
    sources = [ROOT / "index.html", *sorted((ROOT / "services").glob("*/index.html"))]
    pages = {obj.route: obj for obj in map(Page, sources)}
    home = pages["/"]
    assert home.tabs and sum(selected for _, selected in home.tabs.values()) == 1
    assert len(home.tabs) == len(home.panels)
    for tab, (panel, selected) in home.tabs.items():
        assert home.panels[panel] == (tab, selected), tab
    robots = RobotFileParser()
    robots.parse((ROOT / "robots.txt").read_text().splitlines())
    assert BASE + "/sitemap.xml" in robots.site_maps()
    agents = ("Googlebot", "bingbot", "OAI-SearchBot", "ChatGPT-User")
    for route in [*pages, "/sitemap.xml", "/llms.txt", "/llms-full.txt"]:
        for agent in agents:
            assert robots.can_fetch(agent, BASE + route), (agent, route)
    org = next(n for n in home.graph if n["@type"] == "Organization")
    assert org["name"] == "Network Gears" and org["url"] == BASE + "/"
    assert org["@id"] == BASE + "/#organization"
    assert any(n["@type"] == "WebSite" and n["publisher"]["@id"] == org["@id"] for n in home.graph)
    briefs = 0
    for route, page in pages.items():
        url = BASE + route
        assert page.canonicals == [url], route
        assert page.headings == 1 and len(page.titles) == len(page.descriptions) == 1, route
        if route != "/":
            assert route in home.hrefs and "/" in page.hrefs, route
            graph = {node["@type"]: node for node in page.graph}
            assert graph["BreadcrumbList"]["itemListElement"][-1]["item"] == url
            doc = next(n for n in page.graph if n["@type"] in ("WebPage", "AboutPage", "CollectionPage"))
            assert doc["url"] == url and doc["publisher"]["@id"] == org["@id"]
            if doc["@type"] == "WebPage":
                assert graph["Service"]["provider"]["@id"] == org["@id"]
                assert graph["Service"]["@id"] == doc["mainEntity"]["@id"]
        for href in page.hrefs:
            dest = urlsplit(urljoin(url, href))
            if dest.scheme == "mailto":
                assert dest.path == org["email"], route
            if dest.netloc == HOST:
                assert dest.path in pages, (route, href)
                if dest.fragment:
                    assert dest.fragment in pages[dest.path].ids, (route, href)
        for asset in page.assets:
            if asset.startswith("/"):
                assert (ROOT / asset[1:]).is_file(), (route, asset)
        if "brief" in page.ids:
            links = [href for href in page.hrefs if "body=" in href]
            assert len(links) == 1
            draft = urlsplit(links[0])
            assert (draft.scheme, draft.path) == ("mailto", org["email"])
            params = parse_qs(draft.query)
            assert params["subject"][0] and len(params["body"][0].split("\r\n\r\n")) >= 6
            assert page.brief_fields and all(
                field and field in params["body"][0] for field in page.brief_fields
            ), route
            briefs += 1
    for field in ("titles", "descriptions"):
        values = {getattr(page, field)[0] for page in pages.values()}
        assert len(values) == len(pages) and "" not in values
    for svg in (ROOT / "assets/guides").glob("*.svg"):
        assert ElementTree.parse(svg).getroot().tag == "{http://www.w3.org/2000/svg}svg"
    assert briefs >= 7
    print(f"OK: {len(pages)} public pages, {briefs} email briefs, {len(agents)} robot policies, schema and links")


if __name__ == "__main__":
    check()
