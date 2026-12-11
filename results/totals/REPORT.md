# NBA TOTALS-only lock harvest - walk-forward with live-realistic delays

Research only (no orders, no wallet, no keys). Pre-registration: [SPEC.md](SPEC.md) (written before any P&L). Code: `src/totals/`. Data rebuilt 2026-12-11 (public ESPN + Polymarket APIs, User-Agent `research-client/1.0`, <= 4 concurrent).

## 1. Plain-language summary

* **The totals-only lock strategy passes every item of the pre-registered bar** at the headline setting (feed delay 22 s + Polymarket's per-market delay, 0.5 c slippage, conservative fees):
  593 trades in 302 games over 250 game days (Nov 2025 - Dec 10 2026), **+3.88 c/share**, 99.2% win rate, game-clustered t = 6.2,
  daily Sharpe 4.93 (x sqrt 200; 5.53 x sqrt 252), P&L $540 at a fixed <= $50 per trade, still +$353 without the 10 best games and +$471 at 1 c slippage.
* **It is small.** The books are thin: the median printed size we can hit is ~28 shares (~$27) and only ~2.4 trades/day qualify. At $50/trade the strategy earns about **$2/day**; compounding $100 with the stake limited by the real printed book gives
  **0.90% per game day** ($946 after 250 game days, max drawdown 22%); $1k and $10k are capacity-bound (0.33% and 0.06% per day).
  **The user's targets (Sharpe 5, 20%/day) are not met on growth**: Sharpe is right at the target (4.93 on sqrt-200, 5.5 on sqrt-252) but the money earned per day is ~1% of a $100 bankroll at best, and falls with size.
* **It does not look like a latency edge.** The "+120 s shifted signal" placebo still earns +3.17 c/share on 338 trades (pre-registered expectation was ~0 or negative), and results barely change between d = 5 s and d = 35 s.
  Most trades are model locks at ~96-98 c that the market keeps offering for minutes (model probability >= 99%, realised win rate 99.1%). The random-side placebo is strongly negative (-2.45 c/share, as it should be).
  So the edge is "buy near-certain totals below fair value and wait" (a carry/mispricing, apparently persistent), not a speed race - good for infrastructure needs, but it also means that other participants take the same trade and the true risk is fill realism (section 8).
* Fresh-only games (after 2026-12-08): only 3 walk-forward trades (all wins, +3.84 c/share) and 20 fixed-C1 trades (all wins, +5.34 c/share) on one game day - too few to say anything beyond "not contradicted".
* Disclosure: totals-only was picked after seeing last night's per-type live split (spread locks lost, totals won) and the earlier HOLD backtest where totals earned ~2x spreads per share. This is NOT a pristine hypothesis; the fresh slice is the only untouched data.

## 2. Pass bar (walk-forward, d = 22 s, slip 0.5 c, fee = max(real, 3%))

| criterion | value | bar | result |
|---|---|---|---|
| c/share | +3.88 | >= +1.0 | PASS |
| game-clustered t (min of per-game-P&L t = 6.15, cluster-robust ratio t = 6.61) | 6.15 | >= 2.0 | PASS |
| daily Sharpe (x sqrt 200) | 4.93 | >= 2 (user target 5) | PASS (target 5: just short; sqrt 252: 5.53) |
| P&L without the 10 best games | $353 | > 0 | PASS |
| P&L at slip 1 c (same chosen configs) | $471 (+3.39 c/share) | > 0 | PASS |
| **overall** | | | **PASS** |

## 3. Headline table by delay - walk-forward (config re-chosen monthly on prior months only), slip 0.5 c, $50 cap per trade

| d (s) | trades | games | trades/day | c/share | win | $/day @$50 cap | Sharpe (x sqrt200) | t game | t cluster | P&L ex top-10 games $ | max DD $ | $100 compounded %/day (final $) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 22 (Polymarket sports feed) - HEADLINE | 593 | 302 | 2.37 | +3.88 | 99.2% | 2.16 | 4.93 | 6.2 | 6.6 | 353 | -15 | 0.90 (946) |
| 30 | 577 | 310 | 2.31 | +3.21 | 99.0% | 1.75 | 4.96 | 6.2 | 6.6 | 302 | -15 | 0.80 (728) |
| 35 (ESPN) | 565 | 294 | 2.26 | +3.03 | 98.9% | 1.62 | 5.64 | 7.3 | 8.2 | 292 | -19 | 0.74 (628) |
| 15 | 679 | 340 | 2.72 | +3.21 | 98.1% | 2.08 | 3.43 | 4.0 | 4.1 | 324 | -73 | 0.84 (816) |
| 5 | 779 | 389 | 3.12 | +3.15 | 98.5% | 2.40 | 4.13 | 4.9 | 5.3 | 387 | -75 | 0.92 (980) |

Reference: fixed C1-totals (p_min 0.97, edge 0.01, no stability guard) on the same fills and costs (more trades, same c/share, but a worse worst-day: one bad day costs ~$127 at the $50 cap):

| d (s) | trades | games | trades/day | c/share | win | $/day @$50 cap | Sharpe (x sqrt200) | t game | t cluster | P&L ex top-10 games $ | max DD $ |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 22 (Polymarket sports feed) - HEADLINE | 1279 | 579 | 5.12 | +3.98 | 97.7% | 5.12 | 4.77 | 6.0 | 6.5 | 938 | -127 |
| 30 | 1209 | 557 | 4.84 | +3.06 | 97.2% | 3.79 | 3.74 | 4.4 | 4.6 | 665 | -128 |
| 35 (ESPN) | 1191 | 550 | 4.76 | +2.44 | 97.1% | 2.94 | 3.08 | 3.5 | 3.6 | 541 | -114 |
| 15 | 1406 | 633 | 5.62 | +3.66 | 97.7% | 5.31 | 4.64 | 5.7 | 6.1 | 994 | -126 |
| 5 | 1713 | 777 | 6.85 | +3.74 | 97.9% | 6.54 | 4.74 | 5.7 | 5.9 | 1190 | -128 |

Slippage stress at d = 22 (walk-forward, same chosen configs re-costed) and fixed C1:

| slip (c) | trades | c/share | win | P&L $ | Sharpe | t game |
|---|---|---|---|---|---|---|
| 0 | 593 | +4.37 | 99.2% | 609 | 5.38 | 6.8 |
| 0.5 | 593 | +3.88 | 99.2% | 540 | 4.93 | 6.2 |
| 1 | 593 | +3.39 | 99.2% | 471 | 4.43 | 5.4 |
| 2 | 593 | +2.47 | 99.2% | 341 | 3.38 | 4.1 |

| slip (c) | trades | c/share | win | P&L $ | Sharpe | t game |
|---|---|---|---|---|---|---|
| 0 | 1279 | +4.47 | 97.7% | 1,440 | 5.23 | 6.7 |
| 0.5 | 1279 | +3.98 | 97.7% | 1,280 | 4.77 | 6.0 |
| 1 | 1279 | +3.49 | 97.7% | 1,121 | 4.28 | 5.3 |
| 2 | 1279 | +2.54 | 97.7% | 811 | 3.24 | 4.0 |

By market type (d = 22, slip 0.5 c): ALL = total + 1h_total; configs are chosen on ALL, the type rows are filters of the same trades.

| slice (d=22, slip 0.5c) | trades | c/share | win | P&L $ | Sharpe | t game |
|---|---|---|---|---|---|---|
| WF | 593 | +3.88 | 99.2% | 540 | 4.93 | 6.2 |
| WF_total | 578 | +3.21 | 99.1% | 432 | 6.81 | 9.0 |
| WF_1h_total | 15 | +23.79 | 100.0% | 108 | 1.28 | 1.5 |
| C1 | 1279 | +3.98 | 97.7% | 1,280 | 4.77 | 6.0 |
| C1_total | 1259 | +3.70 | 97.6% | 1,171 | 4.86 | 6.0 |
| C1_1h_total | 20 | +19.49 | 100.0% | 109 | 1.30 | 1.5 |

(1h_total has only a handful of qualifying trades - they are all exact locks (first half already over/under) - so its +24 c/share is not a reliable estimate.)

## 4. Month table (walk-forward d = 22, slip 0.5 c, $50 cap; C1 = fixed config for comparison)

| month | WF chosen config | game days | WF trades | WF c/share | WF win | WF P&L $ | C1 trades | C1 c/share | C1 P&L $ |
|---|---|---|---|---|---|---|---|---|---|
| 2025-11 | (none eligible) | 29 | 0 | - | - | 0 | 57 | +4.26 | 71 |
| 2025-12 | T_p0.97_e0.01_s0 | 30 | 148 | +4.25 | 99.3% | 162 | 148 | +4.25 | 162 |
| 2026-01 | T_p0.99_e0.01_s0 | 31 | 99 | +2.52 | 99.0% | 49 | 171 | +2.69 | 94 |
| 2026-02 | T_p0.99_e0.01_s0 | 22 | 112 | +2.51 | 100.0% | 44 | 180 | +4.09 | 119 |
| 2026-03 | T_p0.99_e0.01_s0 | 31 | 77 | +3.51 | 100.0% | 58 | 163 | +4.77 | 181 |
| 2026-04 | T_p0.99_e0.01_s0 | 27 | 75 | +4.11 | 98.7% | 79 | 151 | +5.12 | 189 |
| 2026-05 | T_p0.99_e0.01_s0 | 26 | 23 | +0.23 | 95.7% | 2 | 47 | -3.32 | -55 |
| 2026-06 | T_p0.99_e0.02_s0 | 5 | 0 | - | - | 0 | 11 | +2.42 | 9 |
| 2026-10 | T_p0.99_e0.02_s0 | 12 | 2 | +2.90 | 100.0% | 1 | 45 | +2.76 | 31 |
| 2026-11 | T_p0.99_e0.02_s0 | 28 | 38 | +9.22 | 97.4% | 126 | 245 | +5.09 | 398 |
| 2026-12 | T_p0.99_e0.01_s10 | 9 | 19 | +2.99 | 100.0% | 20 | 61 | +4.40 | 81 |

* 2025-11: no config had >= 50 training trades (training = Oct 21-31 only), so nothing was traded; C1 (not selected) is shown for reference.
* 2026-05 is the weak month (+0.2 c/share WF, -3.3 c/share C1); 2026-06 .. 2026-10 are the off-season/preseason gap (very few qualifying trades; 2026-27 markets from Oct on have 0 s platform delay).
* 2026-11 contributes the largest share of walk-forward P&L (of which +$77 came on the single day 2026-11-01: 6 trades, 4 of them exact locks bought at a median 0.79); results without the 10 best games are still +$353.

## 5. Compounding with real capacity (d = 22, slip 0.5 c, stake = 25% of equity, capped by 50% of the printed size at <= limit within 10 s, min 5 shares, positions settle at last play + 10 min)

| series | B0 | geometric %/game day | final $ | max DD % | n_stakes | avg stake $ | stakes limited by real book % |
|---|---|---|---|---|---|---|---|
| WF | 100 | 0.9 | 945.63 | -22.35 | 590 | 36.91 | 80.34 |
| WF | 1000 | 0.33 | 2277.81 | -23.29 | 593 | 67.28 | 94.94 |
| WF | 10000 | 0.06 | 11734.7 | -5.39 | 593 | 84.68 | 99.83 |
| C1 | 100 | 1.37 | 3030.03 | -30.04 | 1258 | 61.13 | 86.09 |
| C1 | 1000 | 0.64 | 4951.39 | -22.0 | 1273 | 81.21 | 97.41 |
| C1 | 10000 | 0.15 | 14662.76 | -5.02 | 1278 | 88.08 | 99.92 |

The binding constraint is the book, not the bankroll: 80% / 95% / 99.8% of the stakes at $100 / $1k / $10k are limited by what actually printed. Walk-forward by delay (compounded %/day for $100): d=22 0.90, d=30 0.80, d=35 0.74, d=15 0.84, d=5 0.92 (csv: compounding_by_delay_wf.csv).
Equity chart: `NBA_TOTALS_EQUITY_WF_D22.png` (fixed $50 and compounding from $100; %/day, Sharpe, win rate, trades/day, max DD written on it).

## 6. Placebos, fresh slice, hand-checks

* Random side (same candidates of the chosen configs, side flipped with p = 0.5, 40 reps): 692 trades/rep, mean P&L $-590 (sd 78), -2.45 c/share (5-95%: -2.87 .. -2.13). Expected sign, strongly negative.
* Signal shifted +120 s: 338 trades, +3.17 c/share, win 98.8%, P&L $239. **Not ~0 as pre-registered.** The favourable prices are still printing two minutes after the play, so the profit is not specific to our feed speed.
* Fresh slice (slug date after 2026-12-08, one game day = 2026-12-10): walk-forward 3 trades / 2 games, P&L $6.01, +3.84 c/share, 100% win; fixed C1 20 trades / 7 games, P&L $29.81, +5.34 c/share, 100% win. Far too small for inference.
* Hand-checks (`handchecks.md`): 3 random walk-forward trades (a model lock on a full-game total, an exact over-lock on a full-game total, an exact 1H under-lock) traced ESPN play -> signal time -> raw-tape first print -> outcome computed from ESPN's final / 1H score (not from Polymarket's resolution).
  All three independent first-print scans matched the engine to the second and cent, outcomes match ESPN, pre-buzzer, P&L arithmetic reproduced.

## 7. Data rebuild and checks

* ESPN: scoreboard 2019-10-01..2026-12-11 (scores, for the causal Elo/EWMA pregame features) and full play-by-play for 1,677 games dated >= 2025-10-01 (2025-26 and 2026-27 to 2026-12-10). The total model `tm_models.pkl` (train_max_season 2025 = 2024-25) survived and was NOT refit;
  pregame features reproduce the saved held-out evaluation exactly (2025-26 logloss 0.6008 and total RMSE 19.200, n 1,322). Because only the model's own training seasons predate the study, none of 2025-26 / 2026-27 is in any fit.
* Polymarket: Gamma events (tag 745) -> 1741 games, 29,209 total/1h_total markets; 1671 games matched to ESPN events (the 70 unmatched are 66 Oct-2026 preseason games (not in the ESPN corpus), 3 postponed/rescheduled Jan-2026 games and 1 game of 2026-12-11 not yet played).
  Fills: Data API v2 per-market maker rows (taker_only true/false, comma-batched `condition=`), 3.05M fills, 3,284 batches, no unresolved failures.
* **Outcome check**: total markets vs ESPN final totals 19,222/19,222 = 100.0%; 1h_total vs ESPN 1H totals 9,239/9,251 = 99.87% (the 12 mismatches are 1H totals within a point or two of the line where ESPN's half-end score differs from the resolver's; Gamma's resolution is used for settlement). >= 99% bar: met.
* Exclusions (data quality, decided before P&L): 22 games whose play-by-play does not reproduce the final score, 18 games whose ESPN wallclock tip disagrees with the market's game start (>1.5 h), 25 unresolved markets with fills.
* Fill completeness vs Gamma `volume` (shares): 20,411/23,875 markets within 1%, 22,757 within 5%, 98.6% of all volume recovered; no volume market has zero fills. The missing ~1.4% (maker rows without a matching taker row) can only remove prints, i.e. it is conservative for a taker fill model.
  Fills by month (game-date month): Oct-25 16k, Nov 78k, Dec 150k, Jan 364k, Feb 341k, Mar 649k, Apr 454k, May 238k, Jun 75k, Oct-26 343k, Nov 464k, Dec(1-10) 130k (`by_month` in checks.json).

## 8. Caveats (read before trusting the numbers)

1. **Fill realism.** Fills happen a median 11 s (max 20 s TTL) after the signal: a real order would have to rest as a limit (or be re-sent) rather than be a one-shot FAK at the signal, and we assume we get the printed price for 50% of the print. Typical clips are 5-50 shares; there is no queue-priority or self-impact model.
2. **Not a latency edge** (placebo above). The persistent offers at 96-98 c suggest a structural premium (capital lock-up / makers' inventory) that others can harvest as well; it can disappear if competitors tighten the quotes.
3. **Capacity ~ $2/day at $50 per trade**; the printed book is binding for stakes above ~$25 (80% of $100-bankroll stakes are already book-limited), so there is no realistic path to 20%/day from this alone.
4. **Selection history.** Universe chosen after seeing live per-type results; grid and bar pre-registered but the months were analysed before by earlier (mixed-type) work. The walk-forward itself uses only prior months; the in-sample Sharpe at selection (~7-10) is much higher than the out-of-sample 4.9.
5. **Concentration.** Walk-forward is lumpy (single best day 2026-11-01 = +$77 = 14% of P&L; 5 losing trades in 593, the worst -$23 at a 0.93 fill). One month (2025-11) was untraded, one (2026-05) flat.
6. Fees are the conservative max(real, 3%) (real fee was 0 before 2026-03-30 and 5% from the 2026-27 season at p ~ 0.97 is 0.15 c/share); no taker rebate modelled. Sports platform delay per market (3 s / 1 s / 0 s by cohort) is added to every signal.
7. Gamma resolution is used for settlement; ESPN scores can differ from the official half score on a few 1H markets (12 of 9,251), which affects exact 1H locks only.
8. Process disclosure: a mechanics dry-run of sims.py/report.py/handcheck.py/make_chart.py was executed on a PARTIAL fills download (about half of the fills) to debug code; its tail (partial-data compounding rows) was glanced at, no spec/config/grid change followed. Fixes made after it were mechanical only
   (CSV column kept for the hand-check, chart text, exclusion of games whose play-by-play does not reproduce the final score - decided from a data-quality count, not from P&L). The reported numbers are from the single full run.

## 9. Files

`SPEC.md` (pre-registration), `REPORT.md`, `NBA_TOTALS_EQUITY_WF_D22.png`, `by_delay_summary.csv` / `summary_all.csv` (all kinds x delays x slips), `months_d22.csv`, `selection_log.csv` (training stats of the chosen config per month and delay),
`wf_trades_d22.csv` (every walk-forward trade at d = 22), `compounding_d22.csv`, `compounding_by_delay_wf.csv`, `equity_d22.csv`, `results.json` (pass bar, fresh slice, placebos, chosen configs), `handchecks.md`.
Code `src/totals/`: `fetch_espn_lite.py`, `pregame_lite.py`, `enum_totals.py`, `build_markets.py`, `fetch_fills_totals.py`, `build_data.py` (game map, data checks), `sims.py` (stage 1), `report.py` (stage 2), `handcheck.py`, `make_chart.py`, `write_report.py`.
Rebuilt data (outside the repo, ~1.5 GB): `/home/user/nbadata/espn`, `/home/user/nbadata/totals`.
