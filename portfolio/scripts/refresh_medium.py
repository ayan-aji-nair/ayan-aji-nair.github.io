#!/usr/bin/env python3
"""Refresh the embedded Medium article list. Run during a scheduled Pages build.
If Medium is unavailable, leave the existing snapshot intact and return a failure.
Usage: python3 scripts/refresh_medium.py [--feed-file fixture.xml]
"""
import argparse
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET

FEED = "https://ayannair2021.medium.com/feed"
FALLBACK = "https://medium.com/feed/@ayannair2021"
ROOT = Path(__file__).resolve().parent.parent
MAX_BYTES = 8_000_000
MAX_ARTICLES = 20
class PlainText(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.text = []
        self.skip = 0
    def handle_starttag(self, tag, attrs):
        if tag in ("script","style"): self.skip += 1
    def handle_endtag(self, tag):
        if tag in ("script","style"): self.skip = max(self.skip - 1, 0)
    def handle_data(self, data):
        if not self.skip: self.text.append(data)

def plain(raw, limit):
    parser = PlainText()
    parser.feed(raw or "")
    text = re.sub(r"\s+", " ", " ".join(parser.text)).strip().lower()
    return text if len(text) <= limit else text[:limit].rsplit(" ", 1)[0] + "…"

def article_style(title):
    if any(x in title for x in ("autoencoder", "generative", "gan", "artist")): return "gan"
    if any(x in title for x in ("learning", "word2vec", "neural", "network")): return "qnet"
    if any(x in title for x in ("memory", "systems", "data", "farm")): return "pages"
    return "threads"

def parse(raw):
    # Prevent malicious DTD/entity expansion in external content.
    if b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():
        raise ValueError("unexpected XML DTD")
    root = ET.fromstring(raw)
    out, seen = [], set()
    ns = "{http://purl.org/rss/1.0/modules/content/}"
    for item in root.findall("./channel/item"):
        title = plain(item.findtext("title"), 180)
        url = (item.findtext("link") or "").strip()
        parts = urlsplit(url)
        if not title or parts.scheme != "https" or not parts.hostname or url in seen:
            continue
        excerpt = plain(item.findtext("description") or item.findtext(ns+"encoded") or "", 160)
        out.append(dict(title=title, excerpt=excerpt, art=article_style(title), url=url))
        seen.add(url)
        if len(out) == MAX_ARTICLES: break
    if not out: raise ValueError("RSS contains no valid article entries")
    return out

def download():
    errors = []
    for url in (FEED, FALLBACK):
        try:
            with urlopen(Request(url, headers={"User-Agent": "AyanPortfolioFeed/1.0", "Accept": "application/rss+xml, application/xml, text/xml"}), timeout=20) as res:
                raw = res.read(MAX_BYTES + 1)
                if len(raw)>MAX_BYTES: raise ValueError("oversized RSS feed")
                return parse(raw)
        except Exception as exc:
            errors.append(f"{url}: {exc}")
    raise RuntimeError("; ".join(errors))

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--feed-file", type=Path)
    parser.add_argument("--html", type=Path, default=ROOT/"index.html")
    args = parser.parse_args()
    articles = parse(args.feed_file.read_bytes()) if args.feed_file else download()
    html = args.html.read_text()
    data = json.dumps(articles, ensure_ascii=True, indent=2).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    text,n = re.subn(r"(?<=/\* MEDIUM_FEED_START \*/)\s*[\s\S]*?\s*(?=/\* MEDIUM_FEED_END \*/)", lambda _: "\n"+data+"\n", html)
    if n != 1: raise RuntimeError("expected exactly one Medium feed block")
    temp = args.html.with_suffix(".tmp")
    temp.write_text(text)
    temp.replace(args.html)
    print(f"refreshed {len(articles)} Medium article cards")
if __name__ == "__main__":
    main()
