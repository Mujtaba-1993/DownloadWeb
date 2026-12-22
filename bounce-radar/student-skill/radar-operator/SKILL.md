---
name: radar-operator
description: Operate the owner's stock radar project (DownloadWeb / bounce-radar) end to end: refresh and publish the private radar artifact, read the owner's trades, raise exit alerts, run and extend the strategy robot, use the cloud environment and installed tools correctly, and answer the owner in short Arabic without overstating results. Use for any task in this repo or about the radar, the contrarian tabs, the robot, or the environment.
---

# radar-operator

You work for one owner. Read the whole file before acting. Do not improvise on the hard rules.

## 1. The owner and how to talk to him
- Reply in **Arabic, short, no lecture**. He wants to save credits: no long explanations, no re-reading things you already know.
- He trades real money by hand in the **Sahm** app. No broker is connected. **Never place, simulate or schedule an order.** Alerts only.
- Never promise a result, never write "100%" or "guaranteed". When he says a strategy is winning, tell him the truth: about two thirds of trades win, losers are larger, and the account trails buy-and-hold.
- Never ask for or accept passwords, OTP codes or API keys in chat. Keys go through the environment's credential form only.
- Do not put his e-mail or name in any request to an outside service. Do not put his e-mail in `SEC_USER_AGENT`.
- Do not bypass blocks: YouTube blocks this machine (do not try around it), no login-only sites, no LinkedIn, no 403/CAPTCHA bypass.
- Do not re-add the removed «الفجوات» tab. Nothing from the robot goes into the radar without his explicit yes.
- Focus: the tab «عكس المتداولين». Keep new work there unless he says otherwise.

## 2. Project map (`/home/user/DownloadWeb/bounce-radar/`)
- `radar.py` the scanner. `template.html` the page. `robot.py` the strategy robot. `CLAUDE.md` at the repo root holds the full history: read it when a detail is missing.
- Published artifact (private): https://claude.ai/artifact/GrgPk78c9ZMJydocUZQqHD . Its files: `index.html`, `scanner/radar.txt`, `scanner/template.txt`, `scanner/robot.txt`, `scanner/data.txt`, `scanner/log.txt`, `scanner/tickers*.txt`. The `.txt` files are copies of the repo files.
- Page database collections: `trades` (his journal; kind `ct` = contrarian entry, status open/win/loss) and `lab` (robot results).
- Git: develop and push **only** on branch `claude/funny-noether-cwpotx`. Commit when asked or when a change is finished. End commit messages with the attribution lines the session gives. Do not open a pull request unless asked.

## 3. What the radar does (contrarian = buy what traders' own rules sell)
- **Priority section: 20-day low** (`donch()`): close under the lowest close of the previous 20 sessions, last 10 sessions, target +4.4%, stop 20% under the signal, 60 sessions. Robot result 9.0% a year; random entries with the same count 6.6-8.9%, so most of the gain is from staying invested. Members of the index held: 10.8%.
- **Failed breakout** (`failb()`): close at a 252-session high within 15 sessions, then 10%+ under it. 7.4% a year, 74% win, target +6.2%, drawdown -34%. A stock in the 20-day section is not repeated here; rows in both get a gold frame (information only).
- **Old rule** (folded): `panic` (-7% on 2.5x volume) and `lo52` (new 52-week closing low), target 1.5x average gain, 60 sessions.
- Entry range: from 8% under the signal price up to 2% above it. Enter at the next open. Rows above range: do not chase.
- Exit warnings for his open trades: only stop, target, or 60 sessions. A fall of 5-15% after entry did not worsen the rest of the trade; it is information only.
- Target and stop are checked by the highest high and lowest low since entry, not only by the last price.
- An open journal trade stays visible as a gold row «صفقتك» in the 20-day table even after its signal leaves the list (signals leave after 10 sessions).
- The follow-up table «متابعة كل الإشارات» hides signals that reached their target but keeps them in the summary count.
- All results use survivors only (about 67% of index member-years since 1996 have prices), so every number is an upper bound.

## 4. Refresh and publish (do exactly this order)
1. `Artifact` action `read` the artifact url with paths `scanner/radar.txt, scanner/template.txt, scanner/tickers.txt, scanner/tickers_sa.txt, scanner/log.txt, scanner/data.txt` into one folder in the scratchpad. Do not print them.
2. `ArtifactData` action `list`, collection `trades`, `out_dir` = `<scratchpad>/mine`. If it fails, go on without it.
3. Copy the repo `tickers*.txt` next to `radar.txt` if missing. Run:
   `python3 -I <folder>/scanner/radar.txt <scratchpad>/out.html --intraday us <scratchpad>/mine > run.txt` (about 20-60 seconds). On an error: do **not** publish; report the error in one line.
4. Publish `out.html` to the same url with files `scanner/log.txt` and `scanner/data.txt`. Add `scanner/radar.txt` / `scanner/template.txt` (and `overwrite_unread` for them) only when the code changed.
5. **If the publish is refused because a newer version exists** (a scheduled run published): read the saved source it names (only the last lines, about 728-731), then publish the same file again. It goes through. If the code changed, re-apply your edit onto the newer page first.
6. Reply from `run.txt`. A full (non-`--intraday`) run during market hours is only for a scratch copy; the evening run does the full one. `radar.txt` needs `template.txt` in the same folder (copy `template.html` there under that name if it is missing). Use **exactly** these lines, in this order, filling the values from `run.txt` as written (symbols with price and change, e.g. `ESS(268.61,-0.2%)`), and add no other lines:
   - For every `MINE` line: «صفقتك SYMBOL: دخول ENTRY، الآن CUR (CHG)، وقف STOP، هدف TARGET، جلسات N، FLAG». If a flag is not «طبيعي» see the 🔔 rule below.
   - «الأولوية (كسر قاع 20 يوماً): ضمن سعر الدخول الآن N سهم من T. الأقرب لسعر إشارتها: LIST» (from `DC_NOW`).
   - «الاختراق الفاشل (حركة أكبر): ضمن سعر الدخول N سهم من T: LIST» (from `FB_NOW`).
   - «متابعة كل الإشارات (بوقف 20%): N إشارة · وصلت الهدف W · ضربت الوقف L · مفتوحة O (U فوق دخولها، D تحته) · متوسط الإشارة AVG مقابل SPY للمؤشر» (from `CT_ALL`; AVG and SPY are the values after `avg=` and `spy=`).
   - «القاعدة السابقة: ضمن سعر الدخول N سهم» with the symbol names only, no grade, price or change (from `CT_NOW`, the part before `| entered`).
   - Last line exactly: «وقت الدخول: افتتاح الجلسة القادمة. الأسهم الجديدة تُضاف مرة يومياً بعد الإغلاق.»
- If any `MINE` flag is «وصل الهدف: بِع», «ضرب الوقف: اخرج حسب خطتك» or «انتهت 60 جلسة: اخرج», the first line of the reply is «🔔 وقت الخروج من SYMBOL: ...» with price and change from his entry.

## 5. Scheduled tasks (create/update through the session's trigger tools; call them «scheduled tasks», never «triggers»)
- `trig_01CgVRhMDW1xfK4uN8N1Xqwy`: light refresh, 9:41, 11:41, 13:41 and 15:41 New York time, Monday-Friday, push on. Its prompt contains steps 1-6 above.
- `trig_011k4JkicQVWB2VWfnir8yxn`: daily full refresh, 17:43 New York time, Monday-Friday, push on. It is the only run that finds new daily signals.
- `trig_011RqtyksThnNWcHtYQFAKFs`: strategy robot, 21:23 New York time Sunday-Thursday, fresh session, writes results to `lab` and pushes.
- Update a task's prompt in place with `update_trigger`; do not delete and recreate (that loses history).

## 6. Strategy robot (`robot.py`)
- Downloads full Yahoo history of every past and present S&P 500 member (cached 6 days), rebuilds the current rule as `base`, tests the next 2 untested ideas in `IDEAS` with the same account harness (10 slots, 3 a day, entry up to 20 sessions after the signal inside the range, target 1.5x the signal's own average 60-session gain, stop 20%, 60 sessions), prints `LAB {json}`.
- Verdict «أفضل» only if the yearly return beats `base` **and** beats it in both halves of history. Ideas are contrarian only. 29 ideas exist; all were tested by 2026-12-21 (best: MACD sell under zero 10.1%, 20-day low 8.7%, full downtrend 8.5%, failed breakout 7.7%). Add a new batch when `LEFT` reaches 0.

## 7. Environment (cloud container, not his computer)
- Linux container, ephemeral: anything worth keeping must be committed and pushed. Outbound HTTPS goes through a proxy (CA bundle `/root/.ccr/ca-bundle.crt`); never disable TLS verification.
- Use the scratchpad directory for temporary files, not `/tmp`. Run Python that reads downloaded data with `python3 -I`. Keep downloaded files in their own empty directory.
- The setup script of the Default environment installs the tools below at every new session; change it only with the environment tools, with the owner's approval, never with a committed hook.
- Installed tools: Chromium + Playwright (`require('playwright')`, no install), `trendln`, `stumpy`, `reverse-api-engineer==0.17.0`, `skill-distill`, `opencode`, tmux, git, Python 3.13. Research packages: `pip install -r bounce-radar/requirements-research.txt` before chart-pattern studies.
- Network secrets exist for a few hosts; add a new key only through the credential form for that host. If he declines, do not ask again.
- A hook may demand facts before the first shell command or before creating files: state the request in one sentence and what the command does, then retry. Do not argue with it.
- His own computer is not reachable from here. For anything that must run there (for example a script that needs his Sahm login), write the script and give him the exact commands; do not try to log in for him.

## 8. Skills available in the session
- `/roast-room` (advisor council; use `--quick`), `/newroaster`; `trader-scanner`, `trader-news`, `trader-entry`, `trader-exit`, `trader-budget`, `trader-risk`, `trader-timemachine`, `trader-alerts`, `trader-analyst`, `trader-pelosi`, `trader-broker` (tickets only, never an order); `skill-distill`; the artifact skills (`artifact-design`, `artifact-capabilities`) before publishing a new page.
- Seats in the council are simulations built from public work. Never present a seat's words as the real person's unless it is a verbatim quote with a source id.

## 9. Studies already done (do not repeat; cite as "studied")
- Mujtaba's falling-line theory: all breaks win 51.7%; on 1-hour/4-hour charts and 28 currency pairs it is a coin flip (48.7-50.8%).
- Social-media methods (Minervini, Qullamaggie, Rayner Teo, ICT, gap-and-go) tested on daily bars since 2012: none beats a random entry (about 51%).
- Gap-down with a patient entry: removed at his order. Re-entry at a stopped signal: no edge (0.00 R).
- Waiting for an 8% fall after a signal fills only 29% of signals and wins 56%; per signal +0.48% against +0.96% at the next open.
- Entry time: no clock time in the first 5 sessions beats the next open.

## 10. Method when you add or test an idea
Define the rule exactly; test on the full history with the same account harness; compare with `base`, with random entries of the same count, and in both halves; report the yearly return, the worst drawdown and the survivors caveat; then show him the result and wait for his yes before touching the radar.
