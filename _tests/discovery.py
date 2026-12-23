"""Check the GitHub Pages release before notifying IndexNow of changed public pages."""

import json
import os
import re
import subprocess
import time
from urllib.error import URLError
from urllib.request import Request, urlopen
from xml.etree import ElementTree

from check_llms import ORIGIN, ROOT, validate


HOST = "networkgears.com"
PROOF = "indexnow.txt"
API = "https://api.indexnow.org/indexnow"


def get(path, revision):
    url = f"{ORIGIN}/{path}?revision={revision[:12]}"
    with urlopen(url, timeout=15) as response:
        if response.status != 200 or response.geturl() != url:
            raise ValueError(f"Unexpected HTTP response for {path}")
        return response.read().decode("utf-8")


def live_urls(revision, proof):
    index = get("llms.txt", revision)
    if f"Site revision `{revision[:12]}`" not in index:
        raise ValueError("Pages has not published this revision yet")
    full = get("llms-full.txt", revision)
    sitemap = get("sitemap.xml", revision)
    validate(index, full, sitemap, revision)
    if get(PROOF, revision).strip() != proof:
        raise ValueError("Unexpected domain verification file")
    if get("robots.txt", revision).strip() != (ROOT / "robots.txt").read_text().strip():
        raise ValueError("Live robots policy differs from checkout")
    return {n.text for n in ElementTree.fromstring(sitemap).findall(".//{*}loc")}


def select_urls(paths, published):
    # Restrict submissions to the production homepage and single-level service guides.
    pattern = re.compile(re.escape(ORIGIN) + r"/(?:services/[a-z0-9-]+/)?")
    allowed = {u for u in published if pattern.fullmatch(u)}
    if PROOF in paths:
        return sorted(allowed)
    return sorted(u for u in allowed if u[len(ORIGIN) + 1:] + "index.html" in paths)


def notify(urls, proof):
    if not urls:
        print("No changed public HTML to submit.")
        return
    payload = {"host": HOST, "key": proof, "keyLocation": f"{ORIGIN}/{PROOF}", "urlList": urls}
    request = Request(API, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
    with urlopen(request, timeout=25) as response:
        if response.status not in (200, 202):
            raise ValueError(f"Unexpected IndexNow response {response.status}")
        print(f"IndexNow returned HTTP {response.status} for {len(urls)} URL(s).")
        if response.status == 202:
            print("Verification is pending.")
        for url in urls:
            print(url)


def main():
    if ORIGIN != "https://" + HOST:
        raise ValueError("Unexpected Pages domain")
    proof = (ROOT / PROOF).read_text().strip()
    revision, before = os.environ["GITHUB_SHA"], os.environ["BEFORE"]
    if not re.fullmatch("[0-9a-f]{32}", proof) or not all(
            re.fullmatch("[0-9a-f]{40}", rev) for rev in [revision, before]):
        raise ValueError("Invalid deployment metadata")
    paths = subprocess.check_output(
        ["git", "diff", "--name-only", "--no-renames", before, revision], cwd=ROOT, text=True
    ).splitlines()
    for attempt in range(20):
        try:
            published = live_urls(revision, proof)
            break
        except (AssertionError, ValueError, URLError, TimeoutError, ElementTree.ParseError) as exc:
            if attempt == 19:
                raise
            print(f"Waiting for the Pages release ({attempt + 1}/20): {exc}", flush=True)
            time.sleep(15)
    # Send once per successful release. Do not retry submissions on ambiguous responses.
    notify(select_urls(paths, published), proof)


if __name__ == "__main__":
    main()
