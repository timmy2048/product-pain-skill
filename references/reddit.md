# Reddit playbook

> **口径注（v2.2.2）**：本文为操作说明；与 `SKILL.md` 冲突时以 `SKILL.md` 为准——计数与独立性以 §3.3、门槛与分层以 §4、成本以 §7 为准；评论读 1–3 星，关 5 是评分输入（状态 `complete`/`partial`，非关卡），TikTok 只作佐证/钩子参考、不作痛点或需求证据。适用范围 US/UK/AU、零售价 $15–$150。

Reddit (with YouTube) is a required pain-evidence channel. Use it to hear unprompted complaints and workarounds (gate 1 pain), not to count demand. TikTok is corroboration/hook reference only; Pinterest, Instagram, and Facebook organic are not used by default.

## Where to search

Construct URLs with `scripts/build_search_urls.py`, or build them yourself:

- Reddit search (past year): `https://www.reddit.com/search/?q={query}&t=year`
- Google site search (past year, English UI): `https://www.google.com/search?q=site%3Areddit.com+{query}+after:{YYYY-MM-DD}&hl=en&gl={market}`

Pass `--pain-patterns` to emit the query patterns below combined with your keyword.

Helpful query patterns (combine with the category, not as slogans):

- `"I hate"`, `"wish there was"`, `"why isn't there"`, `"doesn't work"`, `"finally switched"`
- `"any recs"`, `"alternatives to"`, `"stopped using"`

Prefer posts and comments in the last 12–24 months. Note the subreddit, date, and a link for each theme you keep.

If Reddit search, old Reddit, or a direct thread fetch is blocked, use the **Arctic Shift archive** (validated 2026-12-16, see `evidence-sources.md`): do not rely on its keyword search alone (frequent 422 timeouts). Pick 2–4 target subreddits, pull listing pages (`limit=100`, paginate with `before=`), filter locally by pain keywords, then fetch comment trees for hits — serial requests with retry/backoff, never concurrent. `scripts/fetch_arctic_shift.py` implements this route. Archive originals (author/date/body/score) count as S-grade under SKILL.md §3.1. Google `site:reddit.com` snippets are leads only (C-grade) until the thread itself is opened. A blocked Reddit homepage is not a reason to invent comments; if the ladder still fails, go PROVISIONAL (SKILL.md §3.8).

Gate 1 needs a second independent platform: vertical forums (Mumsnet-class) opened directly count the same way; see `evidence-sources.md`.

## What counts

- The same pain appearing in more than one community or thread
- People describing a failed product, a hack, or a job they still cannot get done
- Language you can later reuse as positioning, not as a slogan invented by the model

## What to ignore or downgrade

- A single viral rant with no corroboration
- Brand-war threads with no specific product failure
- Requests that are clearly jokes or one-off edge cases

## Access

Stay on public search, public threads, and the public Arctic Shift archive. Do not scrape behind a login or bypass captchas.

The official [Reddit Data API](https://support.reddithelp.com/hc/en-us/articles/16160319875092-Reddit-Data-API-Wiki) is an optional accelerator when the user already has approved OAuth credentials. Access is no longer fully self-serve: an application has to be approved, free use is rate-limited (on the order of 100 queries per minute), and commercial use may need a separate contract. Do not wait on that review before running the skill. If credentials are present, you may search posts and comments through the official API; if they are not, use public pages, record the gap, and continue.
