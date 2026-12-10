import json, pandas as pd
P = json.load(open("/home/user/nbadata/exec_cache/report_parts.json"))
H = json.load(open("/home/user/nba/results/exec/headline.json"))["headline"]
txt = f"""# Execution-model re-run of the NBA lock-harvest backtest (millisecond infrastructure)

**Sensitivity study, not a new out-of-sample test.** All months (DEV + VAL + HOLD, 2025-10-21 .. 2026-12-08) are used; HOLD was already evaluated once and the walk-forward grid/selection was designed on these months. The grid, the monthly
expanding-window selection rule and the frozen engine/models are *unchanged* (`src/strat`, `src/wf` imported, not modified); only the execution/cost layer changed (`src/exec/`). Sharpe figures have a standard error of roughly +-0.9 (263 days).
Facts behind the cost model, with citations: `EXECUTION_FACTS.md`. Chart: `NBA_EQUITY_MS.png`.

## 0. Bottom line

* **Platform delay exists and was 3 s for most of the sample.** Polymarket's sports markets carry `secondsDelay` ("Delay, in seconds, before a newly placed marketable order can match"): **3 s** for games 2025-10-21..2026-04-05 (19,049 of our markets), **1 s** for 2026-04-05..2026-05-14 (2,872), **0 s** from 2026-05-12 on, including the whole 2026-27 season (27,376).
  It is added to d row by row. Because lock opportunities persist for seconds (median first qualifying print is 7 s after the signal), it costs little: headline Sharpe 5.7 with the delay vs 5.8 without (d=1).
* **Headline (d = 1 s + platform delay, first-print fills, per-market fees, +0.5c slippage, 5-share minimum + tick rounding enforced, fills <= $0.02 excluded, walk-forward selection):**
  **{H['n']:,.0f} trades ({H['trades_per_day']:.1f}/day), {H['c_per_share']:.2f} c/share after fees, win rate {100*H['win_rate']:.1f}%, daily Sharpe (x sqrt200) {H['sharpe200']:.2f}, ${H['pnl_per_day']:.1f}/day at the $50 cap.**
  Compounding at f = 0.25 capped by the real printed book: **$100 -> ${H['c100_final']:,.0f} ({H['c100_geo_pct_day']:.2f}%/game day geometric, max DD {H['c100_max_dd_pct']:.0f}%)**, $1k -> ${H['c1000_final']:,.0f} ({H['c1000_geo_pct_day']:.2f}%/day, DD {H['c1000_max_dd_pct']:.0f}%),
  $10k -> ${H['c10000_final']:,.0f} ({H['c10000_geo_pct_day']:.2f}%/day, DD {H['c10000_max_dd_pct']:.0f}%).
* **Versus the d = 15 s walk-forward in `NBA_EQUITY_FINAL.png`** (replicated exactly by this code: 3,831 trades, 1.82 c/share, Sharpe 1.98, $100 -> $8,976, 1.72%/day, DD -28%): Sharpe 2.0 -> **5.7**, growth 1.72 -> **2.22 %/day**, final $8,976 -> **${H['c100_final']:,.0f}**, trades/day 14.6 -> **23.5**, c/share 1.8 -> **3.2**; but max drawdown is worse (-28% -> **{H['c100_max_dd_pct']:.0f}%**) and up-days 84% -> 81%.
* **Capacity, not speed, is still the cap on growth.** The median signal has only ~$43 of fillable book at <= limit (bankroll where a 25% stake stops fitting: p25 ${H['capbind_cap_p25']:,.0f}, **median ${H['capbind_cap_med']:,.0f}**, p75 ${H['capbind_cap_p75']:,.0f}); {H['c100_book_bound_pct']:.0f}% / {H['c1000_book_bound_pct']:.0f}% / {H['c10000_book_bound_pct']:.0f}% of stakes are book-bound at $100 / $1k / $10k.
  Geometric growth therefore falls from {H['c100_geo_pct_day']:.2f}%/day at $100 to {H['c10000_geo_pct_day']:.2f}%/day at $10k; dollar P&L keeps rising (~$40k over the sample at $10k).
* **Reading the d-axis:** speed matters a lot between d = 15 and d = 1-3 (Sharpe 3.0 -> 5.8 for fixed C2; 1.2 -> 2.3 %/day), but d = 1 is the best case: ESPN's wallclock is when ESPN *logged* the play, the feed's publication lag is unknown, and tape timestamps are Polygon block times (print time lags match time by roughly one block). A realistic fast-but-not-perfect setup is d = 3-5 (Sharpe 4-5).
* **Caveats that dominate:** no historical order books, no queue position / competition for the same liquidity, unknown ESPN lag (section 8). The model is optimistic on competition and pessimistic on immediacy (a real FAK order would hit asks resting at arrival instead of waiting for the next print).

## 1. What the execution model does (differences from `src/wf`)

| item | walk-forward (d=15) | this study |
|---|---|---|
| reaction delay | d = 15 s | d in {{1,2,3,5,10,15}} s **plus** the market's own `secondsDelay` (3/1/0 s; EXECUTION_FACTS section 2) (rows "no platform delay" omit it) |
| fill 'first' | first real print in our direction with ts >= signal+1 s, <= limit, <= 50% of print, TTL 20 s, $50 cap, 1 fill per market-side, pre-buzzer only | **unchanged** |
| fill 'sweep' | - | all prints in our direction with ts in [signal+1, signal+2] s, price <= limit (and > $0.02 in the headline variant), 50% of each print, volume-weighted price, until the $50 cap is spent, 1 fill per market-side |
| limit | p_side - edge | rounded **down to the market tick** (0.001 / 0.01) |
| min order | none | **>= 5 shares** (Gamma `orderMinSize` = 5 on all markets); fills below it are not fills (the next signal may fill instead); shares floored to 2 dp |
| fee | max(market rate, 3%) | **per-market** `fee_rate` (Gamma-verified); 3% floor only where the market has *no fee fields* (pre-2026-03-30, where the platform charged 0); `zero_fees` markets = 0; fee = shares x rate x p(1-p), rounded to 5 dp. Rows with the old max(.,3%) convention ("fee B") and flat 5% (today's sports schedule, "fee C") are in section 5 |
| slippage | 0 / +1c / +2c | +0 / +0.5 / +1 / +2 c on the fill price (limit test unchanged, as in the frozen engine) |
| odd prints | post-filter in a sensitivity row | **headline excludes fills with print price <= $0.02** (first-print: trade dropped, selection unchanged = the `NBA_EQUITY_FINAL` convention; sweep: such prints are ignored). Sensitivity rows include them / re-do the selection without them |
| selection | expanding window on d=15 fills | **same rule, re-run inside every scenario** on that scenario's own fills (training Sharpe at the $50 cap, >= 50 training trades, ties -> c/share); first test month 2025-11 |
| compounding | f = 0.25, book cap = 50% of prints <= limit in 10 s, settle at last play + 600 s | same (`src/strat/compound.py` logic copied into `src/exec/xwf.py` to add the 5-share minimum; sweep fills use the 2-s window book) |

**Validation of the machinery:** with d = 15, no platform delay, no tick/min-size rules and fee B the new engine reproduces `WF_REPORT.md` exactly (3,844 trades, 2.72 c/share, Sharpe 2.59, P&L $1,976.09, max DD -$492.51; compounding $100/$1k/$10k -> $12,210.54 / $14,584.30 / $26,222.08, identical to section 4 of that report) and
`NBA_EQUITY_FINAL` (ex <= $0.02: 3,831 trades, 1.82 c/share, Sharpe 1.98, $100 -> $8,976.19, 1.72%/day). Fills of three configs match `results/wf` grid fills row by row (same market, side, print index, shares, price). See also the three raw-tape hand-checks in section 9.

## 2. Headline

Headline row = `first_d1_plat`, slip +0.5c, fee A, min-size/tick on, <= $0.02 excluded, walk-forward selection (chosen config: `L_ALL6_p0.95_e0.01` in 9 of 11 test months; see section 6).

| metric | value |
|---|---|
| trades / per day | {H['n']:,.0f} / {H['trades_per_day']:.1f} (263 game days, from 2025-11-01) |
| c/share after fees and slippage | {H['c_per_share']:.2f} |
| win rate | {100*H['win_rate']:.1f}% |
| Sharpe (daily, x sqrt200 / x sqrt252) | {H['sharpe200']:.2f} / {H['sharpe252']:.2f}; game-clustered t = {H['t_game']:.1f} |
| P&L at $50 cap | ${H['pnl']:,.0f} (${H['pnl_per_day']:.1f}/day); ex top-10 games ${H['pnl_ex_top10']:,.0f}; worst game ${H['worst_game']:,.0f} |
| compounding $100 / $1k / $10k (f = 0.25, book-capped) | ${H['c100_final']:,.0f} / ${H['c1000_final']:,.0f} / ${H['c10000_final']:,.0f}; geometric {H['c100_geo_pct_day']:.2f} / {H['c1000_geo_pct_day']:.2f} / {H['c10000_geo_pct_day']:.2f} %/day; max DD {H['c100_max_dd_pct']:.0f}% / {H['c1000_max_dd_pct']:.0f}% / {H['c10000_max_dd_pct']:.0f}% |
| up days ($100 path) | {H['c100_up_days_pct']:.0f}% |
| effective delay of the 6,173 trades | d = 1 s + D: D=3 s for 2,899 trades, 1 s for 498, 0 s for 2,776 |
| fill timing | median first qualifying print 7 s after the signal (25%: 3 s, 75%: 13 s, 90%: 18 s) |
| by type | total 2,473 trades 3.40 c/sh; spread 2,271 / 2.79; moneyline 1,019 / 2.45; 1H total 270 / 9.25; 1H spread 108 / 6.01; 1H ML 32 / 5.44 |
| by world | DEV 4.09 c/sh (754 trades), VAL 3.32 (1,315), HOLD 3.01 (4,104) |
| losers | 223 of 6,173 (3.6%); avg loss -$26.3 vs avg win +$1.85 at the $50 cap (pick-up-nickels profile: one extra 1.5 pp of losers erases most of the edge) |

`NBA_EQUITY_MS.png` plots the $100 compounded path (log y, off-season removed).

## 3. Full results - first-print fill model (the frozen fill rule)

All rows: walk-forward selection, per-market fees (A), min-size/tick on, <= $0.02 excluded. "Platform delay D" = the market's own `secondsDelay` is added to d (headline condition). Full numeric tables incl. every column: `exec_main.csv`.

### 3a. With platform delay D (3/1/0 s)  [headline condition]
Trade statistics:

{P['first_plat_trade']}

Compounding (f = 0.25, capped by real book, min 5 shares), with the bankroll at which capacity binds (book $ per signal / f):

{P['first_plat_comp']}

### 3b. Without platform delay (what a market with `secondsDelay` = 0 looks like; the whole 2026-27 season), slip +0.5c only
{P['first_nopl_trade05']}

{P['first_nopl_comp05']}

## 4. Full results - sweep fill model (all prints in the first 2 s after the signal, <= limit, 50% of each, vwap)

The sweep takes more of the book in one go but only looks 2 s ahead (the first-print model waits up to 20 s for a print), so it trades 2-3x less often; per-share edge is higher, compounded growth lower.

### 4a. With platform delay D
{P['sweep_plat_trade']}

{P['sweep_plat_comp']}

### 4b. Without platform delay, slip +0.5c only
{P['sweep_nopl_trade05']}

{P['sweep_nopl_comp05']}

Notes: (i) the walk-forward re-selects configs inside every row, so consecutive rows follow different config paths and are not monotone in d or slip (e.g. d = 10 vs 15) - the fixed-config table below removes this noise; (ii) the d = 15 'first' row here ({'+'}min-size/tick/platform D) is **not** the old d = 15 result: the 5-share minimum alone removes 45% of the old d = 15 fills (their 50%-of-print size is < 5 shares).

## 5. Fixed frozen configs across d (no selection noise; first-print, +0.5c, fee A, <= $0.02 excluded)

With platform delay:

{P['fixed']}

Without platform delay:

{P['fixed_nopl']}

The delay curve is smooth and monotone for the fixed configs: C2_LOCK_ALL goes from Sharpe 5.8 / 2.3 %/day (d=1) to 3.0 / 0.8 %/day (d=15); C3_EXACT (model-free settled states) is the most speed-robust (Sharpe 7.2 -> 3.1, drawdown < 12%).
Platform delay D costs 0.0-0.3 Sharpe at d = 1-3.

## 6. Sensitivities around the headline

{P['sens']}

Reading: slippage is the largest swing (0 -> +2c: c/share 3.6 -> 2.3, $100 growth 2.27 -> 1.88 %/day); fee schedule is second-order (0.1-0.45 c/share even at 5%); including the <= $0.02 prints *raises* the headline (3.97 vs 3.21 c/share) - the exclusion is a haircut, not a lucky filter;
turning the 5-share minimum/tick rules off would add 40% more trades (8,651) but they are tiny fills (lower c/share, 2.85); locking capital until the real market close (2.2 h before May 2026) barely matters because the book, not cash, binds.
The block-time adjusted row (d = 3 + D) is a more conservative reading of the same model: Sharpe 5.0, 2.26 %/day with a smaller drawdown (-25%) - the drawdown figure moves a lot with the selection path.

### Month by month (headline path)

{P['months']}

By regime: 2025-26 months (Nov-Jun; fees 0-3%, D = 3/1/0) 3,877 trades, 4.09 c/share, Sharpe 7.4; **2026-27 months (Oct-Dec 2026: D = 0, fee 5% / 0% in Oct)** 2,478 trades (40/day), 2.05 c/share at a flat 5% fee, Sharpe 4.2 over only 62 days (t = 2.6; Nov-2026 alone earned 1.44 c/share on 1,603 trades).
The edge per share has roughly halved in the current season while the number of qualifying trades per day doubled; the regime shift, not the fee, is the main change.

## 7. What changed vs the d = 15 walk-forward, in plain terms
1. **More opportunities captured**: at d = 1 the strategy reaches 23.5 trades/day vs 14.6 (first qualifying print arrives before the quote is repriced or hit by others).
2. **Higher per-share edge** (3.2 vs 1.8 c) because the fills occur at earlier, more stale prices.
3. **The 3-s platform delay is nearly irrelevant** to this strategy (Sharpe -0.1), unlike what it would be for a latency-race strategy.
4. **5-share minimum and tick rounding remove ~29% of candidate fills** (8,651 -> 6,173 trades at d = 1) - tiny prints.
5. **Fees**: per-market schedule is 0 before 2026-03-30; 3% to 2026-06; 5% from 2026-07-10. At lock prices the fee is 0.1-0.45 c/share - small next to 3 c edge but **not** negligible at the 1.4 c/share months.

## 8. What is still NOT modelled

1. **Queue position and competition for the same liquidity.** We assume that the first print after our order (or the next 2 s of prints) is available to us at 50%. In reality faster bots, reading official or courtside feeds, hit stale asks first; the prints we see are what was left after them, and our order sits in a queue behind orders that arrived earlier. Optimistic; unquantifiable without order-level timestamps.
2. **No historical order books** (Polymarket has no historical book API; the fills tape holds only executed prints). Consequences: we cannot see resting asks that were never hit (conservative: a real FAK would fill at arrival, not at the next print, and could take more than 50%);
   we cannot see makers pulling quotes in reaction to the same play ("last look") (optimistic); we assume print price = our price (no book walk, no price improvement); capacity = 50% of printed volume in a window, not displayed depth.
3. **ESPN feed lag is unknown.** `wallclock` is when ESPN *logged* the play (1-s resolution, bursty in 2026-27: 34% of consecutive plays share a second). The time from that stamp until a client can read it (publish + CDN + our polling) is not measured; it adds to d. d = 1 is therefore a lower bound; d = 3-5 is a more plausible fast setup, d = 10-15 an ordinary one.
4. **Block time vs match time.** Print timestamps are Polygon block times; the match happened earlier (about one block, ~2 s). A print stamped >= signal+1 may have matched before our order would have arrived, so first-print fills are optimistic by up to ~1-2 s (equivalent to adding ~2 s to d: compare the d = 3 rows).
5. **Held orders.** During the platform delay an order "is pending and cannot be canceled" and is re-checked when the hold expires ("`unmatched`: placed on the book after the delay expired without a match"); a limit-protected FAK should be killed rather than rest, but behaviour under fast repricing was not observed.
   The price we would get at expiry is whatever the book offers then (model: next print, <= limit).
6. **Price impact / adverse selection of our own fills**, other takers reacting to our prints, and the fact that at $500+ stakes (book-bound compounding) we would be the liquidity others see.
7. **Correlated same-game exposure.** Up to ~10 markets per game are signalled at once and each stake is 25% of equity: worst game -$215 at the $50 cap, max drawdown -43% at $100. Position limits per game are not modelled (they would lower both growth and drawdown).
8. **Resolution risk and lock-up:** UMA disputes, last-fair-market-price resolutions, postponed/suspended games (bad-sync games are excluded from the data, not traded through); capital locked ~2.2-2.8 h per game until May 2026 and ~20 min since (sensitivity row only); selling winners early for ~0.99 is not modelled.
9. **State-data integrity:** the ESPN corpus applies a 'score repair' step and uses the final play list; this study did not re-audit whether any repaired value was unavailable in real time. Model fit is pre-2025-26 only (frozen), so no model look-ahead, but feed corrections are a possible mild leak.
10. **Tick size changes mid-market** (a 0.01-tick market can switch to 0.001 near extremes): the stored tick is used and limits rounded down (conservative on the 223 affected markets).
11. **Operational:** API/matching-engine restarts (post-only mode), rate limits (irrelevant at ~25 orders/day), geo/compliance constraints, taker rebates (not modelled), gas (relayer-sponsored), withdraw/convert cost (< 10 bp).
12. **Statistical:** one path, 263 game days (Sharpe SE ~ +-0.9), 16-config grid, HOLD months already used once; the walk-forward adds a selection step that, on the old d=15 data, did not beat fixed C1 - the same is partly true here (fixed C2 at d=1: Sharpe 5.8, 2.27%/day; headline 5.7, 2.22%/day).

## 9. Hand-checks (3 random headline trades vs raw tape + ESPN plays)

{open('/home/user/nba/results/exec/handchecks.md').read()}

In each case: signal = ESPN play wallclock + d (1 s) + `secondsDelay` of that market (printed), the first raw print in our direction at ts >= signal+1 is the recorded fill (independent scan `matches: true`), shares = min($50/price, 50% of the print), the fill precedes the game's last ESPN play, and the outcome matches `yes_final`.

## 10. Files / reproduction

* `src/exec/fetch_delay.py` - Gamma `secondsDelay` / fee / tick / min-size fields for all 49,297 markets -> `/home/user/nbadata/exec_cache/market_delay.parquet`.
* `src/exec/xengine.py` - engine (first-print, sweep, tick/min-size, capacity); `parity.py` - exactness check vs the WF grid; `run_sims.py` (3 workers) -> `add_capacity.py` -> `run_report.py` (+ `run_fixed.py`, `build_tables.py`, `handcheck.py`, `make_chart.py`, `write_report.py`).
* `xwf.py` - walk-forward selection, statistics, compounding with the 5-share minimum. Outputs: `exec_main.csv` (all 192 (model, platform-delay, d, slip) rows incl. compounding), `exec_sens.csv`, `exec_fixed.csv`, `exec_months.csv`, `headline_trades.csv`, `headline_equity_100.csv`, `headline.json`, `NBA_EQUITY_MS.png`, `handchecks.md`, `EXECUTION_FACTS.md`.
"""
open("/home/user/nba/results/exec/EXEC_REPORT.md", "w").write(txt)
print(len(txt))
