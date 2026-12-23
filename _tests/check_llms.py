"""Check rendered references against the source checkout. Run from the repository root."""

import argparse
import re
import subprocess
from html import unescape
from pathlib import Path
from urllib.parse import urldefrag
from urllib.request import urlopen
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = "https://" + (ROOT / "CNAME").read_text().strip()


def plain(text):
    return " ".join(unescape(re.sub(r"<[^>]+>", "", text)).replace("\u2011", "-").split())


def validate(index, full, sitemap, revision=None):
    home = (ROOT / "index.html").read_text()
    urls = [loc.text for loc in ElementTree.fromstring(sitemap).findall(".//{*}loc")]
    pages = set(urls)
    assert len(pages) == len(urls) and ORIGIN + "/" in pages, "Missing home or duplicate URL"
    for page in (ROOT / "services").glob("*/index.html"):
        url = f"{ORIGIN}/{page.parent.relative_to(ROOT)}/"
        public = "noindex" not in page.read_text().partition("</head>")[0].lower()
        assert (url in pages) == public, url
    assert ORIGIN + "/404.html" not in pages
    assert f"Sitemap: {ORIGIN}/sitemap.xml" in (ROOT / "robots.txt").read_text()
    versions = []
    for data in (index, full):
        assert data.startswith("# Network Gears\n\n> "), "Missing title or summary"
        assert not re.search(r"\{[%{]|</?[a-zA-Z]|cw_live_|ChatWidgetConfig|/404\.html", data)
        stamp = re.search(r"^Site revision `(local|[0-9a-f]{12})`$", data, re.M)
        assert stamp, "Missing revision"
        versions.append(stamp[1])
        links = re.findall(r"\]\(([^)]+)\)", data)
        assert len(links) == len(set(links)), "Duplicate link"
        assert pages <= set(links), f"Missing sitemap URLs: {pages - set(links)}"
        for link in links:
            url, anchor = urldefrag(link)
            assert url.startswith(ORIGIN + "/"), link
            source = ROOT / url[len(ORIGIN) + 1:]
            if url.endswith("/"):
                source = source / "index.html"
            assert source.is_file(), link
            if anchor:
                assert f'id="{anchor}"' in source.read_text(), link
        for address in re.findall(r'href="mailto:([^"?]+)', home.split('id="contact"')[-1].split("</section>")[0]):
            assert address in data, "Contact email out of date"
    assert versions[0] == versions[1], "Mismatched builds"
    if revision:
        assert versions[0] == revision[:12], (versions[0], revision)
    assert f"]({ORIGIN}/llms-full.txt)" in index
    assert len(index) < len(full)
    assert all(line.startswith("- [") for line in index.splitlines() if "](" in line)
    for page in (ROOT / "services").glob("*/index.html"):
        source = page.read_text()
        if "noindex" in source.partition("</head>")[0].lower():
            continue
        title = plain(re.search(r"<h1\b[^>]*>(.*?)</h1>", source, re.S)[1])
        link = f"[{title}]({ORIGIN}/{page.parent.relative_to(ROOT)}/)"
        assert link in index and link in full, link
        for fragment in re.findall(r"<(?:p|h3)\b[^>]*>(.*?)</(?:p|h3)>", source.split("</main>")[0], re.S):
            assert plain(fragment) in plain(full), plain(fragment)
    for summary in re.findall(r'data-summary="([^"]+)"', home):
        assert plain(summary) in plain(full), "Missing engagement description"
    print(f"OK: {versions[0]}, {len(pages)} sitemap URLs, {len(index)} / {len(full)} characters")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", help="Check the live site against HEAD")
    parser.add_argument("--directory", type=Path, default=ROOT / "_site")
    args = parser.parse_args()
    names = ("llms.txt", "llms-full.txt", "sitemap.xml")
    if args.live:
        revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
        docs = []
        for name in names:
            with urlopen(f"{ORIGIN}/{name}", timeout=20) as response:
                assert response.status == 200
                types = ("application/xml", "text/xml") if name.endswith(".xml") else ("text/plain",)
                assert response.headers.get_content_type() in types, name
                docs.append(response.read().decode("utf-8"))
        validate(*docs, revision=revision)
    else:
        validate(*[(args.directory / name).read_text() for name in names])


if __name__ == "__main__":
    main()
