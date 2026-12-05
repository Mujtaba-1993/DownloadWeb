---
name: site-recon
description: Reverse-engineer any website — detect its tech stack, capture its hidden/internal APIs (XHR, fetch, GraphQL, WebSocket), mine JS bundles for endpoints, keys and source maps, dump cookies/storage/embedded state, and turn the result into a reusable tool (Python API client, scraper, or clone plan). Use when the user says "reverse engineer this site", "how does X work", "find the API behind", "what is this site built with", "scrape this", "make a tool from this website", or "recon".
---

# site-recon — reverse engineer a website into a usable tool

## Step 1 — Recon (always run first)
```bash
cd <workdir> && NODE_PATH=$(npm root -g) node ~/.claude/skills/site-recon/scripts/recon.js <URL> recon-<host> [--scroll] [--wait=5000] [--crawl=5]
```
- `--scroll` for infinite-scroll/lazy pages, `--crawl=N` visits N same-origin links to discover more APIs.
- Output folder: `REPORT.md` (read this), `report.json` (full), `js/` (bundles), `api_client.py` (replay stubs), `screenshot.png`.
- If `require('playwright')` fails, try `node -e "require('/opt/pw-browsers/..')"`, or `npm i -g playwright` WITHOUT `playwright install` (browser is preinstalled).

## Step 2 — Read the report, then dig where it matters
Read `REPORT.md`. Then, only as needed:
- **Find the real data source**: in `report.json` → `api[]`, look for JSON responses whose `sample` holds the content seen on screen. That endpoint is the target.
- **Endpoint params / auth**: `grep -o '.\{80\}/api/xyz.\{120\}' js/*` to see how the bundle builds the request (headers, signing, tokens).
- **Source maps** listed? `curl` them — `sourcesContent` gives original source code.
- **Next.js**: `__NEXT_DATA__` holds page props; `/_next/data/<buildId>/<page>.json` returns them as JSON.
- **GraphQL**: try an introspection query `{"query":"{__schema{types{name fields{name}}}}"}`; else collect operations from `js/` (`grep -o 'query [A-Za-z]*' js/*`).
- **WordPress**: `/wp-json/wp/v2/posts`, `/wp-json/` lists all routes. **Shopify**: `/products.json`, `/collections/<x>/products.json`.
- **Protected (Cloudflare/captcha/403)**: use the Playwright session itself (reuse `ctx.request` with its cookies), or a Bright Data/Firecrawl MCP tool if connected.

## Step 3 — Build the tool (pick what the user needs)
1. **API client** — refine `api_client.py` into a clean `requests` module: one function per endpoint, pagination loop, retries, typed outputs → CSV/JSON.
2. **Scraper** — if there's no API, write Playwright/BeautifulSoup selectors based on the DOM; prefer embedded JSON (`__NEXT_DATA__`, JSON-LD) over HTML parsing.
3. **Clone/inspiration plan** — stack, page structure, design tokens (colors/fonts from CSS), features list, 3rd-party services, and how to rebuild with our stack.
4. **Monitor** — wrap the client in a script that diffs results (prices, stock, new posts) and run it on a schedule.
Always test the tool once against the live site and show real output.

## Step 4 (optional) — Footprint of the site's brand/handles
After recon, if user wants brand footprint (own or authorized): check handles with sherlock/maigret/socialscan, dork search engines. Shortlist + exclusions: `references/osint-tools.md`.

## Rules
- Public/observable data only. No login bypass, no brute force, no exploiting vulnerabilities, no DoS — keep request rates low (≥1s between calls).
- If keys/secrets are found, report them to the user; do not use secret keys against the service.
- Respect robots.txt/ToS for scraping at scale; flag when a site forbids it.
- Keep output short: summarize the findings (stack, key endpoints, how to call them) in ≤15 lines, then deliver the tool.
