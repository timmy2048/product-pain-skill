# Tooling notes (free first)

> **口径注（v2.2.1）**：本文为操作说明；与 `SKILL.md` 冲突时以 `SKILL.md` 为准——计数与独立性以 §3.3、门槛与分层以 §4、成本以 §7 为准；评论读 1–3 星，关 5 是评分输入（状态 `complete`/`partial`，非关卡），TikTok 只作佐证/钩子参考、不作痛点或需求证据。适用范围 US/UK/AU、零售价 $15–$150。

Paid keyword, rank, or review suites may be cited if the user already has access. They are never required to finish a v1 run. Official APIs are optional accelerators, not prerequisites. Do not delay a run while an API application is under review.

Pain-evidence channels are Reddit and YouTube; TikTok is corroboration/hook reference only and proves neither pain nor demand. Pinterest, Instagram, Facebook organic, and other social networks are not used by default. The required ecommerce channel is Amazon US, UK, and Australia (IE uses the UK store, NZ the AU store; CA-only runs use US rules with confidence capped at medium).

## Demand and search

- **Google Search** plus a free overlay such as Keyword Surfer, when installed: use the figure you can see on the results page and label it as an extension estimate. Keyword Surfer only works in a browser with the extension. Build Google URLs with `hl=en` and `gl` set to the target market so you are not silently redirected to a local domain.
- **Google Trends**: `https://trends.google.com/trends/explore?q={query}&date=today%205-y&geo={market}`. Optional. Good for direction (rising, flat, fading), not for absolute volume. Worldwide vs country must be stated. The public web UI may rate-limit automated requests; `pytrends` is an unofficial scripted option if it still returns data, and those figures stay estimates. If the page is blocked, mark Trends as unverified and lean on ecommerce proxies.
- If official Keyword Planner data is not available, do not invent it. Either use another labeled estimate or mark volume as unverified and lean on ecommerce proxies.
- Third-party trend blogs and shop-sales dashboards are leads only, never evidence that gate 1 or gate 2 has passed.

## Amazon reviews (gates 1 and 6)

Default path, no scraping: public "Customers say" plus featured reviews on the product page, and manual signed-in browser viewing of 1–3 star reviews on the top 3–5 competitors (coverage **full** = top 3 each ≥20 read 1–3 star reviews, otherwise **partial**). Record the source and label coverage **partial** when you only have the public snapshot.

Optional accelerators when the user already has an account: Helium 10, Jungle Scout, or Sellersprite.

### Optional review-fetch script (off by default)

`scripts/fetch_amazon_reviews.py` is opt-in. It never signs in to Amazon and never calls Amazon directly. It only calls a user-supplied third-party key:

- ScrapingBee: `SCRAPINGBEE_API_KEY`, documented Amazon Product API `GET https://app.scrapingbee.com/api/v1/amazon/product` with `query=<ASIN>`, `domain=com|co.uk|com.au`, and `light_request=false` (light requests can omit reviews). There is no documented `/amazon/review` endpoint; results are a public product-page subset and should be treated as **partial**.
- Apify: `APIFY_TOKEN` (or `APIFY_API_TOKEN`) and `APIFY_AMAZON_REVIEWS_ACTOR` or `--actor`, official `POST https://api.apify.com/v2/actors/{actorId}/run-sync-get-dataset-items`. Default actor input follows the public docs for `webdatalabs/amazon-reviews-scraper` (`includeReviewerNames` is false); override with `--actor` and `--apify-input` if you use a different actor.

You must pass `--accept-risk`. If no key is set, the script exits with a help message. Reviewer names and profile links are dropped. Responses are cached under `output/cache/amazon-reviews/` and requests are spaced out.

**Warning:** Automated scraping of Amazon violates Amazon's Conditions of Use and can lead to IP or account blocks. The user enables this at their own risk.

## Ad library and traffic

- **Meta Ad Library**: `https://www.facebook.com/ads/library/`. Search the brand or the pain keyword. Use URLs from `scripts/build_search_urls.py` (they include `search_type` and `media_type`). Note whether ads are still active, roughly how many, and how long a creative or advertiser has been running. These are spend and expansion clues for the gate 5 standalone-site check, not proof that the product is profitable, and not a social evidence channel. The public page is often behind a script challenge; if a fetch is blocked, open it in a browser or, when the user already has a Meta developer app and a user token with `ads_read` (identity verification is often required), use the official [Ad Library API](https://www.facebook.com/ads/library/api/). Coverage through the API can be narrower than the website. If you still cannot open it, record the gap. Do not wait on app review before continuing the other gates.
- **Google Ads Transparency Center**: official start page `https://adstransparency.google.com/` and search page `https://adstransparency.google.com/search`. Required for gate 5, complementary to Meta Ad Library. Open the official pages in a browser. Search the domain first; if that returns 0 results, retry the brand name, then the legal company name, then the Amazon seller or brand name from the listing. Try the target-market region, then Anywhere. An observed search URL form is `https://adstransparency.google.com/search?region=US&query=...` (`region` and `query` only; do not invent other parameters). Only record “no ads found” after all variants return 0, and list the exact queries and URLs. Record advertiser name as shown, verified status, ad count, formats, last-shown dates (detail pages show last-shown, not first-shown), verbatim example ad text, and the advertiser page URL. Ads whose text points to amazon.com mean the brand buys Google traffic to its Amazon listing. A top-selling Amazon brand with no Google ads is a supplementary brand-vacuum signal only, never proof of pain or demand. This does not prove pain or paid demand and cannot replace Reddit, YouTube, or Amazon reviews. Do not use a paid Google Ads account or spend money. Do not call undocumented internal APIs. A 2026-11-14 Asia/Shanghai live test opened the public pages without a paid ads account; the browser already had a Google session, and signed-out behavior was not separately verified. If the page times out or is blocked, mark it unverified; do not invent ads. See `references/google-ads.md`. List coverage in the report.
- **Similarweb free snapshot**: `https://www.similarweb.com/website/{domain}/`. Strip a leading `www.` from the domain. Capture only what the free page shows (often a traffic band or trend, sometimes a source mix). If the free view is blank or paywalled, write "traffic unknown." Automated fetches may return an empty response even when a browser or another fetch path works; try once more or record the gap. Treat Similarweb numbers as estimates and as leads, not as proof for gates 1–2.

## Patents (gate 8.2 IP quick check)

- **Google Patents**: `https://patents.google.com/?q={query}`. Run ≥3 keyword groups plus 1 CPC class, covering US (including design patents); add GB/AU/EP when UK/AU are in scope. Record queries, date, and relevant patent numbers; legal status must be confirmed on the patent page or recorded as not verified. This quick look is part of the gate 8 desk check and is not a legal opinion. A live patent whose claims clearly cover the core difference fails gate 8.

## Competitor-price cost benchmark (gate 8)

Follow SKILL.md §7 exactly: P is the median dated shelf price of the top 3 competitors (S-grade); R is the median of ≥3 public 1688/Alibaba quotes at the closest quantity tier (B-grade, including the cost of the differentiating structure); HTS code and total duty rate must be looked up (S-grade) — missing HTS/duty makes gate 8.3 `unverified`, and duty never uses a default. Compute EXW_max with the §7 formula and judge pass / grey zone (`unverified`, handed to 8b) / fail by R vs EXW_max and 1.5×EXW_max. Label every assumed rate and EXW_max itself as an assumption ceiling, never as a quote or a verified factory cost. Do not invent MOQ or an ex-factory price.

## Trademarks (after you pick the product)

Official name search for your own candidate names is a browser step for the post-selection brand-launch checklist; it must not affect the selection verdict. One exception inside gate 8.2: for brand-dependent compatible accessories (e.g. “for Stanley”), checking the host brand's registrations (USPTO/UKIPO/IP Australia), indicative-use wording (“compatible with {brand}”, no host logo), and public takedown/complaint records **is** part of the desk check. Automated fetches of these pages often return an empty shell. Search each name you actually want to use (exact and near marks, relevant classes) on the office that matches each target market in the run. A third-party site can be a lead, not a clearance. Do not call undocumented internal search endpoints. `scripts/build_search_urls.py --names` prints the official start pages; the script does not add them unless `--names` is passed.

- **United States — USPTO**: [Trademark Search](https://tmsearch.uspto.gov/). A start page also lives at `https://www.uspto.gov/trademarks/search`. There is no official API that searches by brand name. The TSDR API looks up an already-known serial or registration number; it does not replace a name search. Official bulk data is available through the USPTO Open Data Portal, but it is not required for a v1 name check.
- **United Kingdom — UK IPO**: [Search for a trade mark](https://trademarks.ipo.gov.uk/ipo-tmtext) (word search). The GOV.UK landing page is `https://www.gov.uk/search-for-trademark`.
- **Australia — IP Australia**: [Australian Trade Mark Search](https://search.ipaustralia.gov.au/trademarks/search).
- **Canada — CIPO**, when Canada is in the run: [Canadian Trademarks Database](https://ised-isde.canada.ca/cipo/trademark-search/srch/).
- **New Zealand — IPONZ**, when selected: [Search for a trade mark](https://www.iponz.govt.nz/about-ip/trade-marks/search/).
- **Ireland**, when selected: [EUIPO eSearch](https://euipo.europa.eu/eSearch/) for EU marks, plus the national office if you can open it.

"No hits on an unofficial site" is not a clearance. Candidate brand names stay uncleared ideas until this search is done. Completing the search is not a legal opinion. Leaving this checklist unstarted during selection is fine.

Supplier pages used later in gate 8b (for example a public factory listing) are often blocked by captchas. Record the gap, use the RFQ in `templates/rfq.md` (built around the competitor-price benchmark), and do not invent MOQ or ex-factory prices. Do not contact a supplier unless the user has agreed.

## URL helper

`python scripts/build_search_urls.py --keywords "example pain" --markets us,uk,au` prints these destinations as Markdown. Add `--discover` for gate-0 links, `--pain-patterns` for Reddit pain queries, `--compare` for a Trends comparison URL, and `--names` for official trademark-office start pages to open in a browser after a product is picked. Trademark URLs are emitted only when `--names` is passed. When `--domains` is passed, the script also prints Ads Transparency search URLs in the observed form `https://adstransparency.google.com/search?region=US&query=...` (only `region` and `query` were observed live). It does not fetch or scrape the pages.

The optional review helper is `python scripts/fetch_amazon_reviews.py --help`. It does nothing until a key is set and `--accept-risk` is passed.
