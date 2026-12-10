# Walk-forward validation of the NBA lock-harvest strategy (2025-10-21 .. 2026-12-08)

**Honesty note.** The HOLD period (2026-03-01..2026-12-08) was already evaluated once with the frozen spec (C1 Sharpe 3.4). This walk-forward is a *second look* at those months
(and a first, fully walk-forward look at DEV/VAL months, which were however used to design the grid and the frozen configs). It validates the **procedure** - choosing settings
from past data only - and shows realistic month-by-month behaviour. It is **not** a fresh out-of-sample test, and with 16 grid configs picked by an expanding window it is
also a single path through noisy data: treat Sharpe figures as having wide error bars (a 263-day daily-Sharpe has a standard error of roughly +-0.9 on the sqrt(200) scale).

Spec (written before any result): `results/wf/WF_SPEC.md`; deviations/clarifications: `results/wf/DEVIATIONS.md`. Code: `src/wf/` (imports the frozen `src/strat/` engine unchanged).
Engine parity check: the rebuilt HOLD world reproduces `HOLD_RESULT.md` exactly (C1 3130 fills / 3.02 c/sh, C2 3275 / 2.81, C3 271 / 14.51 under market fee).

**Setup in one paragraph.** 16 grid configs (12 LOCK: {NONML, ALL6} x p_min {.95,.97,.98} x edge {.01,.02}; 4 EXACT: p_min {.98,.99} x edge {.005,.01}); d=15 s, TTL 20 s, max_fills 1, $50 cap,
pre-buzzer fills only. For each test month the config with the highest *expanding-window training* Sharpe (daily P&L at $50 cap, zero-filled over training game days, x sqrt200;
>= 50 training trades; tie -> higher c/share) is traded. **Headline fees = conservative: fee_rate = max(market fee_rate, 0.03)** (pre-March-2026 markets carry no fee fields). The
walk-forward starts with test month 2025-11 (trained on 2025-10 only, 8 game days). All series below are evaluated over the same 263 game days (2025-11-01..2026-12-08; 2025-10 is
training only). Note exact (EXACT-family) configs with p_min .98 vs .99 are the same trades (exact states have p = 1), so ties between them are resolved by grid order.

## 1. Month-by-month (headline: conservative fees, selection under conservative fees)

| test_month | chosen_config | train_trades | train_sharpe | trades | c_per_share | win_rate | pnl_at_cap | sharpe_in_month | worst_game | fixedC1_pnl | fixedC1_cps |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2025-11 | L_ALL6_p0.95_e0.01 | 61 | 16.20 | 362 | 6.45 | 0.96 | 619.41 | 6.42 | -49.07 | 236.83 | 4.54 |
| 2025-12 | X_p0.98_e0.005 | 405 | 13.15 | 205 | 3.20 | 1.00 | 90.10 | 10.38 | 0.00 | 326.36 | 4.72 |
| 2026-01 | X_p0.98_e0.005 | 610 | 11.99 | 202 | 2.67 | 1.00 | 65.01 | 8.95 | 0.00 | 215.82 | 2.96 |
| 2026-02 | X_p0.98_e0.005 | 812 | 11.02 | 143 | 2.43 | 1.00 | 36.38 | 9.59 | 0.00 | 215.67 | 4.23 |
| 2026-03 | X_p0.98_e0.005 | 955 | 10.61 | 134 | 14.26 | 1.00 | 220.25 | 4.58 | 0.00 | 537.33 | 6.93 |
| 2026-04 | L_NONML_p0.97_e0.01 | 2924 | 8.68 | 597 | 6.01 | 0.98 | 379.23 | 14.20 | -31.07 | 379.23 | 6.01 |
| 2026-05 | L_NONML_p0.97_e0.01 | 3521 | 9.37 | 152 | -0.81 | 0.95 | -25.96 | -0.57 | -114.74 | -25.96 | -0.81 |
| 2026-06 | L_NONML_p0.97_e0.02 | 2276 | 7.97 | 76 | -0.41 | 0.96 | -8.12 | -1.26 | -25.63 | 19.20 | 0.62 |
| 2026-10 | L_NONML_p0.97_e0.02 | 2352 | 7.69 | 179 | 7.09 | 0.96 | 290.79 | 3.19 | -117.94 | 346.55 | 5.60 |
| 2026-11 | L_ALL6_p0.95_e0.01 | 5863 | 6.05 | 1536 | 0.61 | 0.94 | 208.91 | 1.08 | -273.36 | 96.20 | 0.50 |
| 2026-12 | L_ALL6_p0.95_e0.01 | 7399 | 4.43 | 258 | 2.08 | 0.95 | 100.08 | 4.35 | -108.79 | 79.34 | 3.25 |

Sum of monthly P&L = $1,976. `sharpe_in_month` = within-month daily Sharpe x sqrt200 (very noisy, 5-30 days). Months where market-fee selection picks a different config: 2026-10: L_NONML_p0.97_e0.02 (cons) vs L_ALL6_p0.97_e0.02 (mkt).

Selection detail (training top-3; Sharpe in brackets):

| month | chosen | runner_up | n_eligible |
|---|---|---|---|
| 2025-11 | L_ALL6_p0.95_e0.01 |  | 1 |
| 2025-12 | X_p0.98_e0.005 | X_p0.99_e0.005(13.2),L_NONML_p0.97_e0.01(12.1) | 16 |
| 2026-01 | X_p0.98_e0.005 | X_p0.99_e0.005(12.0),L_NONML_p0.97_e0.01(11.5) | 16 |
| 2026-02 | X_p0.98_e0.005 | X_p0.99_e0.005(11.0),L_ALL6_p0.97_e0.02(9.4) | 16 |
| 2026-03 | X_p0.98_e0.005 | X_p0.99_e0.005(10.6),L_NONML_p0.97_e0.01(9.2) | 16 |
| 2026-04 | L_NONML_p0.97_e0.01 | L_ALL6_p0.97_e0.01(8.3),L_NONML_p0.97_e0.02(8.2) | 16 |
| 2026-05 | L_NONML_p0.97_e0.01 | L_ALL6_p0.97_e0.01(8.9),L_NONML_p0.97_e0.02(8.8) | 16 |
| 2026-06 | L_NONML_p0.97_e0.02 | L_ALL6_p0.97_e0.02(7.9),L_NONML_p0.97_e0.01(7.3) | 16 |
| 2026-10 | L_NONML_p0.97_e0.02 | L_ALL6_p0.97_e0.02(7.7),L_NONML_p0.97_e0.01(7.2) | 16 |
| 2026-11 | L_ALL6_p0.95_e0.01 | L_NONML_p0.97_e0.01(5.8),L_NONML_p0.95_e0.01(5.7) | 16 |
| 2026-12 | L_ALL6_p0.95_e0.01 | L_ALL6_p0.97_e0.02(4.3),L_ALL6_p0.97_e0.01(4.2) | 16 |

## 2. Overall (263 game days from 2025-11; $50 cap; headline = conservative fees)

### Conservative fees (headline)

| series | trades | trades_per_day | c_per_share | win | pnl_at_cap | pnl_per_day | sharpe_sqrt200 | sharpe_sqrt252 | game_t | worst_game | worst_month | max_drawdown |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| WF (start 2025-11) | 3844 | 14.62 | 2.72 | 0.96 | 1,976.09 | 7.51 | 2.59 | 2.90 | 2.99 | -273.36 | -25.96 | -492.51 |
| WF (start 2025-12) | 3482 | 14.88 | 2.15 | 0.96 | 1,356.68 | 5.80 | 2.05 | 2.30 | 2.24 | -273.36 | -25.96 | -492.51 |
| fixed C1_LOCK_NONML | 5102 | 19.40 | 3.34 | 0.98 | 2,426.58 | 9.23 | 4.11 | 4.61 | 4.95 | -182.30 | -25.96 | -369.85 |
| fixed C2_LOCK_ALL | 5153 | 19.59 | 3.97 | 0.95 | 3,478.52 | 13.23 | 4.23 | 4.75 | 5.00 | -272.13 | -23.76 | -443.11 |
| fixed C3_EXACT | 1195 | 4.54 | 4.73 | 0.99 | 855.51 | 3.25 | 3.02 | 3.39 | 3.49 | -13.24 | -12.55 | -13.24 |

### Market's own fee_rate (NaN -> 0) for reference

| series | trades | trades_per_day | c_per_share | win | pnl_at_cap | pnl_per_day | sharpe_sqrt200 | sharpe_sqrt252 | game_t | worst_game | worst_month | max_drawdown |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| WF (start 2025-11) | 3876 | 14.74 | 2.71 | 0.96 | 1,985.46 | 7.55 | 2.55 | 2.86 | 2.95 | -273.36 | -25.96 | -492.51 |
| WF (start 2025-12) | 3514 | 15.02 | 2.12 | 0.96 | 1,351.19 | 5.77 | 1.99 | 2.24 | 2.18 | -273.36 | -25.96 | -492.51 |
| fixed C1_LOCK_NONML | 5102 | 19.40 | 3.42 | 0.98 | 2,482.59 | 9.44 | 4.19 | 4.71 | 5.06 | -182.30 | -25.96 | -369.85 |
| fixed C2_LOCK_ALL | 5153 | 19.59 | 4.09 | 0.95 | 3,580.61 | 13.61 | 4.35 | 4.88 | 5.15 | -272.13 | -23.76 | -443.11 |
| fixed C3_EXACT | 1195 | 4.54 | 4.79 | 0.99 | 866.18 | 3.29 | 3.05 | 3.43 | 3.53 | -13.24 | -12.55 | -13.24 |

The 'start 2025-12' variant has 232 game days (it is the main run with 2025-11 dropped; the Nov-2025 fold chose its config from only 8 training game days and 61 trades). Max drawdown is the peak-to-trough drop of cumulative $ P&L at the $50 cap. Game-clustered t is on per-game P&L of traded games.

**Walk-forward restricted to the HOLD months (2026-03..2026-12, 151 days; conservative fees):** 2932 trades, 2.07 c/share, Sharpe 2.19, P&L $1,165, game-t 1.92 - compare frozen C1 on HOLD: Sharpe 3.36, 3.02 c/share (market fees; conservative fees lower C1 by only ~0.1 Sharpe, see section 2). The walk-forward does not beat simply holding frozen C1 there.

## 3. Sensitivity (conservative fees; chosen configs fixed from the baseline selection unless stated)

| series | trades | trades_per_day | c_per_share | win | pnl_at_cap | pnl_per_day | sharpe_sqrt200 | sharpe_sqrt252 | game_t | worst_game | worst_month | max_drawdown |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| WF (start 2025-11) | 3844 | 14.62 | 2.72 | 0.96 | 1,976.09 | 7.51 | 2.59 | 2.90 | 2.99 | -273.36 | -25.96 | -492.51 |
| WF ex price<=0.02 (post-filter) | 3831 | 14.57 | 1.82 | 0.96 | 1,309.28 | 4.98 | 1.98 | 2.22 | 2.32 | -273.36 | -25.96 | -492.44 |
| WF ex<=0.02 (selection redone ex<=0.02) | 3540 | 13.46 | 3.74 | 0.97 | 1,918.92 | 7.30 | 4.85 | 5.44 | 6.23 | -117.94 | -25.96 | -112.48 |
| WF +1c slip | 3844 | 14.62 | 1.77 | 0.96 | 1,278.97 | 4.86 | 1.69 | 1.90 | 1.95 | -278.48 | -117.74 | -637.29 |
| WF +2c slip | 3844 | 14.62 | 0.89 | 0.96 | 642.52 | 2.44 | 0.85 | 0.95 | 0.99 | -283.47 | -436.42 | -778.57 |
| WF d=30s | 2972 | 11.30 | 1.90 | 0.96 | 1,130.81 | 4.30 | 1.87 | 2.10 | 2.04 | -292.21 | -68.80 | -409.84 |
| fixed C1_LOCK_NONML | 5102 | 19.40 | 3.34 | 0.98 | 2,426.58 | 9.23 | 4.11 | 4.61 | 4.95 | -182.30 | -25.96 | -369.85 |
| fixed C1_LOCK_NONML ex<=0.02 | 5091 | 19.36 | 2.78 | 0.98 | 2,007.13 | 7.63 | 3.87 | 4.35 | 4.71 | -182.30 | -25.96 | -369.85 |
| fixed C1_LOCK_NONML +1c slip | 5102 | 19.40 | 2.38 | 0.98 | 1,719.37 | 6.54 | 2.97 | 3.33 | 3.54 | -186.40 | -83.56 | -458.57 |
| fixed C1_LOCK_NONML d=30s | 4392 | 16.70 | 2.77 | 0.97 | 1,698.19 | 6.46 | 3.82 | 4.29 | 4.25 | -150.62 | -68.80 | -190.76 |
| fixed C3_EXACT | 1195 | 4.54 | 4.73 | 0.99 | 855.51 | 3.25 | 3.02 | 3.39 | 3.49 | -13.24 | -12.55 | -13.24 |
| fixed C3_EXACT ex<=0.02 | 1183 | 4.50 | 2.50 | 1.00 | 436.58 | 1.66 | 5.85 | 6.57 | 8.13 | -13.24 | -12.55 | -13.24 |
| fixed C3_EXACT +1c slip | 1195 | 4.54 | 3.83 | 0.99 | 690.56 | 2.63 | 2.47 | 2.77 | 2.85 | -13.88 | -13.80 | -13.88 |
| fixed C3_EXACT d=30s | 377 | 1.43 | 6.78 | 0.99 | 403.89 | 1.54 | 2.22 | 2.50 | 2.59 | -0.42 | 0.07 | -0.42 |

Notes: 'ex price<=0.02' deletes every fill printed at <= $0.02 from the chosen trades (selection unchanged). The 'selection redone' row re-runs the expanding-window selection after removing those fills from training too, then also removes them from test trades - it picks different configs (see below) and is a *different* walk-forward path, not a pure sensitivity. +1c/+2c: fill price + slip for P&L (limit test unchanged, as in the frozen engine). d=30: signal = play + 30 s.

Chosen configs when selection is redone ex <=$0.02 prints:

| month | chosen | n_train | sharpe |
|---|---|---|---|
| 2025-11 | L_ALL6_p0.95_e0.01 | 61 | 16.20 |
| 2025-12 | L_ALL6_p0.95_e0.02 | 282 | 14.86 |
| 2026-01 | L_ALL6_p0.95_e0.01 | 1078 | 15.16 |
| 2026-02 | X_p0.98_e0.005 | 810 | 10.91 |
| 2026-03 | L_NONML_p0.95_e0.01 | 2344 | 10.89 |
| 2026-04 | X_p0.98_e0.005 | 1085 | 9.70 |
| 2026-05 | L_NONML_p0.97_e0.01 | 3517 | 9.90 |
| 2026-06 | L_NONML_p0.97_e0.02 | 2272 | 8.34 |
| 2026-10 | L_NONML_p0.97_e0.02 | 2348 | 8.01 |
| 2026-11 | X_p0.98_e0.005 | 1129 | 7.52 |
| 2026-12 | X_p0.98_e0.005 | 1204 | 6.46 |

## 4. Compounding (f = 0.25 of equity per signal, capped by real printed book capacity: 50 % of prints <= limit in a 10 s sweep; settle at last play + 600 s; conservative fees)

| label | B0 | geo_mean_growth_%/day | arith_mean_%/day | final_equity | max_dd_% | n_stakes | avg_stake | stakes_limited_by_book_% |
|---|---|---|---|---|---|---|---|---|
| WF headline | 100 | 1.84 | 2.07 | 12,210.54 | -26.37 | 3627 | 111.96 | 93.93 |
| WF headline | 1000 | 1.02 | 1.10 | 14,584.30 | -24.16 | 3672 | 126.68 | 97.06 |
| WF headline | 10000 | 0.37 | 0.39 | 26,222.08 | -18.46 | 3681 | 153.86 | 99.65 |
| WF ex<=0.02 | 100 | 1.72 | 1.89 | 8,976.20 | -27.69 | 3577 | 102.96 | 91.56 |
| WF ex<=0.02 | 1000 | 0.97 | 1.05 | 12,537.37 | -25.51 | 3650 | 122.86 | 96.79 |
| WF ex<=0.02 | 10000 | 0.34 | 0.36 | 24,680.11 | -18.84 | 3673 | 153.19 | 99.65 |
| fixed C1 | 100 | 1.79 | 1.85 | 10,528.06 | -18.70 | 4804 | 64.97 | 96.92 |
| fixed C1 | 1000 | 0.97 | 0.99 | 12,654.29 | -15.81 | 4822 | 69.36 | 99.29 |
| fixed C1 | 10000 | 0.32 | 0.33 | 23,413.98 | -8.88 | 4822 | 74.93 | 99.92 |
| fixed C3 | 100 | 1.24 | 1.29 | 2,554.13 | -3.00 | 1092 | 43.50 | 80.77 |
| fixed C3 | 1000 | 0.60 | 0.62 | 4,839.40 | -1.61 | 1153 | 71.18 | 95.66 |
| fixed C3 | 10000 | 0.16 | 0.16 | 15,335.12 | -0.51 | 1153 | 108.01 | 99.22 |

Market-fee walk-forward for reference:

| label | B0 | geo_growth_pct_day | final | max_dd_pct |
|---|---|---|---|---|
| WF market-fee | 100 | 1.80 | 10,885.45 | -35.16 |
| WF market-fee | 1000 | 0.98 | 13,024.13 | -30.38 |
| WF market-fee | 10000 | 0.35 | 24,930.18 | -18.15 |

Capacity, not edge, is the limit: 94-100 % of stakes are book-bound, average stake is only $100-150 whatever the bankroll, so growth falls from ~1.8 %/day at $100 to ~0.4 %/day at $10k. The 20 %/day target is nowhere near met. The $100 geometric growth (~1.8 %/day, final x120 over 263 game days) is path-dependent and driven by the tiny starting size fitting inside the book (headline vs ex<=0.02: 1.84 vs 1.73 %/day).

## 5. Hand-checks of 3 walk-forward trades (raw fills + ESPN plays)

```
{
 "cfg": "X_p0.98_e0.005",
 "world": "VAL",
 "day": "2026-01-17",
 "typ": "total",
 "market_id": 1210116,
 "slug": "",
 "line": 254.5,
 "yes_team": NaN,
 "away": "uta",
 "home": "dal",
 "side": "YES",
 "p_model": 1.0,
 "limit": 0.995,
 "sig_ts": 1768695630,
 "fill_ts": 1768695638,
 "fill_px": 0.9900000095367432,
 "print_size": 15.0,
 "shares": 7.5,
 "yes_final": 1.0,
 "pnl_cons": 0.073,
 "game_last_play_wc": 1768695688,
 "pre_buzzer": true
}
state play (the ESPN play that triggered the signal):
{"seq": 479, "period": 4, "clock_s": 57.0, "home_score": 135, "away_score": 120, "wc": 1768695615, "type_text": "Alley Oop Dunk Shot"}
plays seq-1..seq+1:
       seq  period  clock_s  home_score  away_score          wc                       type_text
60293  478       4     61.0         133         120  1768695609               Defensive Rebound
60294  479       4     57.0         135         120  1768695615             Alley Oop Dunk Shot
60295  480       4     41.3         135         120  1768695636  Turnaround Fade Away Jump Shot
raw tape +-3 s of fill:
                 ts  yes_price  size   tby  maker_id  taker_id
1928016  1768695638       0.99  15.0  True    901472   1311653
1928017  1768695638       0.99  25.5  True    537354   1311653
1928018  1768695638       0.99   5.0  True   1468643   1311653
1928019  1768695638       0.99   8.0  True    442584   1311653
1928020  1768695638       0.99  27.0  True    768597   1311653
1928021  1768695638       0.99  10.0  True    455415   1311653
independent first-print-after-signal scan of raw fills: {"ts": 1768695638, "px": 0.9900000095367432, "matches": true}
```
```
{
 "cfg": "X_p0.98_e0.005",
 "world": "VAL",
 "day": "2026-01-09",
 "typ": "1h_spread",
 "market_id": 1141259,
 "slug": "",
 "line": -0.5,
 "yes_team": "nop",
 "away": "nop",
 "home": "was",
 "side": "YES",
 "p_model": 1.0,
 "limit": 0.995,
 "sig_ts": 1768007384,
 "fill_ts": 1768007390,
 "fill_px": 0.9900000095367432,
 "print_size": 25.0,
 "shares": 12.5,
 "yes_final": 1.0,
 "pnl_cons": 0.121,
 "game_last_play_wc": 1768011969,
 "pre_buzzer": true
}
state play (the ESPN play that triggered the signal):
{"seq": 263, "period": 2, "clock_s": 0.0, "home_score": 50, "away_score": 60, "wc": 1768007369, "type_text": "End Period"}
plays seq-1..seq+1:
       seq  period  clock_s  home_score  away_score          wc          type_text
31882  262       2      0.0          50          60  1768007368  Offensive Rebound
31883  263       2      0.0          50          60  1768007369         End Period
31884  264       3    720.0          50          60  1768008262       Substitution
raw tape +-3 s of fill:
                 ts  yes_price   size   tby  maker_id  taker_id
1104898  1768007390       0.99  25.00  True    102224   1350923
1104899  1768007390       0.99   0.68  True   1106766   1350923
independent first-print-after-signal scan of raw fills: {"ts": 1768007390, "px": 0.9900000095367432, "matches": true}
```
```
{
 "cfg": "L_ALL6_p0.95_e0.01",
 "world": "HOLD",
 "day": "2026-11-30",
 "typ": "spread",
 "market_id": 7466325,
 "slug": "",
 "line": -2.5,
 "yes_team": "cha",
 "away": "was",
 "home": "cha",
 "side": "YES",
 "p_model": 0.9856,
 "limit": 0.9756,
 "sig_ts": 1796089842,
 "fill_ts": 1796089857,
 "fill_px": 0.9599999785423279,
 "print_size": 6.0,
 "shares": 3.0,
 "yes_final": 1.0,
 "pnl_cons": 0.114,
 "game_last_play_wc": 1796091607,
 "pre_buzzer": true
}
state play (the ESPN play that triggered the signal):
{"seq": 343, "period": 4, "clock_s": 720.0, "home_score": 91, "away_score": 71, "wc": 1796089827, "type_text": "Substitution"}
plays seq-1..seq+1:
        seq  period  clock_s  home_score  away_score          wc     type_text
352844  342       3      0.0          91          71  1796089657    End Period
352845  343       4    720.0          91          71  1796089827  Substitution
352846  344       4    720.0          91          71  1796089827  Substitution
raw tape +-3 s of fill:
                  ts  yes_price        size   tby  maker_id  taker_id
12869618  1796089857       0.96     6.00000  True   2027174   2110598
12869619  1796089857       0.96   278.84375  True   2027174   2101790
12869620  1796089857       0.96     5.00000  True   2027174   2179719
12869621  1796089859       0.96   710.00000  True   2027174   2101790
12869622  1796089860       0.96  1000.00000  True   2027174   2101790
independent first-print-after-signal scan of raw fills: {"ts": 1796089857, "px": 0.9599999785423279, "matches": true}
```
In all three: signal ts = ESPN play wallclock + 15 s; the first raw print in our direction at ts >= signal+1 is the recorded fill (price <= limit, within 20 s); shares = min($50/px, 50 % of print size); fill precedes the game's last ESPN play; outcome matches `yes_final`.

## 6. Reading the result

- The procedure stays profitable (the whole lock family is positive, so any reasonable pick is), but it does **not beat simply running frozen C1** on the same days (see section 2); the selection step adds noise rather than value. Selection by training Sharpe is
  dominated by the EXACT family while training data are DEV-like (very low variance, ~2 c/share) - Dec 2025..Mar 2026 trade only exact states and earn just ~$410 in four months - then flips to LOCK configs from 2026-04 as the
  training window accumulates lock-trade volume. In Nov-Dec 2026 it settles on L_ALL6_p0.95_e0.01 (includes moneyline, lowest p_min): 2026-11 earns only 0.6 c/share with the worst game of the whole walk-forward (-$273).
- Fold 2025-11 is a weak-evidence fold (one eligible config, 61 training trades) and contributes $619 of the $1,976 total (31 %), mostly in a handful of days; excluding it (start 2025-12) Sharpe falls to ~2.0.
- Concentration in odd prints: removing fills printed at <= $0.02 cuts P&L by about one third (headline 2.72 -> 1.82 c/share, Sharpe 2.6 -> 2.0); fixed C1 is much less affected (3.34 -> 2.78 c/share).
- Slippage: +1c leaves the walk-forward positive (1.77 c/share, Sharpe 1.7); +2c leaves 0.9 c/share and Sharpe 0.85 - the edge is about 2.7 c/share of cushion. d = 30 s cuts fills by ~23 % and Sharpe to 1.9.
- Month-by-month the strategy is positive in 9 of 11 months (losers: 2026-05 -$26, 2026-06 -$8), but some months are driven by a single day/odd print, so monthly signs are weak evidence.
- Sharpe (sqrt200) of the walk-forward headline is ~2.6 (2.0 from Dec 2025); fixed C1 over the same days ~4.1. Neither reaches the Sharpe 5 target; the ex<=0.02 *re-selected* path scores 4.8 but that is one of several
  paths examined and was not the pre-declared headline.

Artifacts: `wf_equity_fixed_cap.png`, `wf_equity_compound.png`, `hold_equity_nogap.png`, `wf_trades.csv` (headline fills incl. pnl_headline), `wf_monthly.csv`, `wf_summary.csv`, `wf_compounding.csv`, `wf_selection.csv`, `wf_results.json`.
