#!/usr/bin/env python3
"""Fetch Reddit posts via the public Arctic Shift archive, filter locally.

Route validated 2026-12-16 (see references/evidence-sources.md): keyword
search on Arctic Shift times out often, so this pulls subreddit listings
page by page and filters locally. Requests are serial with retry/backoff;
never concurrent. Output is a JSON list for the evidence log. It does not
log in anywhere and needs no key.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

API = "https://arctic-shift.photon-reddit.com/api/posts/search"
USER_AGENT = "product-pain-skill/2.2.2 (evidence fetch; serial, low volume)"


def fetch_page(subreddit: str, before: int | None, limit: int,
               retries: int = 4, backoff: float = 5.0, opener=None) -> list[dict]:
    """One listing page for a subreddit, newest first, with backoff."""
    params = {"subreddit": subreddit, "limit": str(limit), "sort": "desc"}
    if before is not None:
        params["before"] = str(before)
    url = API + "?" + urllib.parse.urlencode(params)
    open_fn = opener or (lambda req: urllib.request.urlopen(req, timeout=60))
    last_err: Exception | None = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with open_fn(req) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
            data = payload.get("data") or []
            return data if isinstance(data, list) else []
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError,
                json.JSONDecodeError) as err:
            last_err = err
            if attempt + 1 < retries:
                time.sleep(backoff * (2 ** attempt))
    raise RuntimeError(f"Arctic Shift failed for r/{subreddit}: {last_err}")


def matches(post: dict, keywords: list[str]) -> bool:
    text = f"{post.get('title', '')}\n{post.get('selftext', '')}".lower()
    return any(k.lower() in text for k in keywords)


def normalize(post: dict) -> dict:
    created = post.get("created_utc")
    date = None
    if isinstance(created, (int, float)):
        date = datetime.fromtimestamp(created, tz=timezone.utc).date().isoformat()
    permalink = post.get("permalink") or ""
    return {
        "subreddit": post.get("subreddit"),
        "author": post.get("author"),
        "date": date,
        "title": post.get("title"),
        "selftext": (post.get("selftext") or "")[:2000],
        "score": post.get("score"),
        "num_comments": post.get("num_comments"),
        "url": ("https://www.reddit.com" + permalink) if permalink else post.get("url"),
    }


def collect(subreddits: list[str], keywords: list[str], months: int = 24,
            pages: int = 3, limit: int = 100, pause: float = 3.0,
            opener=None) -> list[dict]:
    cutoff = datetime.now(tz=timezone.utc) - timedelta(days=months * 30)
    cutoff_ts = cutoff.timestamp()
    seen: set[str] = set()
    out: list[dict] = []
    for sub in subreddits:
        before: int | None = None
        for _ in range(pages):
            posts = fetch_page(sub, before, limit, opener=opener)
            if not posts:
                break
            oldest = None
            for post in posts:
                created = post.get("created_utc")
                if isinstance(created, (int, float)):
                    oldest = created if oldest is None else min(oldest, created)
                    if created < cutoff_ts:
                        continue
                pid = str(post.get("id") or post.get("permalink") or "")
                if pid and pid in seen:
                    continue
                if pid:
                    seen.add(pid)
                if (post.get("selftext") or "").strip() in ("[removed]", "[deleted]"):
                    continue
                if keywords and not matches(post, keywords):
                    continue
                out.append(normalize(post))
            if oldest is None or oldest < cutoff_ts:
                break
            before = int(oldest)
            if pause:
                time.sleep(pause)
        if pause:
            time.sleep(pause)
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--subreddits", required=True,
                    help="comma-separated, e.g. cats,dogs,CleaningTips")
    ap.add_argument("--keywords", default="",
                    help="comma-separated pain keywords for local filtering")
    ap.add_argument("--months", type=int, default=24)
    ap.add_argument("--pages", type=int, default=3, help="listing pages per subreddit")
    ap.add_argument("--limit", type=int, default=100)
    args = ap.parse_args(argv)
    subs = [s.strip() for s in args.subreddits.split(",") if s.strip()]
    kws = [k.strip() for k in args.keywords.split(",") if k.strip()]
    try:
        rows = collect(subs, kws, months=args.months, pages=args.pages, limit=args.limit)
    except RuntimeError as err:
        print(str(err), file=sys.stderr)
        print("Record the gap and use PROVISIONAL (SKILL.md §3.8); do not invent posts.",
              file=sys.stderr)
        return 1
    print(json.dumps(rows, ensure_ascii=False, indent=2))
    print(f"# {len(rows)} matched posts from {len(subs)} subreddits", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
