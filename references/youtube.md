# YouTube playbook

> **口径注（v2.2.1）**：本文为操作说明；与 `SKILL.md` 冲突时以 `SKILL.md` 为准——计数与独立性以 §3.3、门槛与分层以 §4、成本以 §7 为准；评论读 1–3 星，关 5 是评分输入（状态 `complete`/`partial`，非关卡），TikTok 只作佐证/钩子参考、不作痛点或需求证据。适用范围 US/UK/AU、零售价 $15–$150。

YouTube (with Reddit) is a required pain-evidence channel. Use it for pain and in-situ complaints (gate 1), and for whether a dominant brand is already named in everyday speech (feeds gate 5, a scoring input). It is not a demand-volume source. Count each creator once, however many videos they posted (SKILL.md §3.3).

## Where to search

- Search: `https://www.youtube.com/results?search_query={query}`
- URLs from `scripts/build_search_urls.py`

Include how-to, review, "I tried," haul, and complaint videos. Read public titles, descriptions, comments, and, when a public transcript is available, the transcript. The model should not invent captions. Any capable transcript or comment tool is fine; do not bind this step to one vendor.

Some comment or transcript tools charge credits (for example, a comment pull may cost more than a search or a single transcript). If a tool is out of credits, say so, and either fall back to the official [YouTube Data API v3](https://developers.google.com/youtube/v3) when the user has an API key, or read the public watch page and any comments you can actually see. Do not invent comment text to fill the gap.

## What counts

- Recurring use problems (fit, time, mess, durability, confusing setup)
- Comments that describe a job the featured product still fails
- Whether viewers already have a default brand they recommend unprompted (feeds gate 5)

## What not to treat as proof

- View counts or a single viral review as demand volume
- Sponsor reads as independent evidence of quality
- Medical or efficacy claims in titles; copy those into claim-boundary notes, do not repeat them as facts

## Access

Public watch and search pages only. If comments are disabled or a transcript is missing, say so and rely on title, description, and any comments you could actually read.
