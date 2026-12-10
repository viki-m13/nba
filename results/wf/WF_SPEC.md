# WALK-FORWARD SPEC (written 2026-12-10 BEFORE any walk-forward result was computed; do not edit - deviations go to DEVIATIONS.md)

**Honesty note.** HOLD (2026-03-01..2026-12-08) was already evaluated once with the frozen spec (C1 Sharpe 3.4). This walk-forward is a second look at
those months: it validates the *procedure* (settings chosen from past data only) and shows month-by-month behaviour; it is NOT a fresh out-of-sample test.
Engine, signals, model panels are exactly `src/strat/` (frozen, imported unchanged): honest taker, signal = ESPN play wallclock + d, first real print in our
direction strictly after the signal second, TTL 20 s, price <= limit = p_side - edge, size <= 50 % of print, $50 cap per signal, max_fills=1, only fills
before the game's last ESPN play (post-buzzer reported separately, not in any headline). Hold to resolution.

## Data / folds
All game dates 2025-10-21..2026-12-08 (DEV + VAL + HOLD worlds, each built with the frozen loader code; fills tapes are per world, markets of one game never span worlds).
Folds = calendar months (by market game_date) with games: 2025-10, 11, 12, 2026-01, 02, 03, 04, 05, 06, 10, 11, 12(partial to 12-08). Off-season (07-09) has no games.

## Candidate grid (16 configs, fixed now)
Common: d=15, ttl=20, max_fills=1, cap=50, pre_only=True.
- LOCK family, types in {NONML, ALL6} x p_min in {0.95, 0.97, 0.98} x edge in {0.01, 0.02} = 12 configs.
  NONML = (total, spread, 1h_moneyline, 1h_spread, 1h_total); ALL6 = NONML + moneyline.
  Frozen C1_LOCK_NONML = (NONML, 0.97, 0.01) and frozen C2_LOCK_ALL = (ALL6, 0.95, 0.02) are cells of this grid.
- EXACT family (exact_only=True, types ALL6): p_min in {0.98, 0.99} x edge in {0.005, 0.01} = 4 configs; frozen C3_EXACT = (0.99, 0.005).
Config names: `L_<NONML|ALL6>_p<p_min>_e<edge>`, `X_p<p_min>_e<edge>`.

## Selection rule (fixed)
For test month M: train on ALL months strictly before M (expanding window). Per config: training daily P&L (sum of fill P&L at $50 cap per game day, zero-filled
over every game day in the training months, game days = days with >=1 resolved market with fills), Sharpe = mean/sd*sqrt(200). Eligible: >= 50 training trades.
Pick the highest training Sharpe; tie-break higher training c/share. If no config is eligible -> no trading that month (flat). Then trade month M with that config
unchanged. No other tuning. First test month 2025-11 (trained on 2025-10 only; there are only ~8 game days in training, so this is a weak-evidence fold); variant "start 2025-12"
(first test month 2025-12, trained on 10-11) is reported too - since the window is expanding, it is exactly the main run with Nov dropped.
2025-10 has no training data -> never traded by walk-forward; all comparison series (walk-forward, fixed C1, fixed C3) are evaluated over the SAME game days: 2025-11-01 onward.

## Fees
(a) market fee: each market's own fee_rate (NaN -> 0). (b) CONSERVATIVE (headline): fee_rate = max(market fee_rate, 0.03). fee/share = fee_rate * px * (1-px).
Selection is done separately under each fee version using that version's training P&L. Headline = conservative.

## Comparisons on the same axis
(a) fixed frozen C1 over all months, (b) fixed frozen C3 (and C2 listed in tables), each with the same two fee versions.

## Sensitivity (headline = conservative fee; chosen configs fixed from the baseline selection, stress applied to the test-month trades)
- ex fills at price <= $0.02 (post-filter of the headline trades; also a variant where selection itself is redone on the ex-<=0.02 data);
- +1c and +2c slippage (px + slip; limit test uses printed price as in the frozen engine);
- d = 30 s.

## Statistics
Daily P&L at $50 cap, zero-filled over all test game days; Sharpe x sqrt(200) (also sqrt252/365 available); game-clustered t on per-game P&L of traded games; trades/day; c/share;
worst game; worst month; max drawdown ($, cumulative P&L at cap); win rate.
Compounding (src/strat/compound.py logic unchanged): stake = min(f*equity, cash, 50 % of print size <= limit within 10 s sweep), f = 0.25 (frozen), start $100/$1k/$10k,
positions settle at last ESPN play + 600 s, geometric-mean daily growth over test game days, final equity.

## Outputs
WF_REPORT.md, wf_equity_fixed_cap.png, wf_equity_compound.png, hold_equity_nogap.png, wf_trades.csv, wf_monthly.csv; 3 hand-checked trades in the report.
