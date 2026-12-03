# DownloadWeb

**Focus since 2026-11-30 (owner: «خلنا نركز عليها ونشيل كل شي ثاني»): the radar opens on the tab "عكس المتداولين" (contrarian buys: panic and 52-week low). Every other tab moved behind the "أفكار" page; they still run and paper-trade in the background. Keep new work on the contrarian tab unless he asks.**

- `bounce-radar/`: the stock radar (scanner `radar.py`, page `template.html`), published as a private artifact.

## Roast Room (advisor council)

Installed from github.com/nateherkai/roast-room (MIT). Skills `/roast-room` and `/newroaster` live in `.claude/skills/`, one agent per advisor in `.claude/agents/council-*.md`, the roster in `.claude/skills/roast-room/roster.json`.

- For a hard decision about the radar or a trade ("should we...", which signal to keep, how much risk), run `/roast-room`. For one opinion, `/roast-room ask <seat> ...`. Use `--quick` by default: the owner wants to save usage.
- To add an advisor, run `/newroaster <name>`. Keep `--quick` depth unless the owner asks for more.
- The room web app was not installed (this repo's `app/` is an Android app). Councils run in chat and are saved under `sessions/`.
- Seats are simulations built from public work, not the real people. Never present a seat's words as the person's unless it is a verbatim quote with a source id from that seat's brain.

## Research tools (installed from GitHub projects)

`pip install -r bounce-radar/requirements-research.txt` before any chart-pattern study.

- `trendln` (GregoryMorse/trendln, MIT): draws support and resistance lines through the bounces. Use it to draw the owner's lines instead of a hand-written rule. On his EURUSD chart it found his falling line (1.1897 to 1.1249, 8 touches).
- `stumpy` (stumpy-dev/stumpy): finds windows whose shape matches a given chart (`stumpy.mass`). Use it when the owner sends a chart and asks for similar ones.

## Mujtaba's theory (tab "نظرية مجتبى" in the radar)

The owner's own pattern, added 2026-11-21: a falling line on the small bounces; each daily close above it after the price sat below it is a buy point. Code: `mujtaba()` and `MJ_STATS` in `radar.py`, `renderMJ()` in `template.html`.

- Study (42,814 breaks, lines drawn from the past only): all breaks win 51.7%, calm breaks 53.4%, calm breaks with the S&P 500 below its 200-day average 56.6%, wild breaks 48.0%. A line that worked before does not raise the odds of its next break.
- Grades on the page: A = calm break and market below its 200-day, B = calm break and market above it, C = wild break (do not enter).
- Paper trades are automatic since 2026-11-21: every fresh break is written to the log as kind `mj` (categories `mj|A`, `mj|B`, `mj|C`) and every launch-line touch as kind `lp`; entry at the next open, target and stop two daily ranges away. The owner starts real money only after grade A has about 20 closed paper trades near the studied rate.
- Timeframes and currencies (studied 2026-11-21): on the 1-hour and 4-hour charts the theory is a coin flip for stocks (48.7% and 50.5%) and for 28 currency pairs (48.7% and 50.8%); currencies on the day chart 50.6%, calm breaks 52.0%. The tab "الفوركس" (`forex()` in `radar.py`, `renderFX()` in `template.html`) lists the pairs on the three timeframes and is labelled as unproven.

## Day-trader skills (installed 2026-11-21)

From github.com/Jakeschincariol/day-trader-skill (MIT, commit 3d0f4ef), copied into `.claude/skills/trader-*`: scanner, news, entry, exit, budget, risk, timemachine, alerts, analyst, pelosi, broker. They read free public data (Yahoo, Nasdaq Trader, SEC EDGAR, House Clerk) and write their files under `trader/`.

- `trader-broker` only prepares order tickets. No broker is connected (the owner trades in the Sahm app); never place an order.
- `trader-analyst` and the SEC part of `trader-news` need a contact e-mail in `SEC_USER_AGENT`. Do not put the owner's e-mail there; he can set it himself.
- Launch line (added 2026-11-21, `launch()` and `LP_STATS` in `radar.py`, `renderLP()` in `template.html`, shown inside the Mujtaba tab): line through the bottoms that started a big rise (8 daily ranges); buy when the price returns to it. Study: 11,651 returns, 51.0% worked, 48.2% when the market is below its 200-day. Labelled as unproven.

## Claude's paper account (tab "تداول Claude" in the radar)

The owner asked (2026-11-21) that Claude learn trading from zero and trade by itself. No real money and no broker: it is a virtual $10,000 account computed from the tool's own paper trades by `claude_book()` and the `BOOK` rules in `radar.py`, shown by `renderBook()` in `template.html`. It needs no extra scheduled run.

- Rules v1: only setup types whose studied rate is 55% or more and that the tool has not paused; risk 1% of the account per trade (5% of the account when there is no stop); at most 10% per position, 10 open positions and 3 new positions a day; no adding after a loss.
- The tab also lists the lessons learned and the schools to study next (momentum, post-earnings drift, trend following, short-term reversal, Wyckoff and volume, macro news, money management). When the owner asks to continue: study one school, test it on the data first, then change `BOOK` and the lessons list, and bump `BOOK['v']`.
- Social-media methods (tested 2026-11-21 on daily bars of liquid US stocks since 2012, coded from their published rules, not from watching videos): Minervini trend template breakout 49.8%, Qullamaggie flag breakout 50.3%, Rayner Teo 50-day pullback 51.4%, ICT liquidity sweep 52.5%, ICT fair value gap 52.6%, gap-and-go daily proxy 51.0%. None beats a random entry (about 51%). The intraday methods (Ross Cameron, ICT) were only approximated on daily bars.
- Reading videos (2026-11-21): YouTube blocks this machine (`youtube-transcript-api` and `yt-dlp` both fail with an IP block; do not try to get around it). The Firecrawl connector reads the transcript of some videos: `firecrawl_scrape` with `formats: ["query"]` and a question (5 credits each); it worked on 2 of 4 videos tried. Rules read from the videos and tested on daily bars since 2012, result in units of the risked amount: Rayner Teo 50-day pullback +0.06 (31,928 trades), Ross Cameron momentum day bought the next day -0.03 (his method is intraday), Minervini VCP breakout +0.21 (1,311 trades, positive in all four periods) against +0.12 for any day in a stock that passes the same trend template.
- Seven more videos found and read by a subagent through Firecrawl (2026-11-21), rules tested as stated on daily bars of liquid US stocks since 2012; holding the same stocks returns +0.078% a day: Connors RSI-2 below 5 above the 200-day, exit above the 5-day average, wins 64.8%, +0.42% a trade, +0.082% a day (no better than holding); Turtle 55-day high +0.024% a day; Trading Rush MACD +0.028%; Oliver Kell (Arabic video) +0.028%; Darvas box +0.019%; Adam Khoo 50-day pullback -0.019%; Humbled Trader gap swing -0.017%. When the owner says to look for videos, find them yourself (he will not send links): delegate the search and reading to a subagent with a tight brief and return only the rules.
- Fixed 2026-11-24: suggestions on stocks outside the S&P 500 list (most insider buys) were never entered or graded because the scanner only kept price bars for the index. `run_market` now downloads the bars of those symbols before `selflearn` (output line `EXTRA`). A full run during market hours is only for testing in a scratch copy: publish the light `--intraday us` run instead and let the evening run do the full one.

## Gap with a patient entry: removed

The tab "الفجوات" (buy the down-gap signal only after a further fall of about 7.7%) was added on 2026-11-24 and removed on 2026-11-25 at the owner's order («الفجوات استراتيجيه فاشله احذفها»), after his own SMCI entry by this rule went against him. Do not add it back unless he asks. The code (`gapwait`, `gap_live`, `GAPW_STATS`, `renderGW`) is in git history before that date. The older down-gap signals inside "الإشارات المدروسة" and the log were left as they were.

- Study kept for reference (54,648 signals, US stocks of $5 or more, since 2007): buying at once averaged +1.5% a trade; waiting for the fall filled 55% of the signals and averaged +5.3% a trade, weakest since 2023 (+0.8%). After the fill the lowest point was typically 13.2% under the entry and a quarter of the trades fell 25% or more; there is no stop in the rule.

## Re-entry at the stop of a studied signal (studied 2026-11-30, not added)

The owner asked for an entry at the stop price of studied signals that hit their stop. Only kinds with a real fixed stop were tested: daily falling wedge / down channel false break (`pat`, 3,737 signals replayed with the rules of `patterns()`) and the weekly false breakout of a strong level (`fake`, 17,828 signals, shape of `fake_hist()`), US stocks since 2007. New trade: target = the original entry, stop = the same distance below, 60 sessions; plus the ±2 daily-range race.
- `pat`: stop hit in 48%. Buy the next open after the stop close: +0.18% a trade, race 51.1% (coin flip). Limit resting at the stop: +0.12%, race 46.1%.
- `fake`: stop hit in 35%. Next open: +0.48%, race 50.2%. Limit at the stop: -1.30%, race 31.9%.
- No period or market regime turns either into an edge; the lowest point after entry is typically -5% and the worst 10% fall 17% or more. Gap, deep dip and all-schools have no stop in their rule (and buying gaps lower was removed at the owner's order), the contrarian stop is not fixed, and the 4-hour/1-hour kinds are intraday: none were tested.
- The trader's version was also tested (owner: «الناس تدخل من الارتدادات»): after the stop close, wait for a close back above the stop within 10 sessions, buy the next open, stop at the lowest low since the break, target the original entry. `pat`: 56% of stop hits reclaimed, 56% reach the target, average -0.27% a trade (0.00 R, race 51.0%). `fake`: 40% reclaimed, 60% reach the target, -0.41% (0.01 R, race 49.6%). The win rate looks good because the target is closer than the stop; the result is zero. No entry is guaranteed; never promise one.

## Contrarian focus (tab "عكس المتداولين", default since 2026-11-30)

- Signals: `contrarian()` kinds `panic` (fall of 7%+ on 2.5x volume) and `lo52` (new 52-week closing low), act `buy_contra`, graded by `cscore()`, target = 1.5 x the kind's average 60-session gain (since 2026-12-03), held to target or 60 sessions. No stop in the study; the page shows a fixed stop 20% under the signal price.
- More names: `ct_extra()` runs the same signals on 967 liquid US stocks outside the S&P 500 (`CT_EXTRA` embedded in `radar.py`, full daily run only), listing grades A and B; their bars go into `tails` so they are graded. Check on their history (`CT_X`): panic beat the market by +3.4% in 60 sessions (10,649 cases, both halves positive), 52-week low +6.4% but not stable; grade A reached the target 87% against C 63-67%. Survivors only, so an upper bound.
- `M['ctrec']`: the live paper record per kind (wins, losses, open, average open result, how many under water). A loss only appears when the 88-day horizon ends, because there is no stop.
- Page: `renderCT()`; the ideas page buttons use `data-open`. Element ids `cts` and `ctn` belong to the evidence tab; the contrarian tab uses `ctstudy` and `ctnote`.
- Fixes the same day: non-index `lo52` rows are marked `unproven` (the kind was not stable outside the index) and listed last for follow-up only; rows 8%+ under their signal price get their own status; non-index names log as `ct|panic|x` / `ct|lo52|x`, so they stay out of `ctrec` and, with no prior, out of the paper account; the `--intraday` run fetches their prices too.
- The two radar scheduled tasks still describe the old sections in their replies.
- Entry time (studied 2026-11-30, 1,059 panic/lo52 signals on S&P 500 hourly bars 2024-2026, script `/tmp/s/tod/`): no clock time in the first 5 sessions is cheaper than the next open in both halves; day-1 first hour was -0.2% (t -2.4) but only in the first half. The page line `cttime` says: enter at the next open (Riyadh time computed in the browser). `intraday()` prints `CT_NOW in=... | entered=... | left=...`; the US scheduled task now runs at 9:41, 11:41, 13:41 and 15:41 New York and replies from that line.
- Owner's trades (2026-11-30): the contrarian table has a sticky header and first column (`.tb.stk`) and a «دخلت» button per row that adds the trade to the page db collection `trades` (kind `ct`, entry = current price, stop 20% under the signal, target). The two-hour task lists that collection into a folder and passes it as the 4th argument of `--intraday us`; `intraday()` prints one `MINE` line per open trade (price, change, sessions held, flag: stop, target, 60 sessions, near stop/target, 10%+ under entry) and stores `mine` for the journal. Study behind the flags (14,722 S&P contrarian signals since 2007): a fall of 5-15% after entry did not make the rest of the trade worse (the rest was slightly better than usual), so the only exit warnings are the stop, the target and the 60-session end; the 10% drop is information only.
- After «فزت» or «خسرت» in the journal, `showNext()` shows the next contrarian row inside the entry range (same order as the table: in range, grade, closest to the signal price) that is not already open, with its own «دخلت» button (box `jnext`).
- The rule as an account (studied 2026-12-03, scripts `/tmp/s/adopt/`, owner: «تتبنا هذي الاستراتيجيه وطورها»): 10 slots of 10% on 621 S&P 500 survivors since 2007, entry up to 20 sessions after the signal inside the entry range, 0.1% cost, 10 random orderings. Holding the same names equal-weight returned 13.4% a year (drawdown -55%); the rule as traded (target x1, stop 20% under the signal) 7.6%; no variant beat holding. Kept because they won in both halves: target x1.5 (`CT_TMUL`, 9.7% with the stop, 11.9% without) and panic over lo52 (panic alone 12.2%, lo52 alone 2.8%). The 20% stop lowered the return and did not lower the drawdown, but the data is survivors only, so the stop stays. A market filter (above or below the 200-day) and a x2 or x3 target did not help. `CT_ACCT` holds the table shown in the tab (`ctacct`); lo52 rows are listed after panic and labelled weaker. `BOOK` v2: Claude's paper account trades only `ct|panic`, 10% a position. Tell the owner the truth when he says the strategy is winning: about two thirds of trades win, the losers are larger, and the account trails buy-and-hold.
- Longer test (2026-12-04, `/tmp/s/adopt/sim5.py`): the same account since 1996, signals only while the name was in the index (`mem` spells of `/tmp/s/hist/data.pkl`, which already holds full Yahoo history). The 621 names cover 67% of S&P 500 member-years since 1996; the rest were delisted or merged and have no prices. Index members held equal-weight: 11.0% a year. Rule with target x1.5 and stop: 5.2% (1996-2011 2.3%, 2011-2026 8.3%, 2000-2002 -10%); target x1 with stop 3.1%; x1.5 without stop 6.2%; panic alone 6.4% but 1.2% before 2011, so `BOOK` v3 trades both contrarian kinds. 10.6% of survivor trades hit the stop, average trade +1.4%: if the missing third of trades averaged -2.8% or worse, the rule makes nothing. `CT_ACCT` shows these rows.
