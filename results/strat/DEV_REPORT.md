# DEV REPORT (DEV = game dates 2025-10-21..2025-12-31; 70 game days after exclusions)

Generated tables below come from `python3 src/strat/run_dev.py` (reproduces every number here).  HOLD was never loaded.  All fills are
pre-final-buzzer ESPN-play fills unless stated; d = 15 s, TTL 20 s, $50 cap per signal, fee 0.03*p*(1-p) (DEV fee fields empty), hold to resolution.

## Summary

| config | rule | n | trades/day | $/day ($50 cap) | c/share net | win | Sharpe(sqrt200) | t(game) | worst game | ex-top10 |
|---|---|---|---|---|---|---|---|---|---|---|
| C1_LOCK_NONML | totals, spreads, 1H ML/spread/total; model p>=0.97, limit=p-0.01 | 620 | 8.9 | 8.46 | 4.72 | 98.5% | 11.5 | 8.3 | -$24 | +$434 |
| C2_LOCK_ALL | same + moneyline; p>=0.95, edge 0.02 | 719 | 10.3 | 18.3 | 8.24 | 96.8% | 8.15 | 4.7 | -$50 | +$830 |
| C3_EXACT | model-free exact states only (total already over, 1H settled at half, final play); p>=0.99 | 610 | 8.7 | 3.64 | 2.19 | 99.8% | 12.0 | 7.6 | -$0.12 | positive |

Stress (see tables): d=30 s Sharpe 8.4 / 5.8 / 8.6; slippage +1c stays at 3.7 / 7.3 / 1.29 c/share; +2c 2.8 / - / 1.05 c/share.  d=60 s is NOT reliable
(stale-maker artefacts; C1 d=60 Sharpe 2.0).

## What was tried (n_configs)

Logged grid configs (results/strat/configs_log.jsonl, rebuilt by run_dev.py): **441** = G1_exact 30, G2_lock 192, G3_midrange 27, G4_focus 60,
G5_growth 24, G6_props_exact 16, G7_latency 80, G8_ml_late 12.  In addition ~125 earlier interactive exploration evaluations on DEV
(explore/scan scripts, since removed from the repo) -> **about 565 DEV configurations in total**.  The frozen configs are picked from the
broad high-Sharpe plateau (G2/G4: lock-type, p_min 0.95-0.99), not from the single best cell (best cell Sharpe 17 is a small-n outlier).
No multiple-testing adjustment is statistically clean for a correlated plateau; the honest read is that with ~565 trials the best-cell Sharpe is
inflated, but the plateau median (G2 median 4.7, G4 median 8.6, G1 median 5.6) is itself high and VAL (never used for selection) confirmed it.

Ideas and verdicts:
- Mid-range model-vs-market trading (p 0.5-0.95; incl. ladder-coherence, comeback overpricing, S4 pregame anchor): **no edge** (G3 median Sharpe 0.9, best 3.8).
- Moneyline late locks: ~placebo level (about 1c/share); keep only as part of C2.
- Props "already over the line" (exact from ESPN play stream; 1234 DEV markets all resolved YES): fill at about 0.99, edge ~1c, not in frozen configs (G6).
- Near-certain locks in thin ladder markets (totals, alt spreads, 1H markets): **the edge** (G1/G2/G4).
- Exact model-free states (total already above line, first-half markets after end-of-Q2): small but extremely clean (C3).
- Latency (G7): edge decays with d (4.7c at d=15 -> 3.9c at d=30 for C1); not an artefact of one d.
- HOLD-only market types (quarters, team totals, steals, threes, blocks): not developed.

## Honest caveats

1. **Placebo comparison is mixed.** Random side loses (-0.4 to -1.2c/share), so the state model picks the right side.  But "buy any favourite
   (last print >= 0.85) at the same times" earns +1.1c (C1) / +1.9c (C2) / Sharpe 2.9 / 6.7 on DEV.  Within matching fill-price buckets the model
   and the favourite placebo are similar in the 0.85-0.95 range; the model is clearly better only in the >=0.97 bucket (2.3c vs 0.5c) and in
   selecting cheaper fills.  Much of the edge is therefore "buy near-certain contracts from impatient or stale sellers in thin markets", with the
   state model adding selection and side correctness.
2. Heavy-tail payoff: win rate 97-98.5% at avg price ~0.94 - one loss at the $50 cap equals roughly 6-20 days of profit.
3. Post-buzzer fills (stale maker quotes hit after the game ended; 18-44 c/share on DEV) are excluded from the primary result and reported separately.
4. DEV/VAL fee fields are empty; 0.03 is assumed (stress 0.05 survives: see tables).
5. TTL=20 s is a deviation from PREREG (see DEVIATIONS.md) needed to stop stale signals filling minutes later at junk prices.
6. One spread market (id 691940) showed in-game prints at 0.95-0.97 inconsistent with the game state; cause unresolved.

## Compounding (PREREG addendum) - headline

f chosen on DEV only: f* = 0.25 (largest f<=0.25 with DEV max-DD >= -25% at $1k and >= -35% at $100).  Geometric mean daily growth on DEV, f=0.25:

| config | $100 | $1k | $10k | book capacity binds |
|---|---|---|---|---|
| C1 | 3.7%/day | 1.4%/day | 0.27%/day | 80% of fills already book-limited at $100; ~97% at $1k |
| C2 | 5.4%/day (max-DD -27%) | 3.0%/day | 1.1%/day | 78% at $100; 98% at $10k |
| C3 | ~2%/day | ~1%/day | ~0.3%/day | binds below ~$100-300 |

**The 20%/day target is NOT met** by any config; the book (median available size at <=limit is $16-32 per fill) caps absolute profit at ~$25-190/day
regardless of bankroll, so growth rate decays roughly as 1/bankroll above a few hundred dollars.

## Equity curve
`results/strat/dev_equity.png`.  Per-fill CSVs: `dev_fills_<cfg>.csv`.  Idea grid table: `dev_idea_grid.csv`.

---
# Full generated tables (verbatim from DEV_tables.md; includes stress, by-type, by-month, post-buzzer, placebos, compounding, hand-checks with raw fill rows and ESPN plays)

World: {'split': 'DEV', 'n_markets': 8723, 'n_games': 482, 'n_days': 70, 'n_bad_sync_games': 15, 'n_unresolved': 0, 'n_fills': 3365429}

## Idea grids

n_configs evaluated in grids (logged): 441

| group | n_cfg | best_sharpe | median_sharpe | median_cps |
|---|---|---|---|---|
| G1_exact | 30 | 12.366 | 5.579 | 5.592 |
| G2_lock | 192 | 12.674 | 4.712 | 6.297 |
| G3_midrange | 27 | 3.759 | 0.921 | 2.662 |
| G4_focus | 60 | 17.157 | 8.603 | 6.156 |
| G5_growth | 24 | 9.463 | 6.662 | 5.738 |
| G6_props_exact | 16 | 6.025 | 3.434 | 2.797 |
| G7_latency | 80 | 12.195 | 6.839 | 5.457 |
| G8_ml_late | 12 | 4.935 | 2.290 | 3.450 |


## C1_LOCK_NONML

cfg: `{'types': ('total', 'spread', '1h_moneyline', '1h_spread', '1h_total'), 'p_min': 0.97, 'edge': 0.01, 'd': 15, 'ttl': 20, 'max_fills': 1, 'cap': 50.0, 'pre_only': True}`

### Base (fills before the game's last ESPN play)
| n | games | trades_per_day | pnl | pnl_per_day | cost_per_day | c_per_share | win_rate | sharpe200 | sharpe252 | sharpe365 | t_game | worst_game | best_game | pnl_ex_top10 | avg_px |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 620.000 | 262.000 | 8.857 | 592.494 | 8.464 | 169.166 | 4.716 | 0.985 | 11.508 | 12.918 | 15.547 | 8.306 | -23.993 | 39.552 | 433.717 | 0.943 |

### Stress
| label | n | trades_per_day | pnl | pnl_per_day | c_per_share | win_rate | sharpe200 | t_game | worst_game | pnl_ex_top10 |
|---|---|---|---|---|---|---|---|---|---|---|
| base d=15 | 620 | 8.857 | 592.494 | 8.464 | 4.716 | 0.985 | 11.508 | 8.306 | -23.993 | 433.717 |
| d=5 | 749 | 10.700 | 784.449 | 11.206 | 5.069 | 0.985 | 8.398 | 6.557 | -42.561 | 505.891 |
| d=30 | 475 | 6.786 | 336.305 | 4.804 | 3.855 | 0.987 | 8.371 | 5.680 | -37.763 | 236.009 |
| d=60 | 371 | 5.300 | 1944.933 | 27.785 | 23.638 | 0.989 | 2.032 | 1.204 | -50.075 | 184.145 |
| fee flat 0.05 | 620 | 8.857 | 580.329 | 8.290 | 4.620 | 0.985 | 11.423 | 8.221 | -24.013 | 424.033 |
| fee flat 0.03 | 620 | 8.857 | 592.494 | 8.464 | 4.716 | 0.985 | 11.508 | 8.306 | -23.993 | 433.717 |
| slip +1c | 620 | 8.857 | 467.262 | 6.675 | 3.736 | 0.985 | 10.005 | 6.922 | -24.241 | 321.963 |
| slip +2c | 620 | 8.857 | 347.641 | 4.966 | 2.792 | 0.985 | 8.139 | 5.409 | -24.488 | 214.187 |
| cap $10 | 620 | 8.857 | 221.186 | 3.160 | 4.593 | 0.985 | 9.911 | 7.050 | -9.976 | 155.406 |
| cap $200 | 620 | 8.857 | 1019.135 | 14.559 | 4.802 | 0.985 | 11.249 | 8.556 | -23.993 | 709.743 |
| ttl 10 | 472 | 6.743 | 445.264 | 6.361 | 4.755 | 0.987 | 9.621 | 6.780 | -23.993 | 297.541 |
| ttl 60 | 722 | 10.314 | 2479.137 | 35.416 | 15.247 | 0.986 | 2.586 | 1.518 | -37.763 | 477.727 |
| max_fills 3 | 861 | 12.300 | 717.315 | 10.247 | 4.516 | 0.988 | 11.858 | 8.589 | -28.693 | 537.458 |
| incl. post-buzzer fills | 685 | 9.786 | 1255.828 | 17.940 | 8.720 | 0.985 | 4.258 | 2.497 | -21.970 | 513.935 |

### By market type
| typ | n | games | pnl | c_per_share | win | avg_px |
|---|---|---|---|---|---|---|
| 1h_moneyline | 15 | 15 | 14.085 | 3.766 | 1.000 | 0.904 |
| 1h_spread | 22 | 19 | 32.920 | 4.668 | 0.955 | 0.897 |
| 1h_total | 27 | 23 | 26.890 | 4.347 | 1.000 | 0.961 |
| spread | 220 | 137 | 148.230 | 4.285 | 0.982 | 0.941 |
| total | 336 | 172 | 370.369 | 5.001 | 0.988 | 0.935 |

### By month
| month | n | pnl | c_per_share | win |
|---|---|---|---|---|
| 2025-10 | 18 | 29.310 | 6.855 | 1.000 |
| 2025-11 | 194 | 236.829 | 4.538 | 0.979 |
| 2025-12 | 408 | 326.355 | 4.719 | 0.988 |

### Post-buzzer split
| set | n | pnl | c_per_share | win | avg_px |
|---|---|---|---|---|---|
| fills before game end | 620 | 592.494 | 4.716 | 0.985 | 0.943 |
| fills at/after game end (post-buzzer) | 65 | 663.334 | 36.079 | 0.985 | 0.633 |
| all | 685 | 1255.828 | 8.720 | 0.985 | 0.903 |

signal timing: {'n_signals': 782084, 'n_sig_before_end': 770244, 'n_sig_after_end': 11840}

### Placebos
| strategy | n | c_per_share | sharpe200 | note |
|---|---|---|---|---|
| model strategy | 620.000 | 4.716 | 11.508 |  |
| placebo: random side, same signals/limits (30 draws, mean) | 1289.767 | -0.913 |  | sd 0.09c |
| placebo: buy market favourite (last print >= 0.85) at same times, any price<=0.999 | 939.000 | 1.096 | 2.862 | win 0.985, avg_px 0.951 |
| placebo: buy market favourite (last print >= 0.97) at same times, any price<=0.999 | 730.000 | 0.979 | 4.291 | win 0.990, avg_px 0.982 |

Price-matched (fill price bucket) model vs favourite-placebo:
| pb | n_model | c_per_share_model | win_model | n_fav | c_per_share_fav | win_fav |
|---|---|---|---|---|---|---|
| (0.0, 0.85] | 35 | 28.333 | 0.943 | 11 | -1.183 | 0.636 |
| (0.85, 0.9] | 66 | 10.215 | 0.985 | 29 | 11.398 | 1.000 |
| (0.9, 0.95] | 164 | 4.586 | 0.982 | 90 | 4.735 | 0.989 |
| (0.95, 0.97] | 76 | 1.028 | 0.961 | 39 | -0.602 | 0.949 |
| (0.97, 0.985] | 277 | 2.302 | 1.000 | 247 | 0.486 | 0.984 |
| (0.985, 1.0] | 2 | 1.116 | 1.000 | 523 | 0.342 | 0.994 |

### Compounding (DEV, sweep window 10s, settle +600s)
| B0 | f | geo_growth_pct_per_day | arith_growth_pct_per_day | max_dd_pct | final_equity | n_trades | mean_stake | frac_capacity_bound |
|---|---|---|---|---|---|---|---|---|
| 100.000 | 0.050 | 1.738 | 1.768 | -6.862 | 334.068 | 586.000 | 8.075 | 0.375 |
| 100.000 | 0.100 | 2.566 | 2.623 | -6.166 | 589.241 | 586.000 | 16.822 | 0.567 |
| 100.000 | 0.150 | 3.136 | 3.205 | -4.781 | 868.669 | 582.000 | 25.568 | 0.662 |
| 100.000 | 0.250 | 3.709 | 3.787 | -2.369 | 1280.211 | 569.000 | 39.250 | 0.801 |
| 100.000 | 0.330 | 3.901 | 3.983 | -2.051 | 1456.500 | 566.000 | 45.467 | 0.857 |
| 100.000 | 0.500 | 4.016 | 4.099 | -1.825 | 1573.702 | 563.000 | 50.502 | 0.897 |
| 1000.000 | 0.050 | 0.937 | 0.943 | -1.162 | 1920.782 | 586.000 | 30.905 | 0.763 |
| 1000.000 | 0.100 | 1.243 | 1.253 | -0.803 | 2375.186 | 586.000 | 45.231 | 0.896 |
| 1000.000 | 0.150 | 1.347 | 1.357 | -0.764 | 2550.756 | 586.000 | 51.531 | 0.942 |
| 1000.000 | 0.250 | 1.435 | 1.446 | -0.716 | 2710.347 | 586.000 | 58.531 | 0.971 |
| 1000.000 | 0.330 | 1.470 | 1.482 | -0.699 | 2776.575 | 586.000 | 61.378 | 0.981 |
| 1000.000 | 0.500 | 1.504 | 1.517 | -0.682 | 2843.444 | 586.000 | 64.390 | 0.990 |
| 10000.000 | 0.050 | 0.234 | 0.235 | -0.122 | 11779.150 | 586.000 | 61.165 | 0.981 |
| 10000.000 | 0.100 | 0.249 | 0.249 | -0.121 | 11901.990 | 586.000 | 66.910 | 0.993 |
| 10000.000 | 0.150 | 0.258 | 0.259 | -0.120 | 11978.713 | 586.000 | 70.503 | 0.993 |
| 10000.000 | 0.250 | 0.268 | 0.269 | -0.120 | 12064.241 | 586.000 | 74.355 | 0.998 |
| 10000.000 | 0.330 | 0.272 | 0.273 | -0.119 | 12097.071 | 586.000 | 75.739 | 0.998 |
| 10000.000 | 0.500 | 0.274 | 0.275 | -0.119 | 12113.231 | 586.000 | 76.421 | 1.000 |

DEV-chosen f (rule: largest f <= 0.25 with DEV max-DD >= -25% at $1k and >= -35% at $100) = **0.25** (frozen value in frozen.py: 0.25)

Capacity curve at frozen f:
| B0 | geo_growth_pct_per_day | pnl_per_day | mean_stake | frac_stake_limited_by_book |
|---|---|---|---|---|
| 100.000 | 3.709 | 16.860 | 39.250 | 0.801 |
| 300.000 | 2.569 | 21.023 | 48.836 | 0.926 |
| 1000.000 | 1.435 | 24.434 | 58.531 | 0.971 |
| 3000.000 | 0.695 | 26.738 | 65.568 | 0.991 |
| 10000.000 | 0.268 | 29.489 | 74.355 | 0.998 |
| 30000.000 | 0.097 | 30.189 | 76.421 | 1.000 |
| 100000.000 | 0.030 | 30.189 | 76.421 | 1.000 |

### Hand-checks (3 per market type)

```
{"typ": "1h_moneyline", "market_id": 673971, "slug": "", "line": NaN, "yes_team": "sas", "side": "NO", "p_model": 1.0, "limit": 0.99, "sig_ts": 1762826621, "fill_ts": 1762826624, "fill_px": 0.9800000190734863, "print_size": 86.0, "shares": 43.0, "yes_final": 0.0, "pnl": 0.8347152025671676}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc          type_text
102356  240       2      1.8          64          63  1762826601  Defensive Rebound
102357  241       2      0.0          64          63  1762826606         End Period
102358  242       3    720.0          64          63  1762827498       Substitution
raw tape +-3s of fill:
                ts  yes_price  size    tby
873362  1762826624       0.02  86.0  False
873363  1762826624       0.06  10.0  False
```

```
{"typ": "1h_moneyline", "market_id": 747247, "slug": "", "line": NaN, "yes_team": "den", "side": "YES", "p_model": 1.0, "limit": 0.99, "sig_ts": 1764472022, "fill_ts": 1764472033, "fill_px": 0.9300000071525574, "print_size": 100.0, "shares": 50.0, "yes_final": 1.0, "pnl": 3.4023496555164456}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc          type_text
150108  219       2      1.3          60          63  1764472003  Offensive Rebound
150109  220       2      0.0          60          63  1764472007         End Period
150110  221       3    720.0          60          63  1764472772       Substitution
raw tape +-3s of fill:
                 ts  yes_price   size   tby
1907227  1764472033       0.93  100.0  True
1907228  1764472033       0.93   40.0  True
1907229  1764472033       0.93  110.0  True
1907230  1764472033       0.95   40.0  True
```

```
{"typ": "1h_moneyline", "market_id": 709918, "slug": "", "line": NaN, "yes_team": "mil", "side": "YES", "p_model": 1.0, "limit": 0.99, "sig_ts": 1764380761, "fill_ts": 1764380775, "fill_px": 0.9599999785423279, "print_size": 50.0, "shares": 25.0, "yes_final": 1.0, "pnl": 0.9712005208712071}
ESPN plays around the signal state:
       seq  period  clock_s  home_score  away_score          wc          type_text
33735  221       2      0.1          61          62  1764380743  Offensive Rebound
33736  222       2      0.0          61          62  1764380746         End Period
33737  223       3    720.0          61          62  1764381024       Substitution
raw tape +-3s of fill:
                 ts  yes_price  size   tby
1796733  1764380775       0.96  50.0  True
```

```
{"typ": "1h_spread", "market_id": 1016493, "slug": "", "line": -2.5, "yes_team": "nyk", "side": "NO", "p_model": 1.0, "limit": 0.99, "sig_ts": 1766686297, "fill_ts": 1766686303, "fill_px": 0.9700000286102295, "print_size": 10.5600004196167, "shares": 5.28000020980835, "yes_final": 0.0, "pnl": 0.15379041928958548}
ESPN plays around the signal state:
      seq  period  clock_s  home_score  away_score          wc          type_text
2345  217       2     11.3          60          58  1766686268  Defensive Rebound
2346  218       2      0.0          60          58  1766686282         End Period
2347  219       3    720.0          60          58  1766687249       Substitution
raw tape +-3s of fill:
                 ts  yes_price    size    tby
3285995  1766686303       0.03   10.56  False
3285996  1766686303       0.04   15.00  False
3285997  1766686303       0.01   15.91  False
3285998  1766686303       0.02  100.00  False
3285999  1766686303       0.03    8.43  False
3286000  1766686303       0.01   11.10  False
3286001  1766686305       0.01   15.00  False
3286002  1766686305       0.01    3.98  False
```

```
{"typ": "1h_spread", "market_id": 928485, "slug": "", "line": -2.5, "yes_team": "gsw", "side": "NO", "p_model": 1.0, "limit": 0.99, "sig_ts": 1765768005, "fill_ts": 1765768011, "fill_px": 0.9800000190734863, "print_size": 15.0, "shares": 7.5, "yes_final": 0.0, "pnl": 0.14558986091287807}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc          type_text
242243  250       2      0.1          61          62  1765767982  Offensive Rebound
242244  251       2      0.0          61          62  1765767990         End Period
242245  252       3    720.0          61          62  1765768883       Substitution
raw tape +-3s of fill:
                 ts  yes_price  size    tby
2588316  1765768011       0.02  15.0  False
2588317  1765768011       0.01   7.5  False
2588318  1765768011       0.01   9.0  False
```

```
{"typ": "1h_spread", "market_id": 661198, "slug": "", "line": -5.5, "yes_team": "min", "side": "NO", "p_model": 1.0, "limit": 0.99, "sig_ts": 1762218923, "fill_ts": 1762218925, "fill_px": 0.9700000286102295, "print_size": 100.0, "shares": 50.0, "yes_final": 0.0, "pnl": 1.4563486096449196}
ESPN plays around the signal state:
       seq  period  clock_s  home_score  away_score          wc          type_text
79353  235       2      1.5          59          63  1762218901  Defensive Rebound
79354  236       2      0.0          59          63  1762218908         End Period
79355  237       3    720.0          59          63  1762219794       Substitution
raw tape +-3s of fill:
                ts  yes_price   size    tby
525118  1762218925       0.03  100.0  False
```

```
{"typ": "1h_total", "market_id": 933501, "slug": "", "line": 110.5, "yes_team": NaN, "side": "YES", "p_model": 1.0, "limit": 0.99, "sig_ts": 1765757290, "fill_ts": 1765757297, "fill_px": 0.9099999666213989, "print_size": 400.0, "shares": 54.9450569152832, "yes_final": 1.0, "pnl": 4.81005690861989}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc                  type_text
241304  210       2      9.8          63          46  1765757270          Defensive Rebound
241305  211       2      5.9          65          46  1765757275          Running Dunk Shot
241306  212       2      0.0          65          48  1765757292  Driving Finger Roll Layup
raw tape +-3s of fill:
                 ts  yes_price        size   tby
2669053  1765757297       0.91  400.000000  True
2669054  1765757297       0.91   92.760002  True
2669055  1765757297       0.91  100.000000  True
```

```
{"typ": "1h_total", "market_id": 901993, "slug": "", "line": 116.5, "yes_team": NaN, "side": "YES", "p_model": 1.0, "limit": 0.99, "sig_ts": 1765417005, "fill_ts": 1765417007, "fill_px": 0.9800000190734863, "print_size": 15.0, "shares": 7.5, "yes_final": 1.0, "pnl": 0.14558986091287807}
ESPN plays around the signal state:
       seq  period  clock_s  home_score  away_score          wc         type_text
37584  208       2     55.0          68          48  1765416960         Jump Shot
37585  209       2     31.9          71          48  1765416990         Jump Shot
37586  210       2     23.5          71          48  1765417004  Pullup Jump Shot
raw tape +-3s of fill:
                 ts  yes_price  size   tby
2378769  1765417007       0.98  15.0  True
2378770  1765417007       0.99  35.0  True
```

```
{"typ": "1h_total", "market_id": 963681, "slug": "", "line": 116.5, "yes_team": NaN, "side": "YES", "p_model": 1.0, "limit": 0.99, "sig_ts": 1766106474, "fill_ts": 1766106479, "fill_px": 0.9800000190734863, "print_size": 15.0, "shares": 7.5, "yes_final": 1.0, "pnl": 0.14558986091287807}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc                       type_text
185374  246       2     47.7          58          57  1766106457               Offensive Rebound
185375  247       2     47.7          60          57  1766106459                        Tip Shot
185376  248       2     32.3          60          59  1766106475  Turnaround Fade Away Jump Shot
raw tape +-3s of fill:
                 ts  yes_price  size   tby
2857313  1766106479       0.98  15.0  True
2857314  1766106479       0.99  35.0  True
```

```
{"typ": "spread", "market_id": 822948, "slug": "", "line": -5.5, "yes_team": "uta", "side": "YES", "p_model": 0.9727025457813139, "limit": 0.9627025457813139, "sig_ts": 1764903436, "fill_ts": 1764903451, "fill_px": 0.949999988079071, "print_size": 1.0526200532913208, "shares": 0.5263100266456604, "yes_final": 1.0, "pnl": 0.025565515683230046}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc            type_text
167869  479       4     66.0         107         119  1764903410         Substitution
167870  480       4     66.0         107         120  1764903421  Free Throw - 1 of 2
167871  481       4     66.0         107         121  1764903421  Free Throw - 2 of 2
raw tape +-3s of fill:
                 ts  yes_price     size   tby
2184259  1764903451       0.95  1.05262  True
```

```
{"typ": "spread", "market_id": 681352, "slug": "", "line": -14.5, "yes_team": "orl", "side": "NO", "p_model": 0.9901225796255166, "limit": 0.9801225796255166, "sig_ts": 1763172944, "fill_ts": 1763172960, "fill_px": 0.8999999761581421, "print_size": 5.5555500984191895, "shares": 2.7777750492095947, "yes_final": 0.0, "pnl": 0.27027757702736654}
ESPN plays around the signal state:
       seq  period  clock_s  home_score  away_score          wc            type_text
16960  391       4    328.0          90          89  1763172906     Pullup Jump Shot
16961  392       4    306.0          90          92  1763172929     Pullup Jump Shot
16962  393       4    291.0          90          92  1763172943  Back Court Turnover
raw tape +-3s of fill:
                 ts  yes_price     size    tby
1109754  1763172960        0.1  5.55555  False
```

```
{"typ": "spread", "market_id": 892087, "slug": "", "line": -3.5, "yes_team": "ind", "side": "YES", "p_model": 0.9722890895486991, "limit": 0.9622890895486991, "sig_ts": 1765247075, "fill_ts": 1765247081, "fill_px": 0.9599999785423279, "print_size": 15.625, "shares": 7.8125, "yes_final": 1.0, "pnl": 0.3035001627722522}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc            type_text
181683  463       4     26.7         112         105  1765247036   Personal Take Foul
181684  464       4     26.7         113         105  1765247060  Free Throw - 1 of 2
181685  465       4     26.7         114         105  1765247074  Free Throw - 2 of 2
raw tape +-3s of fill:
                 ts  yes_price    size   tby
2283841  1765247081       0.96  15.625  True
```

```
{"typ": "total", "market_id": 704564, "slug": "", "line": 233.5, "yes_team": NaN, "side": "NO", "p_model": 0.9719998460151942, "limit": 0.9619998460151942, "sig_ts": 1764218961, "fill_ts": 1764218975, "fill_px": 0.949999988079071, "print_size": 771.0, "shares": 52.6315803527832, "yes_final": 0.0, "pnl": 2.5565796295348915}
ESPN plays around the signal state:
       seq  period  clock_s  home_score  away_score          wc            type_text
30939  359       3     24.6          71          83  1764218917    Defensive Rebound
30940  360       3     15.9          73          83  1764218946  Step Back Jump Shot
30941  361       3      1.0          73          83  1764218970            Jump Shot
raw tape +-3s of fill:
                 ts  yes_price   size    tby
1745280  1764218975       0.05  771.0  False
```

```
{"typ": "total", "market_id": 692613, "slug": "", "line": 220.5, "yes_team": NaN, "side": "YES", "p_model": 0.9705284600861962, "limit": 0.9605284600861962, "sig_ts": 1763691782, "fill_ts": 1763691785, "fill_px": 0.8700000047683716, "print_size": 229.0, "shares": 57.47126388549805, "yes_final": 1.0, "pnl": 7.276264033179636}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc                   type_text
133453  453       4    135.0         119          97  1763691731  Driving Floating Jump Shot
133454  454       4    119.0         119          99  1763691767          Driving Layup Shot
133455  455       4    108.0         122          99  1763691781                   Jump Shot
raw tape +-3s of fill:
                 ts  yes_price   size   tby
1415974  1763691785       0.87  229.0  True
```

```
{"typ": "total", "market_id": 963396, "slug": "", "line": 231.5, "yes_team": NaN, "side": "NO", "p_model": 0.9907318353937185, "limit": 0.9807318353937184, "sig_ts": 1766116992, "fill_ts": 1766116995, "fill_px": 0.9700000286102295, "print_size": 15.0, "shares": 7.5, "yes_final": 0.0, "pnl": 0.21845229144673795}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc                   type_text
188559  410       4    620.0          75          73  1766116902                Substitution
188560  411       4    612.0          75          73  1766116977  Driving Floating Jump Shot
188561  412       4    611.0          75          73  1766116978           Defensive Rebound
raw tape +-3s of fill:
                 ts  yes_price  size    tby
2857274  1766116995       0.03  15.0  False
2857275  1766116995       0.01  35.0  False
2857276  1766116995       0.02  50.0  False
2857277  1766116995       0.01   5.0  False
```


## C2_LOCK_ALL

cfg: `{'types': ('moneyline', 'spread', 'total', '1h_moneyline', '1h_spread', '1h_total'), 'p_min': 0.95, 'edge': 0.02, 'd': 15, 'ttl': 20, 'max_fills': 1, 'cap': 50.0, 'pre_only': True}`

### Base (fills before the game's last ESPN play)
| n | games | trades_per_day | pnl | pnl_per_day | cost_per_day | c_per_share | win_rate | sharpe200 | sharpe252 | sharpe365 | t_game | worst_game | best_game | pnl_ex_top10 | avg_px |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 719.000 | 350.000 | 10.271 | 1283.967 | 18.342 | 200.295 | 8.240 | 0.968 | 8.153 | 9.151 | 11.014 | 4.749 | -50.060 | 248.927 | 830.152 | 0.900 |

### Stress
| label | n | trades_per_day | pnl | pnl_per_day | c_per_share | win_rate | sharpe200 | t_game | worst_game | pnl_ex_top10 |
|---|---|---|---|---|---|---|---|---|---|---|
| base d=15 | 719 | 10.271 | 1283.967 | 18.342 | 8.240 | 0.968 | 8.153 | 4.749 | -50.060 | 830.152 |
| d=5 | 899 | 12.843 | 1578.556 | 22.551 | 7.848 | 0.971 | 8.176 | 4.987 | -59.132 | 990.105 |
| d=30 | 597 | 8.529 | 552.447 | 7.892 | 4.290 | 0.965 | 5.795 | 3.896 | -50.060 | 361.204 |
| d=60 | 523 | 7.471 | 2284.346 | 32.634 | 17.473 | 0.964 | 2.338 | 1.392 | -50.060 | 230.719 |
| fee flat 0.05 | 719 | 10.271 | 1261.774 | 18.025 | 8.098 | 0.968 | 8.030 | 4.675 | -50.100 | 811.218 |
| fee flat 0.03 | 719 | 10.271 | 1283.967 | 18.342 | 8.240 | 0.968 | 8.153 | 4.749 | -50.060 | 830.152 |
| slip +1c | 719 | 10.271 | 1125.755 | 16.082 | 7.265 | 0.968 | 7.324 | 4.235 | -50.045 | 690.641 |
| slip +2c | 719 | 10.271 | 969.444 | 13.849 | 6.290 | 0.968 | 6.452 | 3.706 | -50.030 | 552.478 |
| cap $10 | 719 | 10.271 | 602.988 | 8.614 | 10.547 | 0.968 | 4.096 | 2.410 | -10.012 | 283.593 |
| cap $200 | 719 | 10.271 | 2102.973 | 30.042 | 7.445 | 0.968 | 9.244 | 5.507 | -200.240 | 1387.506 |
| ttl 10 | 594 | 8.486 | 1084.867 | 15.498 | 8.215 | 0.970 | 6.917 | 4.009 | -50.060 | 653.669 |
| ttl 60 | 802 | 11.457 | 2932.268 | 41.890 | 15.786 | 0.969 | 3.046 | 1.792 | -50.060 | 869.352 |
| max_fills 3 | 1221 | 17.443 | 1740.119 | 24.859 | 6.697 | 0.972 | 9.463 | 5.541 | -97.358 | 1208.825 |
| incl. post-buzzer fills | 758 | 10.829 | 1941.640 | 27.738 | 11.377 | 0.968 | 5.918 | 3.412 | -50.060 | 910.510 |

### By market type
| typ | n | games | pnl | c_per_share | win | avg_px |
|---|---|---|---|---|---|---|
| 1h_moneyline | 8 | 8 | 10.513 | 5.534 | 1.000 | 0.837 |
| 1h_spread | 15 | 13 | 30.568 | 5.234 | 0.933 | 0.858 |
| 1h_total | 9 | 8 | 20.125 | 7.453 | 1.000 | 0.924 |
| moneyline | 228 | 223 | 330.076 | 5.505 | 0.956 | 0.921 |
| spread | 203 | 135 | 437.504 | 14.838 | 0.975 | 0.900 |
| total | 256 | 147 | 455.182 | 8.138 | 0.973 | 0.892 |

### By month
| month | n | pnl | c_per_share | win |
|---|---|---|---|---|
| 2025-10 | 49 | 84.368 | 6.452 | 0.980 |
| 2025-11 | 235 | 583.084 | 10.000 | 0.962 |
| 2025-12 | 435 | 616.516 | 7.302 | 0.970 |

### Post-buzzer split
| set | n | pnl | c_per_share | win | avg_px |
|---|---|---|---|---|---|
| fills before game end | 719 | 1283.967 | 8.240 | 0.968 | 0.900 |
| fills at/after game end (post-buzzer) | 39 | 657.672 | 44.302 | 0.974 | 0.549 |
| all | 758 | 1941.640 | 11.377 | 0.968 | 0.869 |

signal timing: {'n_signals': 887032, 'n_sig_before_end': 873893, 'n_sig_after_end': 13139}

### Placebos
| strategy | n | c_per_share | sharpe200 | note |
|---|---|---|---|---|
| model strategy | 719.000 | 8.240 | 8.153 |  |
| placebo: random side, same signals/limits (30 draws, mean) | 1934.367 | -1.151 |  | sd 0.40c |
| placebo: buy market favourite (last print >= 0.85) at same times, any price<=0.999 | 1559.000 | 1.866 | 6.684 | win 0.977, avg_px 0.951 |
| placebo: buy market favourite (last print >= 0.95) at same times, any price<=0.999 | 1400.000 | 0.866 | 2.837 | win 0.983, avg_px 0.962 |

Price-matched (fill price bucket) model vs favourite-placebo:
| pb | n_model | c_per_share_model | win_model | n_fav | c_per_share_fav | win_fav |
|---|---|---|---|---|---|---|
| (0.0, 0.85] | 68.000 | 38.354 | 0.941 | 15 | 9.561 | 0.800 |
| (0.85, 0.9] | 166.000 | 10.010 | 0.964 | 85 | 10.584 | 0.988 |
| (0.9, 0.95] | 354.000 | 5.425 | 0.977 | 377 | 3.088 | 0.960 |
| (0.95, 0.97] | 65.000 | -2.265 | 0.938 | 149 | -1.204 | 0.946 |
| (0.97, 0.985] | 66.000 | 2.404 | 0.985 | 386 | 1.059 | 0.984 |
| (0.985, 1.0] |  |  |  | 547 | 0.369 | 0.995 |

### Compounding (DEV, sweep window 10s, settle +600s)
| B0 | f | geo_growth_pct_per_day | arith_growth_pct_per_day | max_dd_pct | final_equity | n_trades | mean_stake | frac_capacity_bound |
|---|---|---|---|---|---|---|---|---|
| 100.000 | 0.050 | 3.642 | 4.521 | -4.083 | 1222.895 | 675.000 | 19.464 | 0.453 |
| 100.000 | 0.100 | 4.432 | 5.045 | -9.676 | 2081.099 | 675.000 | 42.740 | 0.582 |
| 100.000 | 0.150 | 4.888 | 5.367 | -20.427 | 2822.852 | 673.000 | 67.635 | 0.672 |
| 100.000 | 0.250 | 5.443 | 5.897 | -27.177 | 4085.767 | 668.000 | 107.455 | 0.777 |
| 100.000 | 0.330 | 5.793 | 6.306 | -27.708 | 5152.819 | 665.000 | 129.025 | 0.805 |
| 100.000 | 0.500 | 6.512 | 7.150 | -46.213 | 8276.552 | 654.000 | 177.917 | 0.841 |
| 1000.000 | 0.050 | 1.757 | 1.792 | -4.355 | 3385.290 | 675.000 | 50.955 | 0.652 |
| 1000.000 | 0.100 | 2.196 | 2.265 | -13.445 | 4575.346 | 675.000 | 90.660 | 0.779 |
| 1000.000 | 0.150 | 2.480 | 2.594 | -17.538 | 5554.849 | 675.000 | 122.920 | 0.827 |
| 1000.000 | 0.250 | 2.984 | 3.165 | -21.109 | 7830.221 | 675.000 | 174.222 | 0.889 |
| 1000.000 | 0.330 | 3.228 | 3.501 | -26.970 | 9240.744 | 674.000 | 205.550 | 0.912 |
| 1000.000 | 0.500 | 3.445 | 3.997 | -42.943 | 10705.692 | 670.000 | 236.380 | 0.937 |
| 10000.000 | 0.050 | 0.624 | 0.635 | -5.842 | 15461.085 | 675.000 | 150.544 | 0.874 |
| 10000.000 | 0.100 | 0.837 | 0.860 | -8.200 | 17918.391 | 675.000 | 214.029 | 0.932 |
| 10000.000 | 0.150 | 0.986 | 1.024 | -12.100 | 19869.134 | 675.000 | 255.348 | 0.953 |
| 10000.000 | 0.250 | 1.121 | 1.199 | -20.368 | 21820.317 | 675.000 | 294.217 | 0.984 |
| 10000.000 | 0.330 | 1.173 | 1.254 | -20.316 | 22622.227 | 675.000 | 306.581 | 0.991 |
| 10000.000 | 0.500 | 1.195 | 1.276 | -20.310 | 22975.077 | 675.000 | 313.411 | 0.997 |

DEV-chosen f (rule: largest f <= 0.25 with DEV max-DD >= -25% at $1k and >= -35% at $100) = **0.25** (frozen value in frozen.py: 0.25)

Capacity curve at frozen f:
| B0 | geo_growth_pct_per_day | pnl_per_day | mean_stake | frac_stake_limited_by_book |
|---|---|---|---|---|
| 100.000 | 5.443 | 56.940 | 107.455 | 0.777 |
| 300.000 | 4.201 | 72.098 | 131.247 | 0.825 |
| 1000.000 | 2.984 | 97.575 | 174.222 | 0.889 |
| 3000.000 | 1.982 | 126.414 | 228.026 | 0.935 |
| 10000.000 | 1.121 | 168.862 | 294.217 | 0.984 |
| 30000.000 | 0.522 | 188.520 | 316.755 | 0.999 |
| 100000.000 | 0.178 | 188.958 | 317.219 | 1.000 |

### Hand-checks (3 per market type)

```
{"typ": "1h_moneyline", "market_id": 1044303, "slug": "", "line": NaN, "yes_team": "gsw", "side": "NO", "p_model": 1.0, "limit": 0.98, "sig_ts": 1766957896, "fill_ts": 1766957897, "fill_px": 0.9700000286102295, "print_size": 25.829999923706055, "shares": 12.914999961853027, "yes_final": 0.0, "pnl": 0.37617484476017693}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc          type_text
219642  245       2      0.3          65          64  1766957870  Offensive Rebound
219643  246       2      0.0          65          64  1766957881         End Period
219644  247       3    720.0          65          64  1766958739       Substitution
raw tape +-3s of fill:
                 ts  yes_price   size    tby
3387789  1766957897       0.03  25.83  False
3387790  1766957897       0.01   5.39  False
3387791  1766957897       0.01   7.66  False
3387792  1766957897       0.01   9.44  False
3387793  1766957897       0.04  25.00  False
```

```
{"typ": "1h_moneyline", "market_id": 673974, "slug": "", "line": NaN, "yes_team": "cle", "side": "NO", "p_model": 1.0, "limit": 0.98, "sig_ts": 1762825617, "fill_ts": 1762825628, "fill_px": 0.949999988079071, "print_size": 10.0, "shares": 5.0, "yes_final": 0.0, "pnl": 0.24287505832035094}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc          type_text
101760  259       2      0.1          62          53  1762825586  Offensive Rebound
101761  260       2      0.0          62          53  1762825602         End Period
101762  261       3    720.0          62          53  1762826495       Substitution
raw tape +-3s of fill:
                ts  yes_price       size    tby
873385  1762825628       0.05  10.000000  False
873386  1762825628       0.01  37.700001  False
```

```
{"typ": "1h_moneyline", "market_id": 654716, "slug": "", "line": NaN, "yes_team": "hou", "side": "YES", "p_model": 1.0, "limit": 0.98, "sig_ts": 1761781337, "fill_ts": 1761781339, "fill_px": 0.9700000286102295, "print_size": 150.0, "shares": 51.546390533447266, "yes_final": 1.0, "pnl": 1.5013902837119995}
ESPN plays around the signal state:
       seq  period  clock_s  home_score  away_score          wc           type_text
67068  230       2      0.2          63          70  1761781317  Bad Pass\nTurnover
67069  231       2      0.0          63          70  1761781322          End Period
67070  232       3    720.0          63          70  1761782156        Substitution
raw tape +-3s of fill:
                ts  yes_price   size   tby
390123  1761781339       0.97  150.0  True
```

```
{"typ": "1h_spread", "market_id": 663758, "slug": "", "line": -4.5, "yes_team": "por", "side": "NO", "p_model": 1.0, "limit": 0.98, "sig_ts": 1762229407, "fill_ts": 1762229409, "fill_px": 0.9700000286102295, "print_size": 100.0, "shares": 50.0, "yes_final": 0.0, "pnl": 1.4563486096449196}
ESPN plays around the signal state:
       seq  period  clock_s  home_score  away_score          wc          type_text
82886  233       2      0.0          53          52  1762229389  Offensive Rebound
82887  234       2      0.0          53          52  1762229392         End Period
82888  235       3    720.0          53          52  1762230248       Substitution
raw tape +-3s of fill:
                ts  yes_price   size    tby
576180  1762229409       0.03  100.0  False
```

```
{"typ": "1h_spread", "market_id": 686282, "slug": "", "line": -10.5, "yes_team": "okc", "side": "NO", "p_model": 1.0, "limit": 0.98, "sig_ts": 1763434374, "fill_ts": 1763434375, "fill_px": 0.008000016212463379, "print_size": 29.65999984741211, "shares": 14.829999923706055, "yes_final": 1.0, "pnl": -0.12217097310347377}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc            type_text
124867  332       3    112.0          75          95  1763434337         Substitution
124868  333       3    112.0          75          96  1763434359  Free Throw - 2 of 2
124869  334       3    101.0          75          96  1763434371    Driving Dunk Shot
raw tape +-3s of fill:
                 ts  yes_price   size    tby
1268863  1763434375      0.992  29.66  False
1268864  1763434375      0.995  20.34  False
```

```
{"typ": "1h_spread", "market_id": 677938, "slug": "", "line": -9.5, "yes_team": "hou", "side": "YES", "p_model": 1.0, "limit": 0.98, "sig_ts": 1763004052, "fill_ts": 1763004068, "fill_px": 0.5199999809265137, "print_size": 10.0, "shares": 5.0, "yes_final": 1.0, "pnl": 2.3625600966624916}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc            type_text
110448  475       4     55.9         135         112  1763004015    Defensive Rebound
110449  476       4     33.9         135         112  1763004037  Fade Away Jump Shot
110450  477       4     31.6         135         112  1763004039    Offensive Rebound
raw tape +-3s of fill:
                ts  yes_price   size   tby
990761  1763004068       0.52   10.0  True
990762  1763004068       0.99  200.0  True
```

```
{"typ": "1h_total", "market_id": 1047249, "slug": "", "line": 117.5, "yes_team": NaN, "side": "YES", "p_model": 1.0, "limit": 0.98, "sig_ts": 1766967197, "fill_ts": 1766967199, "fill_px": 0.8500000238418579, "print_size": 75.0, "shares": 37.5, "yes_final": 1.0, "pnl": 5.481561631313525}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc                         type_text
221209  251       2     17.1          55          60  1766967162        Driving Floating Jump Shot
221210  252       2      0.0          55          63  1766967182               Step Back Jump Shot
221211  253       2      0.0          55          63  1766967188  Ref-Initiated Review (Supported)
raw tape +-3s of fill:
                 ts  yes_price  size   tby
3392049  1766967199       0.85  75.0  True
3392050  1766967199       0.84  25.0  True
```

```
{"typ": "1h_total", "market_id": 660862, "slug": "", "line": 113.5, "yes_team": NaN, "side": "YES", "p_model": 1.0, "limit": 0.98, "sig_ts": 1762128664, "fill_ts": 1762128669, "fill_px": 0.9700000286102295, "print_size": 100.0, "shares": 50.0, "yes_final": 1.0, "pnl": 1.4563486096449196}
ESPN plays around the signal state:
       seq  period  clock_s  home_score  away_score          wc          type_text
76396  240       2     11.2          68          45  1762128647  Offensive Rebound
76397  241       2     10.8          71          45  1762128649          Jump Shot
76398  242       2      1.6          71          48  1762128662   Pullup Jump Shot
raw tape +-3s of fill:
                ts  yes_price   size   tby
520853  1762128669       0.97  100.0  True
```

```
{"typ": "1h_total", "market_id": 969457, "slug": "", "line": 118.5, "yes_team": NaN, "side": "NO", "p_model": 1.0, "limit": 0.98, "sig_ts": 1766193241, "fill_ts": 1766193243, "fill_px": 0.9700000286102295, "print_size": 15.0, "shares": 7.5, "yes_final": 0.0, "pnl": 0.21845229144673795}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc          type_text
190517  234       2      2.3          59          57  1766193220  Defensive Rebound
190518  235       2      0.0          59          57  1766193226         End Period
190519  236       3    720.0          59          57  1766194128       Substitution
raw tape +-3s of fill:
                 ts  yes_price   size    tby
2861755  1766193243       0.03  15.00  False
2861756  1766193243       0.01  16.07  False
2861757  1766193243       0.02  30.00  False
2861758  1766193243       0.01   5.97  False
2861759  1766193243       0.01   5.00  False
2861760  1766193243       0.01  35.00  False
```

```
{"typ": "moneyline", "market_id": 651657, "slug": "", "line": NaN, "yes_team": "mia", "side": "NO", "p_model": 0.9644336550641325, "limit": 0.9444336550641325, "sig_ts": 1762145625, "fill_ts": 1762145627, "fill_px": 0.9399999976158142, "print_size": 100.0, "shares": 50.0, "yes_final": 0.0, "pnl": 2.9154001211281866}
ESPN plays around the signal state:
       seq  period  clock_s  home_score  away_score          wc           type_text
79074  452       4    272.0         120         110  1762145596  Floating Jump Shot
79075  453       4    259.0         120         110  1762145610   Driving Hook Shot
79076  454       4    255.0         120         110  1762145614   Defensive Rebound
raw tape +-3s of fill:
                ts  yes_price   size    tby
349834  1762145625       0.06   85.0  False
349835  1762145625       0.06   25.0  False
349836  1762145627       0.06  100.0  False
349837  1762145629       0.03  135.0  False
349838  1762145629       0.04  250.0  False
349839  1762145629       0.03  150.0  False
349840  1762145629       0.06   15.0  False
```

```
{"typ": "moneyline", "market_id": 927296, "slug": "", "line": NaN, "yes_team": "sas", "side": "YES", "p_model": 0.9610245776023363, "limit": 0.9410245776023363, "sig_ts": 1766194168, "fill_ts": 1766194170, "fill_px": 0.9399999976158142, "print_size": 204.7899932861328, "shares": 53.191490173339844, "yes_final": 1.0, "pnl": 3.1014895378868745}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc          type_text
190978  224       2     94.0          42          64  1766194153  Offensive Rebound
190979  225       2     94.0          42          66  1766194153           Tip Shot
190980  226       2     86.0          42          66  1766194162      Shooting Foul
raw tape +-3s of fill:
                 ts  yes_price        size   tby
2569101  1766194168       0.94  195.880005  True
2569102  1766194170       0.94  204.789993  True
2569103  1766194170       0.94  204.789993  True
2569104  1766194172       0.94   38.880001  True
2569105  1766194172       0.94  204.789993  True
2569106  1766194172       0.94  165.910004  True
2569107  1766194172       0.94   50.000000  True
2569108  1766194172       0.94  129.300003  True
2569109  1766194172       0.94  204.789993  True
2569110  1766194172       0.94   25.490000  True
```

```
{"typ": "moneyline", "market_id": 685544, "slug": "", "line": NaN, "yes_team": "sac", "side": "YES", "p_model": 0.954361170431828, "limit": 0.934361170431828, "sig_ts": 1763875055, "fill_ts": 1763875057, "fill_px": 0.8100000023841858, "print_size": 1.0, "shares": 0.5, "yes_final": 1.0, "pnl": 0.09269149880856276}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc                   type_text
138205  437       4     95.0         115         121  1763875037  Driving Floating Jump Shot
138206  438       4     92.0         115         121  1763875040           Defensive Rebound
138207  439       4     69.0         115         121  1763875086                   Jump Shot
raw tape +-3s of fill:
                 ts  yes_price        size    tby
1263510  1763875055       0.81    9.000000   True
1263511  1763875057       0.84  200.000000  False
1263512  1763875057       0.81    1.000000   True
1263513  1763875057       0.84  112.500000  False
1263514  1763875057       0.81   10.000000   True
1263515  1763875059       0.84    5.000000  False
1263516  1763875059       0.85   87.680000   True
1263517  1763875059       0.85   35.294113   True
1263518  1763875059       0.84  125.000000  False
1263519  1763875059       0.85  117.647057   True
```

```
{"typ": "spread", "market_id": 1038132, "slug": "", "line": -2.5, "yes_team": "chi", "side": "NO", "p_model": 0.9613263268148766, "limit": 0.9413263268148766, "sig_ts": 1766891657, "fill_ts": 1766891669, "fill_px": 0.8999999761581421, "print_size": 5.0, "shares": 2.5, "yes_final": 0.0, "pnl": 0.2432500582654029}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc          type_text
217936  453       4    129.0          96         103  1766891629  Defensive Rebound
217937  454       4    118.0          98         103  1766891642          Jump Shot
217938  455       4    101.0          98         103  1766891664     Offensive Foul
raw tape +-3s of fill:
                 ts  yes_price  size    tby
3375495  1766891669        0.1   5.0  False
```

```
{"typ": "spread", "market_id": 1038573, "slug": "", "line": -4.5, "yes_team": "phx", "side": "YES", "p_model": 0.9609812992492126, "limit": 0.9409812992492126, "sig_ts": 1766888745, "fill_ts": 1766888765, "fill_px": 0.8999999761581421, "print_size": 5.0, "shares": 2.5, "yes_final": 1.0, "pnl": 0.2432500582654029}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc                          type_text
216437  496       4    100.0         108         115  1766888714                Free Throw - 2 of 2
216438  497       4     86.0         108         118  1766888730                          Jump Shot
216439  498       4     73.0         108         118  1766888746  Out of Bounds - Bad Pass Turnover
raw tape +-3s of fill:
                 ts  yes_price  size   tby
3375797  1766888765        0.9   5.0  True
```

```
{"typ": "spread", "market_id": 678676, "slug": "", "line": -7.5, "yes_team": "bos", "side": "YES", "p_model": 0.999999, "limit": 0.979999, "sig_ts": 1763001401, "fill_ts": 1763001414, "fill_px": 0.8199999928474426, "print_size": 1.0, "shares": 0.5, "yes_final": 1.0, "pnl": 0.08778600348159671}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc           type_text
109415  459       4    183.0         122          85  1763001371  Layup Shot Putback
109416  460       4    167.0         122          85  1763001386          Layup Shot
109417  461       4    162.0         122          85  1763001391   Offensive Rebound
raw tape +-3s of fill:
                 ts  yes_price  size   tby
1041570  1763001414       0.82   1.0  True
```

```
{"typ": "total", "market_id": 976586, "slug": "", "line": 228.5, "yes_team": NaN, "side": "YES", "p_model": 0.9570870307242554, "limit": 0.9370870307242554, "sig_ts": 1766281668, "fill_ts": 1766281687, "fill_px": 0.8999999761581421, "print_size": 277.0, "shares": 55.55555725097656, "yes_final": 1.0, "pnl": 5.4055570153067904}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc                   type_text
193069  339       3    166.0          85          90  1766281633  Driving Floating Jump Shot
193070  340       3    146.0          87          90  1766281653   Driving Finger Roll Layup
193071  341       3    130.0          87          92  1766281667          Floating Jump Shot
raw tape +-3s of fill:
                 ts  yes_price   size   tby
2947450  1766281687        0.9  277.0  True
```

```
{"typ": "total", "market_id": 679936, "slug": "", "line": 223.5, "yes_team": NaN, "side": "YES", "p_model": 0.9709950229225854, "limit": 0.9509950229225854, "sig_ts": 1763010187, "fill_ts": 1763010202, "fill_px": 0.8500000238418579, "print_size": 10.0, "shares": 5.0, "yes_final": 1.0, "pnl": 0.7308748841751367}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc            type_text
113129  250       3    558.0          70          72  1763010152    Offensive Rebound
113130  251       3    558.0          70          73  1763010172  Free Throw - 2 of 2
113131  252       3    542.0          70          73  1763010190   Driving Layup Shot
raw tape +-3s of fill:
                 ts  yes_price  size   tby
1044176  1763010202       0.85  10.0  True
```

```
{"typ": "total", "market_id": 979231, "slug": "", "line": 226.5, "yes_team": NaN, "side": "YES", "p_model": 0.9501154340449826, "limit": 0.9301154340449825, "sig_ts": 1766278611, "fill_ts": 1766278623, "fill_px": 0.8899999856948853, "print_size": 90.0, "shares": 45.0, "yes_final": 1.0, "pnl": 4.817835632711649}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc           type_text
192930  200       2    363.0          53          50  1766278590  Bad Pass\nTurnover
192931  201       2    360.0          53          50  1766278596       Shooting Foul
192932  202       2    360.0          53          50  1766278608        Full Timeout
raw tape +-3s of fill:
                 ts  yes_price      size   tby
2949531  1766278623       0.89  90.00000  True
2949532  1766278623       0.90  47.66666  True
```


## C3_EXACT

cfg: `{'types': ('moneyline', 'spread', 'total', '1h_moneyline', '1h_spread', '1h_total'), 'p_min': 0.99, 'edge': 0.005, 'exact_only': True, 'd': 15, 'ttl': 20, 'max_fills': 1, 'cap': 50.0, 'pre_only': True}`

### Base (fills before the game's last ESPN play)
| n | games | trades_per_day | pnl | pnl_per_day | cost_per_day | c_per_share | win_rate | sharpe200 | sharpe252 | sharpe365 | t_game | worst_game | best_game | pnl_ex_top10 | avg_px |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 610.000 | 249.000 | 8.714 | 254.690 | 3.638 | 162.364 | 2.188 | 0.998 | 11.993 | 13.462 | 16.202 | 7.619 | -0.122 | 16.526 | 158.757 | 0.976 |

### Stress
| label | n | trades_per_day | pnl | pnl_per_day | c_per_share | win_rate | sharpe200 | t_game | worst_game | pnl_ex_top10 |
|---|---|---|---|---|---|---|---|---|---|---|
| base d=15 | 610 | 8.714 | 254.690 | 3.638 | 2.188 | 0.998 | 11.993 | 7.619 | -0.122 | 158.757 |
| d=5 | 796 | 11.371 | 505.318 | 7.219 | 3.157 | 0.999 | 8.553 | 6.196 | -0.122 | 278.015 |
| d=30 | 237 | 3.386 | 65.932 | 0.942 | 1.637 | 0.996 | 8.641 | 6.964 | -0.122 | 35.786 |
| d=60 | 127 | 1.814 | 109.212 | 1.560 | 5.057 | 0.992 | 2.753 | 1.635 | -0.122 | 12.034 |
| fee flat 0.05 | 610 | 8.714 | 250.109 | 3.573 | 2.148 | 0.998 | 11.967 | 7.597 | -0.125 | 155.676 |
| fee flat 0.03 | 610 | 8.714 | 254.690 | 3.638 | 2.188 | 0.998 | 11.993 | 7.619 | -0.122 | 158.757 |
| slip +1c | 610 | 8.714 | 149.506 | 2.136 | 1.289 | 0.998 | 8.185 | 4.888 | -0.275 | 61.010 |
| slip +2c | 610 | 8.714 | 121.640 | 1.738 | 1.050 | 0.998 | 7.222 | 4.318 | -0.427 | 39.895 |
| cap $10 | 610 | 8.714 | 113.188 | 1.617 | 2.266 | 0.998 | 10.211 | 6.394 | -0.122 | 67.574 |
| cap $200 | 610 | 8.714 | 375.267 | 5.361 | 2.252 | 0.998 | 10.200 | 6.095 | -0.122 | 215.087 |
| ttl 10 | 470 | 6.714 | 215.446 | 3.078 | 2.356 | 0.998 | 11.031 | 6.789 | -0.122 | 122.400 |
| ttl 60 | 692 | 9.886 | 269.582 | 3.851 | 2.108 | 0.999 | 12.366 | 7.797 | -0.122 | 168.884 |
| max_fills 3 | 667 | 9.529 | 269.061 | 3.844 | 2.125 | 0.999 | 11.967 | 7.859 | -0.122 | 168.664 |
| incl. post-buzzer fills | 837 | 11.957 | 916.085 | 13.087 | 5.972 | 0.998 | 3.115 | 1.829 | -0.122 | 227.907 |

### By market type
| typ | n | games | pnl | c_per_share | win | avg_px |
|---|---|---|---|---|---|---|
| 1h_moneyline | 40 | 40 | 20.479 | 1.983 | 1.000 | 0.958 |
| 1h_spread | 101 | 71 | 50.765 | 1.995 | 0.990 | 0.970 |
| 1h_total | 277 | 164 | 65.491 | 1.417 | 1.000 | 0.987 |
| total | 192 | 94 | 117.955 | 3.426 | 1.000 | 0.964 |

### By month
| month | n | pnl | c_per_share | win |
|---|---|---|---|---|
| 2025-10 | 31 | 32.314 | 2.745 | 1.000 |
| 2025-11 | 374 | 132.274 | 1.729 | 0.997 |
| 2025-12 | 205 | 90.102 | 3.200 | 1.000 |

### Post-buzzer split
| set | n | pnl | c_per_share | win | avg_px |
|---|---|---|---|---|---|
| fills before game end | 610 | 254.690 | 2.188 | 0.998 | 0.976 |
| fills at/after game end (post-buzzer) | 227 | 661.395 | 17.891 | 0.996 | 0.818 |
| all | 837 | 916.085 | 5.972 | 0.998 | 0.938 |

signal timing: {'n_signals': 609420, 'n_sig_before_end': 599086, 'n_sig_after_end': 10334}

### Placebos
| strategy | n | c_per_share | sharpe200 | note |
|---|---|---|---|---|
| model strategy | 610.000 | 2.188 | 11.993 |  |
| placebo: random side, same signals/limits (30 draws, mean) | 879.867 | -0.434 |  | sd 0.08c |
| placebo: buy market favourite (last print >= 0.85) at same times, any price<=0.999 | 165.000 | 0.936 | 2.286 | win 0.994, avg_px 0.977 |
| placebo: buy market favourite (last print >= 0.99) at same times, any price<=0.999 | 100.000 | -0.149 | -0.239 | win 0.990, avg_px 0.981 |

Price-matched (fill price bucket) model vs favourite-placebo:
| pb | n_model | c_per_share_model | win_model | n_fav | c_per_share_fav | win_fav |
|---|---|---|---|---|---|---|
| (0.0, 0.85] | 13 | 28.083 | 0.923 | 2 | -27.589 | 0.500 |
| (0.85, 0.9] | 9 | 10.581 | 1.000 | 2 | 13.831 | 1.000 |
| (0.9, 0.95] | 17 | 6.239 | 1.000 | 6 | 6.982 | 1.000 |
| (0.95, 0.97] | 8 | 3.885 | 1.000 | 1 | 3.885 | 1.000 |
| (0.97, 0.985] | 71 | 2.341 | 1.000 | 19 | 2.199 | 1.000 |
| (0.985, 1.0] | 492 | 0.970 | 1.000 | 135 | 0.904 | 1.000 |

### Compounding (DEV, sweep window 10s, settle +600s)
| B0 | f | geo_growth_pct_per_day | arith_growth_pct_per_day | max_dd_pct | final_equity | n_trades | mean_stake | frac_capacity_bound |
|---|---|---|---|---|---|---|---|---|
| 100.000 | 0.050 | 0.805 | 0.810 | 0.000 | 175.338 | 593.000 | 6.405 | 0.177 |
| 100.000 | 0.100 | 1.310 | 1.320 | 0.000 | 248.677 | 580.000 | 12.889 | 0.402 |
| 100.000 | 0.150 | 1.635 | 1.652 | 0.000 | 311.106 | 571.000 | 17.240 | 0.627 |
| 100.000 | 0.250 | 2.049 | 2.084 | 0.000 | 413.666 | 539.000 | 23.646 | 0.701 |
| 100.000 | 0.330 | 2.296 | 2.350 | 0.000 | 489.930 | 524.000 | 27.691 | 0.725 |
| 100.000 | 0.500 | 2.439 | 2.489 | 0.000 | 540.146 | 478.000 | 34.252 | 0.778 |
| 1000.000 | 0.050 | 0.446 | 0.447 | 0.000 | 1365.087 | 593.000 | 27.495 | 0.779 |
| 1000.000 | 0.100 | 0.661 | 0.666 | 0.000 | 1585.912 | 593.000 | 38.650 | 0.909 |
| 1000.000 | 0.150 | 0.800 | 0.810 | 0.000 | 1746.895 | 593.000 | 43.834 | 0.943 |
| 1000.000 | 0.250 | 0.947 | 0.964 | 0.000 | 1934.526 | 593.000 | 50.914 | 0.961 |
| 1000.000 | 0.330 | 1.019 | 1.039 | 0.000 | 2033.086 | 593.000 | 55.144 | 0.970 |
| 1000.000 | 0.500 | 1.131 | 1.161 | 0.000 | 2197.765 | 591.000 | 62.073 | 0.975 |
| 10000.000 | 0.050 | 0.143 | 0.143 | 0.000 | 11048.534 | 593.000 | 56.012 | 0.971 |
| 10000.000 | 0.100 | 0.171 | 0.172 | 0.000 | 11269.758 | 593.000 | 68.173 | 0.985 |
| 10000.000 | 0.150 | 0.182 | 0.183 | 0.000 | 11360.050 | 593.000 | 75.971 | 0.987 |
| 10000.000 | 0.250 | 0.200 | 0.201 | 0.000 | 11498.868 | 593.000 | 88.970 | 0.988 |
| 10000.000 | 0.330 | 0.208 | 0.208 | 0.000 | 11562.547 | 593.000 | 97.002 | 0.992 |
| 10000.000 | 0.500 | 0.217 | 0.218 | 0.000 | 11640.805 | 593.000 | 106.195 | 0.997 |

DEV-chosen f (rule: largest f <= 0.25 with DEV max-DD >= -25% at $1k and >= -35% at $100) = **0.25** (frozen value in frozen.py: 0.25)

Capacity curve at frozen f:
| B0 | geo_growth_pct_per_day | pnl_per_day | mean_stake | frac_stake_limited_by_book |
|---|---|---|---|---|
| 100.000 | 2.049 | 4.481 | 23.646 | 0.701 |
| 300.000 | 1.575 | 8.513 | 37.662 | 0.846 |
| 1000.000 | 0.947 | 13.350 | 50.914 | 0.961 |
| 3000.000 | 0.495 | 17.675 | 65.336 | 0.981 |
| 10000.000 | 0.200 | 21.412 | 88.970 | 0.988 |
| 30000.000 | 0.079 | 24.369 | 112.411 | 0.998 |
| 100000.000 | 0.024 | 24.534 | 113.403 | 1.000 |

### Hand-checks (3 per market type)

```
{"typ": "1h_moneyline", "market_id": 654716, "slug": "", "line": NaN, "yes_team": "hou", "side": "YES", "p_model": 1.0, "limit": 0.995, "sig_ts": 1761781337, "fill_ts": 1761781339, "fill_px": 0.9700000286102295, "print_size": 150.0, "shares": 51.546390533447266, "yes_final": 1.0, "pnl": 1.5013902837119995}
ESPN plays around the signal state:
       seq  period  clock_s  home_score  away_score          wc           type_text
67068  230       2      0.2          63          70  1761781317  Bad Pass\nTurnover
67069  231       2      0.0          63          70  1761781322          End Period
67070  232       3    720.0          63          70  1761782156        Substitution
raw tape +-3s of fill:
                ts  yes_price   size   tby
390123  1761781339       0.97  150.0  True
```

```
{"typ": "1h_moneyline", "market_id": 926503, "slug": "", "line": NaN, "yes_team": "sac", "side": "YES", "p_model": 1.0, "limit": 0.995, "sig_ts": 1765760761, "fill_ts": 1765760773, "fill_px": 0.9900000095367432, "print_size": 15.0, "shares": 7.5, "yes_final": 1.0, "pnl": 0.07277243050339166}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc          type_text
241752  235       2      1.6          51          52  1765760740  Offensive Rebound
241753  236       2      0.0          51          52  1765760746         End Period
241754  237       3    720.0          51          52  1765761595       Substitution
raw tape +-3s of fill:
                 ts  yes_price  size   tby
2547407  1765760773       0.99  15.0  True
```

```
{"typ": "1h_moneyline", "market_id": 659348, "slug": "", "line": NaN, "yes_team": "hou", "side": "YES", "p_model": 1.0, "limit": 0.995, "sig_ts": 1762048936, "fill_ts": 1762048946, "fill_px": 0.9900000095367432, "print_size": 50.0, "shares": 25.0, "yes_final": 1.0, "pnl": 0.24257476834463887}
ESPN plays around the signal state:
       seq  period  clock_s  home_score  away_score          wc            type_text
74596  411       4    485.0          78         111  1762048898        Shooting Foul
74597  412       4    485.0          79         111  1762048921  Free Throw - 1 of 2
74598  413       4    485.0          80         111  1762048938  Free Throw - 2 of 2
raw tape +-3s of fill:
                ts  yes_price  size   tby
485194  1762048946       0.99  50.0  True
485195  1762048946       0.99  30.0  True
485196  1762048946       0.99  20.0  True
```

```
{"typ": "1h_spread", "market_id": 1044301, "slug": "", "line": -1.5, "yes_team": "gsw", "side": "NO", "p_model": 1.0, "limit": 0.995, "sig_ts": 1766957896, "fill_ts": 1766957897, "fill_px": 0.9900000095367432, "print_size": 75.0, "shares": 37.5, "yes_final": 0.0, "pnl": 0.3638621525169583}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc          type_text
219642  245       2      0.3          65          64  1766957870  Offensive Rebound
219643  246       2      0.0          65          64  1766957881         End Period
219644  247       3    720.0          65          64  1766958739       Substitution
raw tape +-3s of fill:
                 ts  yes_price  size    tby
3387752  1766957897       0.01  75.0  False
3387753  1766957897       0.02  12.5  False
3387754  1766957897       0.02  25.0  False
```

```
{"typ": "1h_spread", "market_id": 992952, "slug": "", "line": -3.5, "yes_team": "gsw", "side": "NO", "p_model": 1.0, "limit": 0.995, "sig_ts": 1766462999, "fill_ts": 1766463005, "fill_px": 0.9900000095367432, "print_size": 15.0, "shares": 7.5, "yes_final": 0.0, "pnl": 0.07277243050339166}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc          type_text
203073  257       2      0.1          58          57  1766462980  Offensive Rebound
203074  258       2      0.0          58          57  1766462984         End Period
203075  259       3    720.0          58          57  1766463923       Substitution
raw tape +-3s of fill:
                 ts  yes_price  size    tby
3109903  1766463005       0.01  15.0  False
```

```
{"typ": "1h_spread", "market_id": 661198, "slug": "", "line": -5.5, "yes_team": "min", "side": "NO", "p_model": 1.0, "limit": 0.995, "sig_ts": 1762218923, "fill_ts": 1762218925, "fill_px": 0.9700000286102295, "print_size": 100.0, "shares": 50.0, "yes_final": 0.0, "pnl": 1.4563486096449196}
ESPN plays around the signal state:
       seq  period  clock_s  home_score  away_score          wc          type_text
79353  235       2      1.5          59          63  1762218901  Defensive Rebound
79354  236       2      0.0          59          63  1762218908         End Period
79355  237       3    720.0          59          63  1762219794       Substitution
raw tape +-3s of fill:
                ts  yes_price   size    tby
525118  1762218925       0.03  100.0  False
```

```
{"typ": "1h_total", "market_id": 1076784, "slug": "", "line": 125.5, "yes_team": NaN, "side": "YES", "p_model": 1.0, "limit": 0.995, "sig_ts": 1767229558, "fill_ts": 1767229565, "fill_px": 0.9900000095367432, "print_size": 35.0, "shares": 17.5, "yes_final": 1.0, "pnl": 0.1698023378412472}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc          type_text
231885  254       2     51.6          65          59  1767229529  Defensive Rebound
231886  255       2     36.9          65          62  1767229543          Jump Shot
231887  256       2     25.1          65          62  1767229558          Jump Shot
raw tape +-3s of fill:
                 ts  yes_price  size   tby
3440493  1767229565       0.99  35.0  True
```

```
{"typ": "1h_total", "market_id": 688562, "slug": "", "line": 118.5, "yes_team": NaN, "side": "YES", "p_model": 1.0, "limit": 0.995, "sig_ts": 1763516149, "fill_ts": 1763516157, "fill_px": 0.9900000095367432, "print_size": 25.0, "shares": 12.5, "yes_final": 1.0, "pnl": 0.12128738417231943}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc                   type_text
126667  211       2     65.0          52          65  1763516120           Cutting Dunk Shot
126668  212       2     51.1          52          67  1763516134          Driving Layup Shot
126669  213       2     36.0          54          67  1763516152  Driving Floating Jump Shot
raw tape +-3s of fill:
                 ts  yes_price  size   tby
1315516  1763516157       0.99  25.0  True
```

```
{"typ": "1h_total", "market_id": 692684, "slug": "", "line": 105.5, "yes_team": NaN, "side": "YES", "p_model": 1.0, "limit": 0.995, "sig_ts": 1763687216, "fill_ts": 1763687217, "fill_px": 0.9900000095367432, "print_size": 35.0, "shares": 17.5, "yes_final": 1.0, "pnl": 0.1698023378412472}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc            type_text
133234  234       2     32.1          56          49  1763687166        Personal Foul
133235  235       2     32.1          57          49  1763687201  Free Throw - 1 of 2
133236  236       2     32.1          58          49  1763687223  Free Throw - 2 of 2
raw tape +-3s of fill:
                 ts  yes_price  size   tby
1416741  1763687217       0.99  35.0  True
```

```
{"typ": "total", "market_id": 675643, "slug": "", "line": 227.5, "yes_team": NaN, "side": "YES", "p_model": 1.0, "limit": 0.995, "sig_ts": 1762918126, "fill_ts": 1762918133, "fill_px": 0.9900000095367432, "print_size": 10.0, "shares": 5.0, "yes_final": 1.0, "pnl": 0.048514953668927774}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc             type_text
106493  485       4     18.0         126         102  1762918092   Free Throw - 2 of 2
106494  486       4      0.0         126         102  1762918111  Turnaround Jump Shot
106495  487       4      0.0         126         102  1762918120     Offensive Rebound
raw tape +-3s of fill:
                ts  yes_price  size   tby
925849  1762918133       0.99  10.0  True
```

```
{"typ": "total", "market_id": 679864, "slug": "", "line": 238.5, "yes_team": NaN, "side": "YES", "p_model": 1.0, "limit": 0.995, "sig_ts": 1763087372, "fill_ts": 1763087390, "fill_px": 0.9900000095367432, "print_size": 5.0, "shares": 2.5, "yes_final": 1.0, "pnl": 0.024257476834463887}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc            type_text
113811  475       4     38.4         111         126  1763087334    Offensive Rebound
113812  476       4     30.6         113         126  1763087357    Cutting Dunk Shot
113813  477       4      6.6         113         126  1763087388  Shot Clock Turnover
raw tape +-3s of fill:
                 ts  yes_price  size   tby
1043925  1763087390       0.99   5.0  True
1043926  1763087390       0.99  10.0  True
```

```
{"typ": "total", "market_id": 906656, "slug": "", "line": 238.5, "yes_team": NaN, "side": "YES", "p_model": 1.0, "limit": 0.995, "sig_ts": 1765516548, "fill_ts": 1765516558, "fill_px": 0.9800000190734863, "print_size": 255.0, "shares": 51.020408630371094, "yes_final": 1.0, "pnl": 0.9904072261618575}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc         type_text
236056  445       4     41.7         103         134  1765516508  Pullup Jump Shot
236057  446       4     21.2         103         136  1765516533         Dunk Shot
236058  447       4     11.1         103         136  1765516547     Shooting Foul
raw tape +-3s of fill:
                 ts  yes_price   size   tby
2397470  1765516558       0.98  255.0  True
2397471  1765516558       0.97   15.0  True
```
