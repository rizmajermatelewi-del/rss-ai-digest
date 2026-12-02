"""RSS / Google Alerts -> Claude -> CSV + HTML digest.

Reads every feed in feeds.txt, sends new items to Claude in batches,
gets back a summary, category and relevance score for each item,
and writes digest.csv plus a readable digest.html.
"""
import argparse
import csv
import html
import json
from datetime import date
from pathlib import Path

import anthropic
import feedparser
from pydantic import BaseModel

MODEL = "claude-opus-5-5"
SEEN_FILE = Path("seen.json")  # ponytail: flat JSON of seen links, swap for SQLite past ~100k items


class Item(BaseModel):
    id: int
    summary: str
    category: str
    relevance: int  # 1-5, how useful for the topic
    sentiment: str  # positive / neutral / negative


class Batch(BaseModel):
    items: list[Item]


def fetch(feed_urls):
    items = []
    for url in feed_urls:
        for e in feedparser.parse(url).entries:
            items.append({"title": e.get("title", ""), "link": e.get("link", ""),
                          "published": e.get("published", ""), "text": e.get("summary", "")})
    return items


def analyse(client, items, topic, batch_size=20):
    rows = []
    for start in range(0, len(items), batch_size):
        chunk = items[start:start + batch_size]
        listing = "\n\n".join(f"[{i}] {it['title']}\n{it['text']}" for i, it in enumerate(chunk))
        resp = client.messages.parse(
            model=MODEL,
            max_tokens=16000,
            output_format=Batch,
            messages=[{"role": "user", "content":
                f"Topic we track: {topic}\n\nFor each numbered news item below, write a one-sentence "
                f"summary, a short category, relevance to the topic (1-5) and sentiment.\n\n{listing}"}],
        )
        for r in resp.parsed_output.items:
            if 0 <= r.id < len(chunk):  # ignore ids the model made up
                rows.append({**chunk[r.id], **r.model_dump(exclude={"id"})})
    return sorted(rows, key=lambda r: -r["relevance"])


def write_outputs(rows, out_dir):
    out_dir.mkdir(exist_ok=True)
    fields = ["relevance", "category", "sentiment", "title", "summary", "link", "published"]
    with open(out_dir / "digest.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    cards = "".join(
        f"<li><b>{'★' * r['relevance']}</b> [{html.escape(r['category'])}] "
        f"<a href='{html.escape(r['link'])}'>{html.escape(r['title'])}</a><br>{html.escape(r['summary'])}</li>"
        for r in rows)
    (out_dir / "digest.html").write_text(
        f"<!doctype html><meta charset=utf-8><title>Digest {date.today()}</title>"
        f"<body style='font-family:sans-serif;max-width:720px;margin:auto'><h1>Daily digest {date.today()}</h1>"
        f"<ol>{cards}</ol></body>", encoding="utf-8")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--feeds", default="feeds.txt")
    p.add_argument("--topic", default="AI tools for small businesses")
    p.add_argument("--out", default="output")
    a = p.parse_args()
    urls = [u.strip() for u in Path(a.feeds).read_text().splitlines() if u.strip() and not u.startswith("#")]
    seen = set(json.loads(SEEN_FILE.read_text())) if SEEN_FILE.exists() else set()
    new = [it for it in fetch(urls) if it["link"] not in seen]
    if not new:
        print("No new items.")
        return
    rows = analyse(anthropic.Anthropic(), new, a.topic)
    write_outputs(rows, Path(a.out))
    SEEN_FILE.write_text(json.dumps(sorted(seen | {it["link"] for it in new})))
    print(f"{len(rows)} items -> {a.out}/digest.csv, {a.out}/digest.html")


if __name__ == "__main__":
    main()
