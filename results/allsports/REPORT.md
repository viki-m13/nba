> **⚠️ 2026-12-19 CORRECTION — soccer result WITHDRAWN.** The soccer "lock" profits are survivorship bias: ESPN drops goals later disallowed by VAR, and cheap offers cluster on exactly those goals. See `REVIEW_FILLS.md`.

# All-sports extension of the NBA "near-settled" strategy: REPORT

BACKTEST ONLY. No orders, wallets or keys were used. Rules, configs and code hashes are in SPEC.md (written before any VAL/TEST number; two post-hoc items are disclosed in SPEC sections 8 and 9).

## Plain-language summary

- **Soccer passes, and only soccer.** Four soccer line types pass the pre-set bar (positive after costs in VAL and TEST, P(mean<=0) < 5%, win rate at least 1pp above break-even, settlement agreement >= 99%):
  - **Totals Over once goals exceed the line** (pure lock).
  - **1H totals Over once exceeded** (pure lock).
  - **Both-teams-to-score once both have scored** (pure lock).
  - **Totals Under, late with few minutes left** (near-lock, Poisson model fit on DEV only).
- **Pooled VAL+TEST for the four passing soccer strata (delay 35 s, per-game cap 3):** 613 trades, about 4.5 trades per game-day, 100% win, +9.3 c/share, roughly **\$14.6/day at <=\$50 per trade**. Average fill is only about \$30 because tape prints are thin. This is added on top of NBA.
- **Fails:** soccer moneyline near-lock (90.1% win, -3.9 c/share) and soccer spread near-lock (93.6%, -0.9 c). Both are model misses in late-goal flurries.
- **Too few trades to judge:** MLB Over lock (26 trades, 100%, +27 c, below n=30), NHL Under (16 trades). NHL Over, MLB Under, NFL, CFB and NCAAB had too few DEV trades or no config to test.
- **Not tested:** tennis, esports, player props, team totals (no usable timestamped data in the time available).
- **Pure locks vs near-locks:** pure locks (over, 1H over, BTTS) give about 3.6 trades/game-day and about \$12.7/day. The near-lock (Under) gives about 1 trade/game-day and about \$1.9/day. The profitable near-lock needed no losses, but the failed ones (moneyline, spread) show model-based near-locks in soccer are much riskier.

## Main risks (read before believing the numbers)

1. **VAR survivorship.** ESPN keyEvents omit goals that VAR overturned (about 540 of 14.7k goals, about 3.7%). The backtest therefore never sees "goal shown, then cancelled". Post-hoc stress (SPEC 9: phantom goals shown 90 s before overturn) cuts the pooled result to 648 trades, 96.5% win, +7.9 c/share, about \$13.7/day. Over lock still has t = 8.4 and P(mean<=0) = 0, but about 17 losses appear, and phantom fills average only about 0.54 price (cheap fills are disproportionately VAR windows). Real live risk may be worse if VAR reviews are longer than 90 s.
2. **Live data latency.** The live NBA recording showed ESPN receipt lagging about 34 s with the book already repriced. This backtest uses ESPN wallclock plus 35 s. The edge persists at d = 60, 90 and 120 s for soccer over and under (+11.0, +13.7, +11.8 c for over; +6.8, +6.5, +6.1 c for under), which is encouraging but means profits come from stale resting asks and a slow tail (92-96% of soccer locks reprice within 10 s). Competition and queue position are not modelled.
3. **ESPN timestamp artifact (non-soccer).** Scoring plays can carry earlier wallclocks than later plays showing the old score. The first MLB over result (141 trades, +21.9 c) was an artifact and was amended (SPEC 8, v1 files kept). After the amendment MLB is 26 trades in VAL+TEST, too few to pass.
4. **Thin depth and slow capital turnover.** About \$30 per trade; median hold from fill to settlement about 40-110 min (1H over about 113 min). The capacity is book-limited, not capital-limited.
5. **Coverage.** UCL/UEL mapped to ESPN only about 54%/47%; CBB 20%; Turkey and Conference League dropped (no usable timestamps / no mapping).

## Settlement agreement (ESPN vs Polymarket)
Soccer totals 99.99%, 1H totals, BTTS and moneyline 100%, spreads 99.99%, MLB totals 99.86%, NHL/NFL/CFB/CBB totals 100%. All >= 99%.

## Results table (VAL+TEST, delay 35 s, chosen config)

| stratum | edge | n | win | c/share | break-even | P(mean<=0) | verdict |
|---|---|---|---|---|---|---|---|
| soccer over_lock | 3c | 333 | 100% | +9.40 | 0.906 | 0 | PASS |
| soccer 1h_over_lock | 3c | 115 | 100% | +10.92 | 0.891 | 0 | PASS |
| soccer btts_lock | 3c | 39 | 100% | +11.14 | 0.889 | 0 | PASS |
| soccer under_near | 3c | 130 | 100% | +6.89 | 0.931 | 0 | PASS |
| soccer ml_near | 3c | 294 | 90.1% | -3.91 | 0.940 | 0.98 | FAIL |
| soccer spread_near | 3c, x1.5 | 47 | 93.6% | -0.92 | 0.945 | 0.58 | FAIL |
| MLB over_lock | 3c | 26 | 100% | +27.5 | 0.725 | 0 | FAIL (n<30) |
| NHL under_near | 2c | 16 | 100% | +3.34 | 0.967 | 0 | FAIL (n<30) |

Pooled four passing strata: 617 trades uncapped, 100% win, +9.26 c (VAL +9.55, TEST +8.99). Soccer 1h_under_lock had 0 fills (market already about 0.99 at the whistle). Random-side null: about -0.8 to -1.2 c/share. The +120 s late placebo is still positive for passing strata (the edge is a slow stale-ask tail, not only first-mover speed).

Latency (VAL+TEST c/share): over_lock 9.1 (d=22), 9.4 (35), 11.0 (60), 13.7 (90, n=75); under_near 6.9, 6.9, 6.8, 6.5 (n=208), 6.1 (d=120, n=242); only over_lock and under_near keep n>=30 at d=90.

## Capacity and compounding (win rate minus 1pp, capital locked until settlement, depth-limited)

Per game-day (135 soccer game-days in VAL+TEST): over_lock 2.47 trades / \$8.1; 1h_over_lock 0.85 / \$4.1; btts_lock 0.29 / \$0.5; under_near 0.96 / \$1.9; total 4.54 trades / \$14.6.
- \$1k grows to about \$4.4-5.1k over 221 calendar days (about 1.1-1.2% per game-day).
- \$10k grows to about \$14.3k (about 0.27% per game-day), because depth, not capital, binds.
Conclusion: this is a real but small-capacity add-on (about \$15/day), good for a small bankroll and not a route to 1000% CAGR at scale.

## Hand check
HAND_CHECK.txt checks 3 trades per league with passing-strata fills against raw fills and the official score. One São Paulo trade shows the Over price collapsing to 0.54 after the lock, consistent with a VAR-review window.

## Honesty notes
- Before SPEC was written I viewed a pooled all-split partial EPL run and a DEV-only table.
- After VAL/TEST I (a) amended the non-soccer lock rule (SPEC 8) and (b) added the VAR phantom stress (SPEC 9). Neither changes the soccer pass/fail verdicts.
- Soccer goal wallclock is kickoff or 2H start plus clock value (within 1 s for over 75% of goals); no direct wallclock check was possible for all.

## Files
results/allsports/: SPEC.md, REPORT.md, HAND_CHECK.txt, EQUITY_pass.png, strata_summary.csv, trades_selected_d35.csv, trades_all_splits_chosen_d35.csv, per_league.csv, random_side_null.csv, losses.csv, coverage.csv, chosen_configs.json, portfolio_pass.csv, compound_pass.csv, settlement_agreement(.csv/_raw.csv), var_stats.csv, soccer_strata_capacity_var_stress.csv, var_stress_phantom(.csv/_tests.csv), *_v1_preamendment.csv. Code: src/allsports/. Data (not for commit): /home/user/nbadata/allsports/.
