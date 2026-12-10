# Execution-model re-run of the NBA lock-harvest backtest (millisecond infrastructure)

**Sensitivity study, not a new out-of-sample test.** All months (DEV + VAL + HOLD, 2025-10-21 .. 2026-12-08) are used; HOLD was already evaluated once and the walk-forward grid/selection was designed on these months. The grid, the monthly
expanding-window selection rule and the frozen engine/models are *unchanged* (`src/strat`, `src/wf` imported, not modified); only the execution/cost layer changed (`src/exec/`). Sharpe figures have a standard error of roughly +-0.9 (263 days).
Facts behind the cost model, with citations: `EXECUTION_FACTS.md`. Chart: `NBA_EQUITY_MS.png`.

## 0. Bottom line

* **Platform delay exists and was 3 s for most of the sample.** Polymarket's sports markets carry `secondsDelay` ("Delay, in seconds, before a newly placed marketable order can match"): **3 s** for games 2025-10-21..2026-04-05 (19,049 of our markets), **1 s** for 2026-04-05..2026-05-14 (2,872), **0 s** from 2026-05-12 on, including the whole 2026-27 season (27,376).
  It is added to d row by row. Because lock opportunities persist for seconds (median first qualifying print is 7 s after the signal), it costs little: headline Sharpe 5.7 with the delay vs 5.8 without (d=1).
* **Headline (d = 1 s + platform delay, first-print fills, per-market fees, +0.5c slippage, 5-share minimum + tick rounding enforced, fills <= $0.02 excluded, walk-forward selection):**
  **6,173 trades (23.5/day), 3.21 c/share after fees, win rate 96.4%, daily Sharpe (x sqrt200) 5.71, $19.5/day at the $50 cap.**
  Compounding at f = 0.25 capped by the real printed book: **$100 -> $32,189 (2.22%/game day geometric, max DD -43%)**, $1k -> $37,375 (1.39%/day, DD -43%),
  $10k -> $52,245 (0.63%/day, DD -39%).
* **Versus the d = 15 s walk-forward in `NBA_EQUITY_FINAL.png`** (replicated exactly by this code: 3,831 trades, 1.82 c/share, Sharpe 1.98, $100 -> $8,976, 1.72%/day, DD -28%): Sharpe 2.0 -> **5.7**, growth 1.72 -> **2.22 %/day**, final $8,976 -> **$32,189**, trades/day 14.6 -> **23.5**, c/share 1.8 -> **3.2**; but max drawdown is worse (-28% -> **-43%**) and up-days 84% -> 81%.
* **Capacity, not speed, is still the cap on growth.** The median signal has only ~$43 of fillable book at <= limit (bankroll where a 25% stake stops fitting: p25 $55, **median $173**, p75 $722); 93% / 97% / 99% of stakes are book-bound at $100 / $1k / $10k.
  Geometric growth therefore falls from 2.22%/day at $100 to 0.63%/day at $10k; dollar P&L keeps rising (~$40k over the sample at $10k).
* **Reading the d-axis:** speed matters a lot between d = 15 and d = 1-3 (Sharpe 3.0 -> 5.8 for fixed C2; 1.2 -> 2.3 %/day), but d = 1 is the best case: ESPN's wallclock is when ESPN *logged* the play, the feed's publication lag is unknown, and tape timestamps are Polygon block times (print time lags match time by roughly one block). A realistic fast-but-not-perfect setup is d = 3-5 (Sharpe 4-5).
* **Caveats that dominate:** no historical order books, no queue position / competition for the same liquidity, unknown ESPN lag (section 8). The model is optimistic on competition and pessimistic on immediacy (a real FAK order would hit asks resting at arrival instead of waiting for the next print).

## 1. What the execution model does (differences from `src/wf`)

| item | walk-forward (d=15) | this study |
|---|---|---|
| reaction delay | d = 15 s | d in {1,2,3,5,10,15} s **plus** the market's own `secondsDelay` (3/1/0 s; EXECUTION_FACTS section 2) (rows "no platform delay" omit it) |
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
| trades / per day | 6,173 / 23.5 (263 game days, from 2025-11-01) |
| c/share after fees and slippage | 3.21 |
| win rate | 96.4% |
| Sharpe (daily, x sqrt200 / x sqrt252) | 5.71 / 6.41; game-clustered t = 7.1 |
| P&L at $50 cap | $5,134 ($19.5/day); ex top-10 games $4,280; worst game $-215 |
| compounding $100 / $1k / $10k (f = 0.25, book-capped) | $32,189 / $37,375 / $52,245; geometric 2.22 / 1.39 / 0.63 %/day; max DD -43% / -43% / -39% |
| up days ($100 path) | 81% |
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

| d (s) | slip (c) | trades | trades/day | c/share | win | Sharpe | $/day @$50 cap | worst game $ | max DD $ |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 0 | 6,344 | 24.1 | 3.64 | 96.5% | 6.47 | 22.6 | -212 | -301 |
| 1 | 0.5 | 6,173 | 23.5 | 3.21 | 96.4% | 5.71 | 19.5 | -215 | -329 |
| 1 | 1 | 5,980 | 22.7 | 2.74 | 96.3% | 4.84 | 16.2 | -218 | -358 |
| 1 | 2 | 4,644 | 17.7 | 2.25 | 95.7% | 3.37 | 10.5 | -224 | -482 |
| 2 | 0 | 6,255 | 23.8 | 3.44 | 96.5% | 6.19 | 21.1 | -269 | -351 |
| 2 | 0.5 | 6,255 | 23.8 | 2.95 | 96.5% | 5.40 | 18.1 | -272 | -373 |
| 2 | 1 | 6,071 | 23.1 | 2.51 | 96.4% | 4.52 | 14.9 | -275 | -418 |
| 2 | 2 | 4,518 | 17.2 | 2.06 | 95.7% | 3.06 | 9.4 | -282 | -551 |
| 3 | 0 | 6,091 | 23.2 | 3.28 | 96.4% | 5.74 | 19.6 | -266 | -363 |
| 3 | 0.5 | 6,091 | 23.2 | 2.80 | 96.4% | 4.96 | 16.6 | -270 | -451 |
| 3 | 1 | 5,285 | 20.1 | 2.51 | 96.1% | 3.97 | 12.9 | -276 | -514 |
| 3 | 2 | 4,259 | 16.2 | 1.87 | 95.5% | 2.58 | 8.0 | -280 | -641 |
| 5 | 0 | 5,653 | 21.5 | 2.83 | 96.3% | 4.83 | 15.8 | -268 | -418 |
| 5 | 0.5 | 5,653 | 21.5 | 2.35 | 96.3% | 4.05 | 13.0 | -271 | -491 |
| 5 | 1 | 5,700 | 21.7 | 1.88 | 96.2% | 3.25 | 10.5 | -274 | -573 |
| 5 | 2 | 4,459 | 17.0 | 1.11 | 95.9% | 1.62 | 4.8 | -280 | -635 |
| 10 | 0 | 3,032 | 11.5 | 1.95 | 96.4% | 2.31 | 6.2 | -272 | -558 |
| 10 | 0.5 | 3,164 | 12.0 | 1.62 | 96.5% | 2.00 | 5.3 | -274 | -632 |
| 10 | 1 | 2,393 | 9.1 | 1.66 | 96.6% | 1.69 | 4.1 | -276 | -624 |
| 10 | 2 | 2,431 | 9.2 | 0.34 | 96.0% | 0.34 | 0.8 | -280 | -722 |
| 15 | 0 | 3,858 | 14.7 | 2.55 | 95.3% | 3.17 | 10.3 | -322 | -554 |
| 15 | 0.5 | 2,780 | 10.6 | 2.77 | 96.1% | 3.38 | 7.8 | -231 | -389 |
| 15 | 1 | 2,665 | 10.1 | 2.47 | 96.0% | 2.97 | 6.6 | -233 | -413 |
| 15 | 2 | 2,615 | 9.9 | 1.44 | 95.9% | 1.71 | 3.7 | -237 | -467 |

Compounding (f = 0.25, capped by real book, min 5 shares), with the bankroll at which capacity binds (book $ per signal / f):

| d (s) | slip (c) | $100 geo %/day | $100 final $ | $100 maxDD % | $1k geo %/day | $1k final $ | $1k maxDD % | $10k geo %/day | $10k final $ | $10k maxDD % | book-bound % ($100/$1k/$10k) | bankroll where capacity binds (p25 / median / p75) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 0 | 2.27 | 36,954 | -50 | 1.45 | 43,752 | -46 | 0.68 | 59,165 | -40 | 93/97/99 | $53 / $169 / $718 |
| 1 | 0.5 | 2.22 | 32,189 | -43 | 1.39 | 37,375 | -43 | 0.63 | 52,245 | -39 | 93/97/99 | $55 / $173 / $722 |
| 1 | 1 | 2.11 | 24,165 | -48 | 1.29 | 28,835 | -48 | 0.55 | 42,477 | -44 | 92/96/99 | $54 / $176 / $728 |
| 1 | 2 | 1.88 | 13,507 | -49 | 1.09 | 17,297 | -49 | 0.37 | 26,238 | -39 | 86/94/99 | $53 / $186 / $792 |
| 2 | 0 | 2.31 | 40,798 | -38 | 1.47 | 46,254 | -37 | 0.72 | 65,323 | -31 | 94/97/99 | $52 / $169 / $717 |
| 2 | 0.5 | 2.23 | 33,224 | -42 | 1.39 | 37,450 | -42 | 0.63 | 51,542 | -39 | 93/97/99 | $52 / $170 / $721 |
| 2 | 1 | 2.13 | 25,390 | -46 | 1.30 | 29,647 | -46 | 0.55 | 42,617 | -42 | 91/96/99 | $51 / $171 / $742 |
| 2 | 2 | 1.81 | 11,101 | -60 | 1.06 | 16,011 | -50 | 0.33 | 23,927 | -44 | 86/94/99 | $53 / $186 / $786 |
| 3 | 0 | 2.35 | 45,033 | -25 | 1.52 | 52,757 | -34 | 0.79 | 79,211 | -24 | 94/97/99 | $52 / $168 / $717 |
| 3 | 0.5 | 2.26 | 35,323 | -25 | 1.43 | 42,012 | -37 | 0.71 | 63,901 | -25 | 93/97/99 | $52 / $169 / $721 |
| 3 | 1 | 2.09 | 23,078 | -35 | 1.30 | 29,777 | -41 | 0.59 | 46,871 | -28 | 91/96/99 | $52 / $168 / $733 |
| 3 | 2 | 1.67 | 7,701 | -62 | 1.00 | 13,737 | -48 | 0.33 | 23,674 | -37 | 85/94/99 | $53 / $186 / $776 |
| 5 | 0 | 2.19 | 29,736 | -45 | 1.38 | 36,814 | -38 | 0.65 | 54,505 | -26 | 93/97/99 | $50 / $166 / $706 |
| 5 | 0.5 | 2.07 | 21,688 | -53 | 1.27 | 27,582 | -47 | 0.56 | 43,281 | -32 | 92/97/99 | $50 / $167 / $710 |
| 5 | 1 | 1.90 | 14,086 | -59 | 1.17 | 21,582 | -47 | 0.48 | 35,637 | -33 | 91/96/99 | $51 / $169 / $711 |
| 5 | 2 | 0.51 | 384 | -92 | 0.60 | 4,865 | -59 | 0.15 | 15,006 | -36 | 78/93/98 | $50 / $158 / $690 |
| 10 | 0 | 1.25 | 2,600 | -72 | 0.95 | 11,983 | -33 | 0.31 | 22,516 | -21 | 85/96/99 | $69 / $197 / $710 |
| 10 | 0.5 | 1.35 | 3,370 | -65 | 0.90 | 10,612 | -31 | 0.31 | 22,576 | -22 | 86/96/99 | $58 / $196 / $656 |
| 10 | 1 | 0.92 | 1,107 | -92 | 0.72 | 6,575 | -43 | 0.20 | 17,030 | -25 | 81/95/99 | $55 / $190 / $570 |
| 10 | 2 | 0.17 | 155 | -93 | -0.62 | 194 | -96 | -0.07 | 8,373 | -40 | 68/88/99 | $57 / $191 / $574 |
| 15 | 0 | 0.88 | 992 | -85 | 0.79 | 7,968 | -68 | 0.19 | 16,312 | -67 | 84/94/99 | $50 / $182 / $714 |
| 15 | 0.5 | 1.17 | 2,143 | -66 | 0.60 | 4,844 | -62 | 0.11 | 13,287 | -56 | 85/94/99 | $48 / $164 / $577 |
| 15 | 1 | 0.83 | 880 | -80 | 0.42 | 3,011 | -68 | 0.05 | 11,498 | -57 | 81/92/99 | $48 / $164 / $585 |
| 15 | 2 | 0.06 | 117 | -93 | -0.72 | 148 | -96 | -0.14 | 6,859 | -62 | 71/85/99 | $48 / $163 / $589 |

### 3b. Without platform delay (what a market with `secondsDelay` = 0 looks like; the whole 2026-27 season), slip +0.5c only
| d (s) | slip (c) | trades | trades/day | c/share | win | Sharpe | $/day @$50 cap | worst game $ | max DD $ |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 0.5 | 6,355 | 24.2 | 3.32 | 96.6% | 5.84 | 20.5 | -215 | -329 |
| 2 | 0.5 | 6,162 | 23.4 | 3.13 | 96.5% | 5.29 | 18.6 | -272 | -373 |
| 3 | 0.5 | 6,083 | 23.1 | 3.02 | 96.4% | 5.22 | 18.0 | -270 | -451 |
| 5 | 0.5 | 5,882 | 22.4 | 2.68 | 96.3% | 4.69 | 15.5 | -271 | -491 |
| 10 | 0.5 | 4,781 | 18.2 | 2.21 | 96.5% | 3.48 | 10.5 | -274 | -632 |
| 15 | 0.5 | 3,102 | 11.8 | 1.60 | 96.2% | 1.75 | 5.2 | -325 | -629 |

| d (s) | slip (c) | $100 geo %/day | $100 final $ | $100 maxDD % | $1k geo %/day | $1k final $ | $1k maxDD % | $10k geo %/day | $10k final $ | $10k maxDD % | book-bound % ($100/$1k/$10k) | bankroll where capacity binds (p25 / median / p75) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 0.5 | 2.26 | 36,128 | -38 | 1.43 | 42,253 | -35 | 0.69 | 61,136 | -31 | 94/97/99 | $55 / $165 / $692 |
| 2 | 0.5 | 2.12 | 25,145 | -59 | 1.29 | 28,797 | -58 | 0.58 | 45,229 | -50 | 93/97/99 | $55 / $163 / $692 |
| 3 | 0.5 | 2.18 | 28,732 | -36 | 1.35 | 33,985 | -48 | 0.62 | 50,560 | -31 | 93/96/99 | $53 / $172 / $727 |
| 5 | 0.5 | 2.25 | 34,800 | -38 | 1.45 | 44,406 | -40 | 0.77 | 75,511 | -18 | 93/97/99 | $52 / $172 / $738 |
| 10 | 0.5 | 1.89 | 13,918 | -40 | 1.07 | 16,448 | -46 | 0.33 | 23,752 | -42 | 90/96/99 | $50 / $168 / $703 |
| 15 | 0.5 | 1.47 | 4,632 | -57 | 0.86 | 9,509 | -32 | 0.28 | 20,708 | -20 | 89/96/100 | $55 / $185 / $605 |

## 4. Full results - sweep fill model (all prints in the first 2 s after the signal, <= limit, 50% of each, vwap)

The sweep takes more of the book in one go but only looks 2 s ahead (the first-print model waits up to 20 s for a print), so it trades 2-3x less often; per-share edge is higher, compounded growth lower.

### 4a. With platform delay D
| d (s) | slip (c) | trades | trades/day | c/share | win | Sharpe | $/day @$50 cap | worst game $ | max DD $ |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 0 | 2,272 | 8.6 | 4.52 | 98.5% | 6.75 | 12.8 | -203 | -203 |
| 1 | 0.5 | 2,272 | 8.6 | 4.03 | 98.5% | 6.17 | 11.4 | -203 | -212 |
| 1 | 1 | 2,172 | 8.3 | 3.42 | 98.4% | 5.06 | 9.1 | -204 | -226 |
| 1 | 2 | 1,980 | 7.5 | 2.62 | 98.0% | 3.45 | 6.3 | -205 | -252 |
| 2 | 0 | 2,128 | 8.1 | 4.31 | 97.8% | 6.81 | 11.5 | -148 | -164 |
| 2 | 0.5 | 1,875 | 7.1 | 4.40 | 98.2% | 7.24 | 10.3 | -99 | -84 |
| 2 | 1 | 1,511 | 5.7 | 4.98 | 98.1% | 7.28 | 9.4 | -100 | -89 |
| 2 | 2 | 1,511 | 5.7 | 4.01 | 98.1% | 6.15 | 7.5 | -100 | -92 |
| 3 | 0 | 1,804 | 6.9 | 5.23 | 97.3% | 5.37 | 11.8 | -248 | -241 |
| 3 | 0.5 | 1,785 | 6.8 | 4.77 | 97.3% | 4.92 | 10.6 | -249 | -242 |
| 3 | 1 | 1,747 | 6.6 | 4.35 | 97.3% | 4.45 | 9.5 | -249 | -243 |
| 3 | 2 | 1,605 | 6.1 | 3.63 | 97.5% | 3.84 | 7.2 | -200 | -197 |
| 5 | 0 | 1,682 | 6.4 | 4.45 | 97.4% | 4.96 | 8.6 | -145 | -145 |
| 5 | 0.5 | 1,682 | 6.4 | 3.96 | 97.4% | 4.50 | 7.7 | -145 | -145 |
| 5 | 1 | 1,525 | 5.8 | 4.52 | 96.6% | 4.66 | 8.0 | -92 | -120 |
| 5 | 2 | 1,326 | 5.0 | 3.26 | 97.2% | 3.39 | 5.0 | -65 | -160 |
| 10 | 0 | 500 | 1.9 | 3.04 | 98.6% | 2.96 | 1.8 | -92 | -92 |
| 10 | 0.5 | 500 | 1.9 | 2.55 | 98.6% | 2.53 | 1.5 | -92 | -92 |
| 10 | 1 | 442 | 1.7 | 2.56 | 98.4% | 2.13 | 1.2 | -93 | -93 |
| 10 | 2 | 379 | 1.4 | 2.21 | 98.4% | 1.82 | 0.9 | -78 | -78 |
| 15 | 0 | 465 | 1.8 | 3.90 | 98.5% | 2.90 | 1.9 | -50 | -83 |
| 15 | 0.5 | 678 | 2.6 | 1.96 | 96.9% | 1.22 | 1.3 | -123 | -169 |
| 15 | 1 | 738 | 2.8 | 2.09 | 96.9% | 1.45 | 1.5 | -123 | -177 |
| 15 | 2 | 678 | 2.6 | 1.67 | 96.8% | 1.11 | 1.1 | -124 | -194 |

| d (s) | slip (c) | $100 geo %/day | $100 final $ | $100 maxDD % | $1k geo %/day | $1k final $ | $1k maxDD % | $10k geo %/day | $10k final $ | $10k maxDD % | book-bound % ($100/$1k/$10k) | bankroll where capacity binds (p25 / median / p75) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 0 | 1.65 | 7,483 | -16 | 0.87 | 9,872 | -11 | 0.26 | 19,951 | -5 | 94/99/100 | $44 / $121 / $331 |
| 1 | 0.5 | 1.59 | 6,300 | -19 | 0.83 | 8,708 | -13 | 0.24 | 18,741 | -6 | 94/99/100 | $44 / $122 / $333 |
| 1 | 1 | 1.38 | 3,638 | -35 | 0.72 | 6,516 | -18 | 0.19 | 16,385 | -7 | 92/98/100 | $42 / $115 / $325 |
| 1 | 2 | 1.10 | 1,760 | -55 | 0.45 | 3,231 | -38 | 0.12 | 13,675 | -8 | 86/97/100 | $41 / $116 / $327 |
| 2 | 0 | 1.58 | 6,195 | -22 | 0.80 | 8,141 | -23 | 0.18 | 16,162 | -25 | 95/98/100 | $41 / $121 / $333 |
| 2 | 0.5 | 1.47 | 4,607 | -30 | 0.69 | 6,134 | -28 | 0.13 | 14,201 | -25 | 93/98/100 | $42 / $122 / $341 |
| 2 | 1 | 1.34 | 3,338 | -34 | 0.59 | 4,752 | -29 | 0.08 | 12,418 | -25 | 92/97/100 | $40 / $119 / $348 |
| 2 | 2 | 1.18 | 2,202 | -40 | 0.48 | 3,533 | -33 | 0.04 | 10,975 | -25 | 89/97/100 | $40 / $121 / $351 |
| 3 | 0 | 1.48 | 4,778 | -34 | 0.72 | 6,543 | -27 | 0.15 | 14,739 | -24 | 93/98/100 | $40 / $118 / $335 |
| 3 | 0.5 | 1.40 | 3,860 | -39 | 0.66 | 5,572 | -30 | 0.12 | 13,730 | -24 | 92/98/100 | $40 / $119 / $336 |
| 3 | 1 | 1.36 | 3,527 | -42 | 0.66 | 5,631 | -31 | 0.19 | 16,318 | -13 | 92/97/100 | $41 / $121 / $338 |
| 3 | 2 | 1.12 | 1,867 | -55 | 0.48 | 3,498 | -39 | 0.13 | 14,028 | -13 | 90/97/100 | $41 / $120 / $333 |
| 5 | 0 | 1.35 | 3,424 | -39 | 0.59 | 4,678 | -38 | 0.14 | 14,407 | -11 | 94/98/100 | $38 / $96 / $263 |
| 5 | 0.5 | 1.28 | 2,870 | -39 | 0.53 | 4,047 | -39 | 0.12 | 13,705 | -12 | 93/98/100 | $38 / $96 / $265 |
| 5 | 1 | 1.54 | 5,527 | -39 | 0.76 | 7,234 | -40 | 0.19 | 16,657 | -12 | 92/98/100 | $37 / $96 / $276 |
| 5 | 2 | 1.10 | 1,784 | -38 | 0.39 | 2,752 | -41 | 0.07 | 11,875 | -13 | 87/98/100 | $40 / $98 / $271 |
| 10 | 0 | 0.75 | 707 | -14 | 0.28 | 2,101 | -5 | 0.05 | 11,544 | -1 | 74/98/100 | $47 / $118 / $218 |
| 10 | 0.5 | 0.66 | 559 | -18 | 0.25 | 1,948 | -5 | 0.05 | 11,369 | -1 | 67/97/100 | $48 / $119 / $219 |
| 10 | 1 | 0.58 | 454 | -21 | 0.22 | 1,805 | -5 | 0.04 | 11,204 | -1 | 68/97/100 | $42 / $100 / $213 |
| 10 | 2 | 0.45 | 330 | -23 | 0.18 | 1,620 | -5 | 0.04 | 10,969 | -1 | 61/96/100 | $45 / $100 / $224 |
| 15 | 0 | 0.70 | 633 | -28 | 0.30 | 2,173 | -18 | 0.09 | 12,641 | -3 | 82/95/100 | $38 / $80 / $242 |
| 15 | 0.5 | 0.28 | 210 | -69 | 0.05 | 1,148 | -41 | 0.02 | 10,618 | -6 | 84/96/100 | $33 / $60 / $179 |
| 15 | 1 | 0.38 | 274 | -68 | 0.12 | 1,361 | -38 | 0.03 | 10,913 | -6 | 82/96/100 | $33 / $61 / $202 |
| 15 | 2 | 0.25 | 190 | -71 | 0.02 | 1,063 | -44 | 0.02 | 10,477 | -7 | 79/96/100 | $33 / $61 / $205 |

### 4b. Without platform delay, slip +0.5c only
| d (s) | slip (c) | trades | trades/day | c/share | win | Sharpe | $/day @$50 cap | worst game $ | max DD $ |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 0.5 | 2,239 | 8.5 | 5.29 | 96.5% | 6.61 | 15.3 | -194 | -300 |
| 2 | 0.5 | 2,497 | 9.5 | 4.38 | 96.4% | 6.37 | 14.0 | -144 | -238 |
| 3 | 0.5 | 2,247 | 8.5 | 3.39 | 97.0% | 4.12 | 9.6 | -247 | -271 |
| 5 | 0.5 | 1,818 | 6.9 | 4.24 | 96.6% | 4.62 | 9.3 | -143 | -209 |
| 10 | 0.5 | 999 | 3.8 | 3.50 | 97.1% | 3.15 | 3.7 | -97 | -168 |
| 15 | 0.5 | 1,305 | 5.0 | 1.50 | 96.2% | 1.50 | 2.2 | -100 | -186 |

| d (s) | slip (c) | $100 geo %/day | $100 final $ | $100 maxDD % | $1k geo %/day | $1k final $ | $1k maxDD % | $10k geo %/day | $10k final $ | $10k maxDD % | book-bound % ($100/$1k/$10k) | bankroll where capacity binds (p25 / median / p75) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 0.5 | 1.67 | 7,845 | -28 | 0.89 | 10,227 | -10 | 0.26 | 19,970 | -5 | 95/99/100 | $41 / $136 / $332 |
| 2 | 0.5 | 1.64 | 7,236 | -30 | 0.85 | 9,273 | -19 | 0.26 | 19,798 | -7 | 94/98/100 | $43 / $129 / $363 |
| 3 | 0.5 | 1.37 | 3,547 | -42 | 0.68 | 6,006 | -29 | 0.20 | 16,832 | -13 | 94/98/100 | $40 / $130 / $374 |
| 5 | 0.5 | 1.21 | 2,368 | -68 | 0.53 | 4,046 | -48 | 0.07 | 11,927 | -25 | 93/98/100 | $38 / $102 / $306 |
| 10 | 0.5 | 0.89 | 1,031 | -46 | 0.34 | 2,425 | -24 | 0.04 | 11,023 | -25 | 86/97/100 | $34 / $74 / $257 |
| 15 | 0.5 | 0.49 | 366 | -59 | -0.09 | 794 | -57 | -0.19 | 6,059 | -42 | 80/93/100 | $36 / $93 / $244 |

Notes: (i) the walk-forward re-selects configs inside every row, so consecutive rows follow different config paths and are not monotone in d or slip (e.g. d = 10 vs 15) - the fixed-config table below removes this noise; (ii) the d = 15 'first' row here (+min-size/tick/platform D) is **not** the old d = 15 result: the 5-share minimum alone removes 45% of the old d = 15 fills (their 50%-of-print size is < 5 shares).

## 5. Fixed frozen configs across d (no selection noise; first-print, +0.5c, fee A, <= $0.02 excluded)

With platform delay:

| config | platform delay | d (s) | trades | t/day | c/share | Sharpe | $/day @$50 | $100 geo %/d | $100 final | $100 DD% |
|---|---|---|---|---|---|---|---|---|---|---|
| C1_LOCK_NONML | plat | 1 | 4,104 | 15.6 | 3.04 | 4.59 | 11.3 | 2.08 | 22,312 | -28 |
| C2_LOCK_ALL | plat | 1 | 4,723 | 18.0 | 4.05 | 5.77 | 19.2 | 2.27 | 36,308 | -35 |
| C3_EXACT | plat | 1 | 2,471 | 9.4 | 3.57 | 7.16 | 6.7 | 1.69 | 8,162 | -5 |
| C1_LOCK_NONML | plat | 2 | 3,998 | 15.2 | 2.78 | 4.40 | 10.0 | 2.02 | 19,443 | -28 |
| C2_LOCK_ALL | plat | 2 | 4,593 | 17.5 | 3.83 | 5.41 | 17.7 | 2.24 | 33,564 | -36 |
| C3_EXACT | plat | 2 | 2,348 | 8.9 | 3.17 | 7.22 | 5.6 | 1.62 | 6,799 | -6 |
| C1_LOCK_NONML | plat | 3 | 3,883 | 14.8 | 2.55 | 3.70 | 8.9 | 1.95 | 16,199 | -28 |
| C2_LOCK_ALL | plat | 3 | 4,432 | 16.9 | 3.67 | 5.00 | 16.6 | 2.24 | 34,214 | -25 |
| C3_EXACT | plat | 3 | 2,181 | 8.3 | 3.05 | 6.88 | 5.0 | 1.55 | 5,718 | -7 |
| C1_LOCK_NONML | plat | 5 | 3,592 | 13.7 | 2.31 | 3.31 | 7.5 | 1.79 | 10,733 | -28 |
| C2_LOCK_ALL | plat | 5 | 4,145 | 15.8 | 3.20 | 4.22 | 13.5 | 2.09 | 23,005 | -42 |
| C3_EXACT | plat | 5 | 1,658 | 6.3 | 3.25 | 6.29 | 4.0 | 1.34 | 3,323 | -2 |
| C1_LOCK_NONML | plat | 10 | 3,141 | 11.9 | 2.03 | 2.75 | 5.9 | 1.50 | 5,019 | -42 |
| C2_LOCK_ALL | plat | 10 | 3,605 | 13.7 | 2.57 | 3.24 | 9.6 | 0.93 | 1,135 | -95 |
| C3_EXACT | plat | 10 | 1,017 | 3.9 | 2.12 | 4.39 | 1.6 | 0.90 | 1,043 | -7 |
| C1_LOCK_NONML | plat | 15 | 2,919 | 11.1 | 2.09 | 2.66 | 5.8 | 1.44 | 4,250 | -45 |
| C2_LOCK_ALL | plat | 15 | 3,408 | 13.0 | 2.63 | 2.99 | 9.2 | 0.77 | 750 | -92 |
| C3_EXACT | plat | 15 | 679 | 2.6 | 2.45 | 3.12 | 1.2 | 0.67 | 583 | -12 |

Without platform delay:

| config | platform delay | d (s) | trades | t/day | c/share | Sharpe | $/day @$50 | $100 geo %/d | $100 final | $100 DD% |
|---|---|---|---|---|---|---|---|---|---|---|
| C1_LOCK_NONML | nopl | 1 | 4,147 | 15.8 | 3.17 | 4.63 | 11.9 | 2.06 | 21,233 | -27 |
| C2_LOCK_ALL | nopl | 1 | 4,838 | 18.4 | 4.19 | 6.04 | 20.5 | 2.37 | 47,114 | -38 |
| C3_EXACT | nopl | 1 | 2,526 | 9.6 | 3.57 | 7.29 | 6.8 | 1.70 | 8,491 | -5 |
| C1_LOCK_NONML | nopl | 2 | 4,044 | 15.4 | 3.00 | 4.60 | 10.9 | 2.04 | 20,312 | -28 |
| C2_LOCK_ALL | nopl | 2 | 4,689 | 17.8 | 4.09 | 5.68 | 19.3 | 2.28 | 37,320 | -36 |
| C3_EXACT | nopl | 2 | 2,399 | 9.1 | 3.20 | 7.39 | 5.8 | 1.63 | 6,979 | -6 |
| C1_LOCK_NONML | nopl | 3 | 3,923 | 14.9 | 2.63 | 3.85 | 9.3 | 1.96 | 16,573 | -28 |
| C2_LOCK_ALL | nopl | 3 | 4,498 | 17.1 | 3.88 | 5.23 | 17.7 | 2.24 | 34,123 | -29 |
| C3_EXACT | nopl | 3 | 2,221 | 8.4 | 3.14 | 6.93 | 5.2 | 1.56 | 5,873 | -7 |
| C1_LOCK_NONML | nopl | 5 | 3,711 | 14.1 | 2.45 | 3.56 | 8.2 | 1.89 | 13,911 | -28 |
| C2_LOCK_ALL | nopl | 5 | 4,274 | 16.3 | 3.71 | 5.01 | 16.1 | 2.24 | 34,040 | -35 |
| C3_EXACT | nopl | 5 | 1,964 | 7.5 | 3.17 | 6.76 | 4.7 | 1.47 | 4,660 | -2 |
| C1_LOCK_NONML | nopl | 10 | 3,266 | 12.4 | 2.51 | 3.45 | 7.6 | 1.66 | 7,575 | -31 |
| C2_LOCK_ALL | nopl | 10 | 3,759 | 14.3 | 2.94 | 3.79 | 11.5 | 1.68 | 7,984 | -61 |
| C3_EXACT | nopl | 10 | 1,248 | 4.7 | 2.88 | 4.80 | 2.7 | 1.00 | 1,364 | -6 |
| C1_LOCK_NONML | nopl | 15 | 3,021 | 11.5 | 2.09 | 2.73 | 6.0 | 1.49 | 4,876 | -41 |
| C2_LOCK_ALL | nopl | 15 | 3,483 | 13.2 | 2.65 | 3.04 | 9.6 | 0.62 | 502 | -94 |
| C3_EXACT | nopl | 15 | 852 | 3.2 | 2.25 | 3.60 | 1.4 | 0.82 | 859 | -9 |

The delay curve is smooth and monotone for the fixed configs: C2_LOCK_ALL goes from Sharpe 5.8 / 2.3 %/day (d=1) to 3.0 / 0.8 %/day (d=15); C3_EXACT (model-free settled states) is the most speed-robust (Sharpe 7.2 -> 3.1, drawdown < 12%).
Platform delay D costs 0.0-0.3 Sharpe at d = 1-3.

## 6. Sensitivities around the headline

| row | trades | t/day | c/share | win | Sharpe | $/day @$50 | $100 geo %/d | $100 final | $100 DD% | $1k geo %/d | $10k geo %/d |
|---|---|---|---|---|---|---|---|---|---|---|---|
| HEADLINE: first-print, d=1+D, +0.5c, fee A, min-size, ex<=0.02 (post) | 6,173 | 23.5 | 3.21 | 96.4% | 5.71 | 19.5 | 2.22 | 32,189 | -43 | 1.39 | 0.63 |
| same, incl. fills <= $0.02 | 6,184 | 23.5 | 3.97 | 96.3% | 5.14 | 24.3 | 2.24 | 34,124 | -43 | 1.40 | 0.64 |
| same, selection redone ex<=0.02 | 4,746 | 18.0 | 4.39 | 96.8% | 7.42 | 19.5 | 2.29 | 38,511 | -43 | 1.48 | 0.74 |
| same, slip 0 | 6,344 | 24.1 | 3.64 | 96.5% | 6.47 | 22.6 | 2.27 | 36,954 | -50 | 1.45 | 0.68 |
| same, fee B = max(market,3%) [WF convention] | 6,173 | 23.5 | 3.19 | 96.4% | 5.69 | 19.4 | 2.22 | 31,826 | -43 | 1.38 | 0.63 |
| same, fee C = flat 5% (current sports schedule) | 6,173 | 23.5 | 3.10 | 96.4% | 5.56 | 18.9 | 2.20 | 30,356 | -45 | 1.36 | 0.61 |
| same, no fee | 6,385 | 24.3 | 3.38 | 96.5% | 6.11 | 21.1 | 2.26 | 35,683 | -42 | 1.43 | 0.67 |
| same, min-size/2dp/tick rounding OFF | 8,651 | 32.9 | 2.85 | 97.4% | 5.23 | 15.0 | 2.32 | 41,259 | -41 | 1.48 | 0.70 |
| same, capital locked until market close (not 600 s) | 6,173 | 23.5 | 3.21 | 96.4% | 5.71 | 19.5 | 2.20 | 30,689 | -43 | 1.39 | 0.63 |
| same, d=1 but NO platform delay | 6,355 | 24.2 | 3.32 | 96.6% | 5.84 | 20.5 | 2.26 | 36,128 | -38 | 1.43 | 0.69 |
| same, d=1 NO platform delay, fee C (today's regime) | 6,355 | 24.2 | 3.22 | 96.6% | 5.69 | 19.8 | 2.24 | 34,207 | -39 | 1.41 | 0.67 |
| same, d=3 + D (block-time lag ~2 s) | 6,091 | 23.2 | 2.80 | 96.4% | 4.96 | 16.6 | 2.26 | 35,323 | -25 | 1.43 | 0.71 |
| fixed C1_LOCK_NONML (headline costs) | 4,104 | 15.6 | 3.04 | 97.7% | 4.59 | 11.3 | 2.08 | 22,312 | -28 | 1.28 | 0.58 |
| fixed C2_LOCK_ALL (headline costs) | 4,723 | 18.0 | 4.05 | 95.5% | 5.77 | 19.2 | 2.27 | 36,308 | -35 | 1.43 | 0.66 |
| fixed C3_EXACT (headline costs) | 2,471 | 9.4 | 3.57 | 99.9% | 7.16 | 6.7 | 1.69 | 8,162 | -5 | 1.05 | 0.49 |
| REPLICA of WF_REPORT headline (d=15, fee B, no flags, incl odd) | 3,844 | 14.6 | 2.72 | 96.3% | 2.59 | 7.5 | 1.84 | 12,211 | -26 | 1.02 | 0.37 |
| REPLICA of NBA_EQUITY_FINAL (d=15, fee B, ex<=0.02 post) | 3,831 | 14.6 | 1.82 | 96.4% | 1.98 | 5.0 | 1.72 | 8,976 | -28 | 0.97 | 0.34 |

Reading: slippage is the largest swing (0 -> +2c: c/share 3.6 -> 2.3, $100 growth 2.27 -> 1.88 %/day); fee schedule is second-order (0.1-0.45 c/share even at 5%); including the <= $0.02 prints *raises* the headline (3.97 vs 3.21 c/share) - the exclusion is a haircut, not a lucky filter;
turning the 5-share minimum/tick rules off would add 40% more trades (8,651) but they are tiny fills (lower c/share, 2.85); locking capital until the real market close (2.2 h before May 2026) barely matters because the book, not cash, binds.
The block-time adjusted row (d = 3 + D) is a more conservative reading of the same model: Sharpe 5.0, 2.26 %/day with a smaller drawdown (-25%) - the drawdown figure moves a lot with the selection path.

### Month by month (headline path)

| month | chosen config | platform delay D (s) | fee rate | game days | trades | c/share | win | P&L @$50 cap |
|---|---|---|---|---|---|---|---|---|
| 2025-11 | L_ALL6_p0.95_e0.01 | 3 | 0.03 | 29 | 409 | 3.42 | 97.3% | 432 |
| 2025-12 | L_ALL6_p0.97_e0.02 | 3 | 0.03 | 30 | 345 | 5.02 | 97.4% | 465 |
| 2026-01 | L_ALL6_p0.97_e0.01 | 3 | 0.03 | 31 | 688 | 2.86 | 97.8% | 414 |
| 2026-02 | L_ALL6_p0.95_e0.01 | 3 | 0.03 | 22 | 627 | 3.85 | 98.1% | 482 |
| 2026-03 | L_ALL6_p0.95_e0.01 | 3 | 0.03 | 31 | 710 | 5.14 | 96.5% | 874 |
| 2026-04 | L_ALL6_p0.95_e0.01 | 1,3 | 0.03 | 27 | 536 | 5.54 | 95.9% | 731 |
| 2026-05 | L_ALL6_p0.95_e0.01 | 0,1 | 0.03 | 26 | 230 | 1.71 | 93.9% | 118 |
| 2026-06 | L_ALL6_p0.95_e0.01 | 0 | 0.03 | 5 | 150 | 3.04 | 95.3% | 134 |
| 2026-10 | L_ALL6_p0.95_e0.01 | 0 | 0.0 | 26 | 638 | 3.48 | 95.8% | 587 |
| 2026-11 | L_ALL6_p0.95_e0.01 | 0 | 0.05 | 28 | 1603 | 1.44 | 95.4% | 670 |
| 2026-12 | L_ALL6_p0.95_e0.01 | 0 | 0.05 | 8 | 237 | 3.61 | 96.6% | 228 |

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

```
{
 "cfg": "L_ALL6_p0.95_e0.01",
 "world": "VAL",
 "day": "2026-02-11",
 "type": "total",
 "market_id": 1364915,
 "slug": "",
 "line": 218.5,
 "side": "YES",
 "p_model": 0.9932,
 "limit": 0.983,
 "espn_play_wallclock": 1770867914,
 "platform_delay_D": 3,
 "d": 1,
 "signal_ts": 1770867918,
 "signal_minus_play": 4,
 "fill_ts": 1770867935,
 "fill_minus_signal": 17,
 "fill_px": 0.97,
 "print_size": 24.37,
 "shares": 12.18,
 "yes_final": 1.0,
 "pnl_headline": 0.296,
 "game_last_play_wc": 1770869823,
 "pre_buzzer": true,
 "tick": 0.001,
 "indep_first_print": {
  "ts": 1770867935,
  "px": 0.97,
  "matches": true
 }
}
ESPN plays seq-1..seq+1:
        seq  period  clock_s  home_score  away_score          wc          type_text
150853  291       3    247.0          66         103  1770867909  Defensive Rebound
150854  292       3    241.0          69         103  1770867914          Jump Shot
150855  293       3    240.0          69         103  1770867924       Full Timeout
raw tape +-3s of fill (yes_price, tby=taker bought YES-equivalent):
                 ts  yes_price       size   tby
4271050  1770867935       0.97  24.370001  True
4271051  1770867935       0.97   5.630000  True
```

```
{
 "cfg": "L_ALL6_p0.95_e0.01",
 "world": "HOLD",
 "day": "2026-11-04",
 "type": "spread",
 "market_id": 6629123,
 "slug": "",
 "line": -2.5,
 "side": "YES",
 "p_model": 0.9658,
 "limit": 0.955,
 "espn_play_wallclock": 1793847742,
 "platform_delay_D": 0,
 "d": 1,
 "signal_ts": 1793847743,
 "signal_minus_play": 1,
 "fill_ts": 1793847760,
 "fill_minus_signal": 17,
 "fill_px": 0.94,
 "print_size": 348.0,
 "shares": 52.910053,
 "yes_final": 1.0,
 "pnl_headline": 2.773,
 "game_last_play_wc": 1793849372,
 "pre_buzzer": true,
 "tick": 0.001,
 "indep_first_print": {
  "ts": 1793847760,
  "px": 0.94,
  "matches": true
 }
}
ESPN plays seq-1..seq+1:
        seq  period  clock_s  home_score  away_score          wc          type_text
288455  414       4    423.0         100          85  1793847729  Defensive Rebound
288456  415       4    410.0         100          85  1793847742          Jump Shot
288457  416       4    410.0         100          85  1793847742  Defensive Rebound
raw tape +-3s of fill (yes_price, tby=taker bought YES-equivalent):
                  ts  yes_price        size   tby
11017221  1793847760       0.94  348.000000  True
11017222  1793847760       0.93    1.075257  True
11017223  1793847760       0.93   20.000000  True
11017224  1793847762       0.93   18.920000  True
11017225  1793847762       0.93    5.053757  True
```

```
{
 "cfg": "L_ALL6_p0.95_e0.01",
 "world": "HOLD",
 "day": "2026-04-09",
 "type": "moneyline",
 "market_id": 1845082,
 "slug": "",
 "line": null,
 "side": "NO",
 "p_model": 0.9508,
 "limit": 0.94,
 "espn_play_wallclock": 1775785967,
 "platform_delay_D": 1,
 "d": 1,
 "signal_ts": 1775785969,
 "signal_minus_play": 2,
 "fill_ts": 1775785971,
 "fill_minus_signal": 2,
 "fill_px": 0.81,
 "print_size": 200.0,
 "shares": 61.349693,
 "yes_final": 0.0,
 "pnl_headline": 11.072,
 "game_last_play_wc": 1775786137,
 "pre_buzzer": true,
 "tick": 0.001,
 "indep_first_print": {
  "ts": 1775785971,
  "px": 0.81,
  "matches": true
 }
}
ESPN plays seq-1..seq+1:
        seq  period  clock_s  home_score  away_score          wc          type_text
144084  391       4     64.0         106         104  1775785945  Defensive Rebound
144085  392       4     42.9         109         104  1775785967   Pullup Jump Shot
144086  393       4     42.4         109         104  1775785974       Full Timeout
raw tape +-3s of fill (yes_price, tby=taker bought YES-equivalent):
                 ts  yes_price         size    tby
4785831  1775785971       0.19   200.000000  False
4785832  1775785973       0.15   100.000000  False
4785833  1775785973       0.15    24.770000  False
4785834  1775785973       0.05    40.119999  False
4785835  1775785973       0.08    35.099998   True
4785836  1775785973       0.12   137.000000  False
4785837  1775785973       0.06    50.000000  False
4785838  1775785973       0.14   719.000000  False
4785839  1775785973       0.08     5.000000  False
4785840  1775785973       0.15    24.770000  False
4785841  1775785973       0.15    68.959999  False
4785842  1775785973       0.05    10.000000  False
4785843  1775785973       0.12     7.000000  False
4785844  1775785973       0.10    10.000000  False
4785845  1775785973       0.17     2.048188  False
4785846  1775785973       0.15    14.520000  False
4785847  1775785973       0.06    50.000000  False
4785848  1775785973       0.15    41.919998  False
4785849  1775785973       0.15    10.000000  False
4785850  1775785973       0.10     6.780000  False
4785851  1775785973       0.10    49.430000  False
4785852  1775785973       0.12   300.000000  False
4785853  1775785973       0.15    80.000000  False
4785854  1775785973       0.17    97.949997  False
4785855  1775785973       0.10    63.000000  False
4785856  1775785973       0.10  3035.158691  False
4785857  1775785973       0.14    10.710000  False
4785858  1775785973       0.19   200.000000  False
4785859  1775785973       0.12   300.000000  False
4785860  1775785973       0.15   100.000000  False
4785861  1775785973       0.09    64.900002   True
```


In each case: signal = ESPN play wallclock + d (1 s) + `secondsDelay` of that market (printed), the first raw print in our direction at ts >= signal+1 is the recorded fill (independent scan `matches: true`), shares = min($50/price, 50% of the print), the fill precedes the game's last ESPN play, and the outcome matches `yes_final`.

## 10. Files / reproduction

* `src/exec/fetch_delay.py` - Gamma `secondsDelay` / fee / tick / min-size fields for all 49,297 markets -> `/home/user/nbadata/exec_cache/market_delay.parquet`.
* `src/exec/xengine.py` - engine (first-print, sweep, tick/min-size, capacity); `parity.py` - exactness check vs the WF grid; `run_sims.py` (3 workers) -> `add_capacity.py` -> `run_report.py` (+ `run_fixed.py`, `build_tables.py`, `handcheck.py`, `make_chart.py`, `write_report.py`).
* `xwf.py` - walk-forward selection, statistics, compounding with the 5-share minimum. Outputs: `exec_main.csv` (all 192 (model, platform-delay, d, slip) rows incl. compounding), `exec_sens.csv`, `exec_fixed.csv`, `exec_months.csv`, `headline_trades.csv`, `headline_equity_100.csv`, `headline.json`, `NBA_EQUITY_MS.png`, `handchecks.md`, `EXECUTION_FACTS.md`.
