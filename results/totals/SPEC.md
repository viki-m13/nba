# TOTALS-ONLY lock-harvest walk-forward - PRE-REGISTRATION (written 2026-12-11, before any P&L was computed)

RESEARCH ONLY. No orders, wallets or keys. Public APIs only (ESPN site API, Polymarket Gamma + Data API v2), User-Agent `research-client/1.0`, <= 4 concurrent requests, backoff.

## 0. Disclosure of how the universe was chosen (not a pristine hypothesis)
Totals-only was chosen AFTER seeing (a) last night's live recording (results/live, results/nowcast): blow-out SPREAD locks lost badly (57% win at model p >= 0.97) while TOTAL locks
were positive under every trigger (oracle +11.6 c/share, Polymarket sports-feed trigger +4.0 c, nowcast +1.6 c); and (b) the earlier historical HOLD backtest where totals earned ~2x spreads per share.
So the per-type split was seen before choosing totals. The historical months themselves (2025-10..2026-12-08) were already analysed for total+spread+moneyline mixtures in earlier work;
only games after 2026-12-08 are fresh (reported separately, section 7).

## 1. Universe and data
* Polymarket NBA single-game events (slug `nba-<away>-<home>-YYYY-MM-DD...`), game dates 2025-10-21 .. latest resolved; markets of type `total` (full game O/U) and `1h_total` (first-half O/U). Nothing else is traded.
  Reported: ALL (total + 1h_total), TOTAL only, 1H_TOTAL only (same fills, filtered by type; configs are chosen on ALL).
* Fills: Polymarket Data API v2 per-market maker rows (same tape semantics as src/poly: one row per resting order hit, wash rows with maker==taker wallet removed).
* Game state: ESPN play-by-play (wallclock per play, running-max repaired score). Total model `src/espn/params/tm_models.pkl` (fit on seasons <= 2024-25 ONLY; untouched here) with causal Elo/EWMA pregame
  features rolled forward through 2019-20..now using the saved pregame params (no refit). `total` model probability P(final total > line); `1h_total` is model-free (exact: 1H score already above the line, or 1H finished).
* Data checks (reported before any P&L): total-market resolutions vs ESPN final totals >= 99% match; 1h_total vs ESPN 1H totals; fills per month; Gamma-volume completeness.

## 2. Signal, execution and costs (identical engine to src/exec: taker first-print fill model)
* State s (after each ESPN play, `wc` = running-max wallclock). Candidate side = YES (over) if p >= p_min, NO (under) if 1-p >= p_min. limit = p_side - edge, rounded DOWN to the market tick.
* Signal time = wc + d + N + D_market, d = feed delay, N = stability guard (below), D_market = Polymarket per-market `secondsDelay` (3 s / 1 s / 0 s by market cohort).
* Fill = first print in our direction with ts >= signal+1 (strictly after the signal second), within TTL = 20 s of the signal, printed price <= limit; price taken = the printed price only.
  Shares = min($50 / price, 50% of the print), floored to 0.01; < 5 shares = no fill; prints at price <= $0.02 excluded; one fill per (market, side); fills at/after the game's last play are dropped (pre-buzzer only).
* Costs: taker fee = shares * rate * p * (1-p), rate = max(real per-market fee_rate, 3%) (zero-fee markets also get the 3% floor = conservative), rounded 5 dp. Slippage added to the price: 0.5 c (headline), 1 c and 2 c stress (0 c reference).
* Delays d (seconds after the ESPN play wallclock): **22 (headline = Polymarket sports-feed trigger)**, 30, 35 (ESPN), 15, 5 (references). Platform delay D added on top in all cases.
* Optional guard N in {0, 10}: a state is a candidate only if the total score does not change within N wallclock seconds after it; the signal is then fired at wc + N + d (i.e. we wait N seconds to see the score is stable).

## 3. Config grid (8 configs) - `T_p{p_min}_e{edge}_s{N}`
p_min in {0.97, 0.99} x edge in {0.01, 0.02} x N in {0, 10}. TTL 20, one fill, cap $50 fixed for all. No other knob is tuned.
Fixed reference config "C1-totals" = p_min 0.97, edge 0.01, N 0 (the frozen C1 parameters restricted to totals).

## 4. Walk-forward
Monthly (calendar month of the game's slug date). For test month M the config is chosen on ALL months < M only, by daily Sharpe of P&L (all game days in the training span, zero-filled, x sqrt(200)),
tie-break c/share then grid order; eligibility >= 50 training trades; if no config is eligible the month is not traded. First traded month 2025-11 (training = Oct 21-31, may be ineligible - then it is simply skipped).
Selection is redone separately for each delay d (using that delay's own training P&L at slip 0.5 c, conservative fee). Also reported: fixed C1-totals over all test months.
Test span for rates = every game day (with any total market) from 2025-11-01 on, zero-filled.

## 5. Statistics and PASS BAR (walk-forward, d = 22, slip 0.5 c, conservative fee)
Pass requires ALL of:
1. >= +1.0 c/share (P&L / shares, fixed $50 cap per trade);
2. game-clustered t >= 2.0 (reported two ways, the smaller must pass: (i) mean per-game P&L over traded games / SE; (ii) cluster-robust ratio t of c/share, clusters = games);
3. daily Sharpe (x sqrt(200)) >= 2 (the user's target is Sharpe 5; also reported: sqrt(252), sqrt(365));
4. total P&L > 0 after removing the 10 best games;
5. P&L > 0 at slip 1 c (same chosen configs as the headline, re-costed with 1 c slip).
Targets reported against, not part of the pass bar: Sharpe 5, +20%/day compounding.

## 6. Placebos and compounding
* Random-side: same candidates of the walk-forward-chosen configs at d = 22, side flipped with p = 0.5 (limit unchanged), 40 reps. Time-shifted: same sides/limits, signal shifted +120 s. Expect ~0 / negative.
* Compounding from $100 / $1k / $10k: stake = 25% of equity per signal, capped by real print capacity (50% of prints <= limit within 10 s after the fill print), min 5 shares, positions settle at last play + 600 s,
  VWAP of the capacity prints + slip, same fee. Hand-check 3 trades end to end (ESPN play -> signal -> raw tape -> outcome).

## 7. Fresh-only slice
Games with slug date after 2026-12-08 (never in any earlier analysis): reported separately for the walk-forward headline and C1-totals, however few trades. (These games are also contained in the 2026-12 month rows.)

## 8. Run-once rule
The pre-registered runs are executed once after the data checks. Any additional run is labelled exploratory in the report.
