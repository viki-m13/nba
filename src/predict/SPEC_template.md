# SPEC — predictive NBA models on Polymarket (pre-registration)

Written {{TIME}}, **before any VAL or TEST price-vs-outcome number was computed** (only DEV was looked at; the only VAL/TEST facts seen before this
file are game counts and home-win base rates printed by `build_game_table.py`, plus the existence/size of markets). Backtest only: no orders, keys or wallets.

## 0. Labels / periods
| period | game dates | use |
|---|---|---|
| training | any NBA season before the trading period (ratings: results since 2019-20; box scores since 2024-25) | fit hyper-parameters on games **before 2025-10-01** only |
| DEV | 2025-10-21 .. 2025-12-31 | choose models/variants (5-fold CV by game), nothing else |
| VAL | 2026-01-01 .. 2026-06-30 incl. playoffs | **run once**; stacks fit on DEV only |
| TEST | 2026-10-21 .. 2026-12-17 (all data available on 2026-12-18) | **run once**; stacks fit on DEV+VAL (all strictly earlier) |
| NEW | TEST games dated >= 2026-12-12 | sub-slice of TEST (the "newest games"), reported separately, not a separate run |

Earlier studies in this repo (`results/totals` etc.) used Mar-Dec 2026 for a different, near-settled in-game totals strategy; this pregame/predictive work is a new hypothesis
family. The overlap in calendar time is disclosed; none of those results is used here.

## 1. Data and decision-time definition
* Markets: Gamma keyset (tag 745) -> moneyline, spreads, totals (earlier dataset), points/rebounds/assists props, 1H moneyline/spreads (enumerated, 1H not traded).
* Trades: Data API v2 `trades?taker_only=true` (one row per aggressor order; YES-equivalent price, size, direction). Only these real prints are used for prices and fills.
* Decision times D = game start - {24 h, 2 h, 30 min}. **Market price at D** = size-weighted mean YES price of prints in (D-30 min, D], else (D-2 h, D]; no print -> no row.
  Only prints with ts <= D enter the price (leakage audit asserts this).
* Rows with price outside [0.05, 0.95] are dropped.

## 2. Models (all point-in-time)
1. **Team strength** (`ratings.py`): online margin-Elo (rating update after each game, carry-over shrink between seasons), home court, plus schedule regression
   (rest differential, back-to-back, 3-in-4, travel km, time-zone shift, altitude) with coefficients fit on pre-2025-10-01 games (`sched_coefs.json`); total model =
   league mean + team "total tendency" (pace x scoring) online + schedule terms. Hyper-parameters in `hparams.json` (grid-fit on pre-DEV games).
   Win/cover/over probabilities = normal with residual sd fit pre-DEV.
2. **Availability proxy** (`avail.py`): value of rotation players who missed the team's *previous* game (public, point-in-time). **No historical timestamped injury report
   exists in our sources**, so true late-scratch/lineup-confirmation news cannot be tested as a trading signal; this proxy is the conservative substitute. Coefficient fit pre-DEV.
3. **Ladder consistency** (`ladder.py`): leave-one-out probit-linear fit across the other lines of the same game at the same time; implied probability of the left-out line.
4. **DK close (cross-market)**: ESPN pickcenter (DraftKings) spread / total / moneyline stored in the ESPN summary. **Timing caveat:** the stored line is the last/closing line,
   so it is only treated as available at **T-30 min** (variants using it are not allowed at T-24h / T-2h). Residual look-ahead <= 30 min of line movement is disclosed, not removed.
5. **Props** (`props_model.py`): recency-weighted minutes x shrunk per-minute rate (last 30 games incl. 2024-25), game-environment (total, blowout, back-to-back), negative-binomial
   (dispersion fit on 2024-25). **No props markets exist in DEV** (first prop markets 2026-01), so props cannot be DEV-gated: pre-specified rule `q = price + 0.5 (q_model - price)`, decisions T-2h and T-30m, only players with >= 10 prior games.
6. **Stacking** (`stack.py`): ridge logistic regression with offset logit(price): `logit q = logit(price) + w0 + w1*logit(price) + sum_j w_j*clip(logit(q_j) - logit(price), -3, 3)`,
   ridge strength C=0.5 on w1..wj (w0 free); variants S0 (price only = recalibration / behavioural bias), S1 (+ratings model), S2 (+ladder), S3 (+DK close), S4 (ratings model + ladder).
7. **In-game** (`ingame.py`): frozen `espn/wp.py` win probability with p0 = Polymarket pregame price; events = scoring runs of >= 8 net points in the last 180 game seconds, periods 1-3, market price
   0.20-0.80, decision = play wall-clock + 45 s (+ market `secondsDelay`), price = VWAP of prints in (D-20 s, D]. Two rules: (A) trade the WP-model edge; (B) follow the run (back the scoring team, nominal edge 3c).

## 3. DEV gate (forecast skill first) — `dev_gate.py`, result in `gate.json`
Per (market type, decision time) the stacking variant with the best 5-fold (by game) CV log-loss gain over the market price is kept **only if** mean gain > 0 and cluster-bootstrap
P(gain <= 0) < 0.25. Result (frozen):
```
{{GATE}}
```
Only gated (type, time) pairs are traded. Types/time pairs that fail the gate are **reported for forecast skill only** (they do not count toward the pass bar).
In-game rules (A)/(B) and props are run as pre-specified ideas (report-only for the gate, but they are subject to the same pass bar when called "the best idea").

## 4. Trading rules (frozen: `sim.py`, `runner.py`)
* For each gated (market, decision) row: side = YES if q_stack >= price else NO; `q_side` = model prob of that side.
* **Taker mode:** limit cost L = tick_floor(q_side - 0.5c slippage - 1c buffer - fee(L)); fill = first real taker print in our direction within 60 s after D at cost <= L; <= 50% of that print; +0.5c slippage; fee = coefficient * p(1-p) per share at the fill price.
* **Maker mode:** resting bid at L = tick_floor(q_side - 1c) until game start - 5 min; filled only by opposite-direction real prints trading **strictly through** L (cost <= L - 1 tick); <= 50% of each print; fills at L; no fee, no rebate credited.
* Fee coefficient by game start: 0.05 from 2026-07-10, else 0.03 (the real schedule is 0 before 2026-02-18/03-30; 0.03 is applied everywhere before 2026-07-10 as a conservative haircut, including DEV and VAL). Zero-fee Oct-2026 markets are also charged 0.05.
* Size: 0.25 x Kelly on a fresh $10,000 account each month, <= $50 per market, <= $100 per game (all of a game's markets are correlated), >= 5 shares, ticks 1c. Capacity curve = same rule with $10/25/50/100/250 caps.
* Hold to settlement; P&L per share = 1{win} - cost - fee.

## 5. Nulls / baselines (same candidates, same fills engine)
market-price-as-model (q = price), random side with matched |edge|, bet-the-favourite (side priced > 0.5), features shuffled within date (same coefficients), simple Elo (forecast skill only), underdog = complement of favourite.

## 6. Reporting
Per period (VAL, TEST, NEW): forecast log loss vs market with game-cluster bootstrap CIs per type/time; Sharpe (daily returns on $10k, x sqrt(200)), ROI per $ staked, return, max drawdown, worst month, trades/day,
fresh $10k monthly accounts, capacity, by market type and by idea; deflated Sharpe with N_trials = 60 (stack variants x types x times, modes, in-game and props rules);
bootstrap P(mean <= 0) on VAL+TEST pooled trade P&L (clustered by game).

## 7. PASS BAR (all must hold, for the headline idea)
1. The model/stack beats market log loss in VAL **and** TEST for the traded market types (point estimate > 0 in both, lower CI not required but reported).
2. Net profitable after costs in VAL **and** TEST.
3. Bootstrap P(mean P&L per trade <= 0) < 5% on VAL+TEST pooled.
4. Beats every null in both periods (higher ROI than random-side, favourite, market-price, shuffled).
5. Worst fresh-$10k-month >= -20%.
Failure of any item = does **not** pass.

## 8. Frozen files (SHA-256)
{{HASHES}}

Run order: `make_spec.py` -> `final_run.py` -> `final_run_ideas.py` -> `report.py` (aggregation only). Both final scripts refuse to run twice.
