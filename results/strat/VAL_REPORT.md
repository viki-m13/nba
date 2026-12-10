# VAL REPORT (VAL = game dates 2026-01-01..2026-02-28; 59 game days)

Three configs frozen on DEV (frozen.py, F_STAR=0.25), each run ONCE on VAL with `python3 src/strat/run_val.py VAL`; no parameter changed after
seeing VAL.  Integrity: code edits made after the first run (chunking in states.py, `overrides`/`months` plumbing) are listed in DEVIATIONS.md;
VAL was then re-run from scratch (caches rebuilt from raw data): **output byte-identical** (VAL_tables_first_run.md vs VAL_tables.md; val_headline json identical).

## Headline (pre-buzzer fills, d=15 s, TTL 20 s, $50 cap, fee 0.03)

| config | n | trades/day | $/day | c/share | win | Sharpe200 (252 / 365) | t(game) | worst game | ex-top10 |
|---|---|---|---|---|---|---|---|---|---|
| C1_LOCK_NONML | 1370 | 25.8 | 8.14 | 3.48 | 98.0% | 7.46 (8.38 / 10.08) | 4.34 | -$51 | +$315 |
| C2_LOCK_ALL | 1208 | 22.8 | 12.83 | 4.51 | 96.2% | 7.17 | 4.26 | -$67.5 | +$508 |
| C3_EXACT | 345 | 6.5 | 1.91 | 2.58 | 100% | 9.13 | 5.08 | ~0 | +$46.8 |

Stress: d=30 s Sharpe 5.4 / 5.4 / 5.3 (C1 2.6 c/sh); +1c slippage 2.5 / 3.5 / 1.66 c/share; +2c 1.56 / - / 1.29 c/share; fee 0.05: C1 3.38 c/share; C1 d=60 Sharpe 2.0.
PREREG pass-bar checks (Sharpe, t>=3, >=0.5c, +1c slip, ex-top10, d=30, placebos): all True for all three configs.

## Placebos on VAL
- Random side on same signals: C1 -0.39 c/share, C2 -0.68 c/share (model clearly better).
- "Buy favourite at the same times": C1 1.3-1.4 c/share; C2 1.56 c (>=0.85) / 0.55 c (>=0.95).  Model beats both, by 2.5x (C1) and ~3x (C2).
- C2's moneyline component is only ~0.97 c/share; its edge is in spreads (7.6 c) and totals (4.3 c).

## Compounding on VAL (f = 0.25 chosen on DEV; geometric mean daily growth)
| config | $100 | $1k | $10k |
|---|---|---|---|
| C1 | 4.5%/day (max-DD -33%) | 2.0% | 0.5% |
| C2 | 5.4%/day (max-DD -42%) | 2.2% (-40%) | -0.12% (negative above ~$3k) |
| C3 | 1.9% | 1.0% | 0.29% |

Capacity binds almost immediately (below ~$100-300).  **20%/day is not achieved**; Sharpe >= 5 is achieved on DEV and VAL for all three.

## Verdict
All three configs pass the PREREG bar on VAL.  Best on VAL by Sharpe: C3 (9.1) but lowest $; best $: C2 (4.5 c/share, $12.8/day at the cap, but fatter tail and
unstable compounding at large bankroll).  Caveats in DEV_REPORT apply (placebo-bucket overlap, heavy tail, fee assumption, TTL).

Equity: `results/strat/val_equity.png`; per-fill CSVs `val_fills_<cfg>.csv`.

---
# Full generated tables (verbatim VAL_tables.md; includes hand-checks)

World: {'split': 'VAL', 'n_markets': 17220, 'n_games': 398, 'n_days': 53, 'n_bad_sync_games': 5, 'n_unresolved': 0, 'n_fills': 5401423}


## C1_LOCK_NONML

cfg: `{'types': ('total', 'spread', '1h_moneyline', '1h_spread', '1h_total'), 'p_min': 0.97, 'edge': 0.01, 'd': 15, 'ttl': 20, 'max_fills': 1, 'cap': 50.0, 'pre_only': True}`

### Base (fills before the game's last ESPN play)
| n | games | trades_per_day | pnl | pnl_per_day | cost_per_day | c_per_share | win_rate | sharpe200 | sharpe252 | sharpe365 | t_game | worst_game | best_game | pnl_ex_top10 | avg_px |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1370.000 | 336.000 | 25.849 | 431.493 | 8.141 | 221.056 | 3.481 | 0.980 | 7.464 | 8.379 | 10.084 | 4.342 | -51.082 | 30.131 | 314.680 | 0.945 |

### Stress
| label | n | trades_per_day | pnl | pnl_per_day | c_per_share | win_rate | sharpe200 | t_game | worst_game | pnl_ex_top10 |
|---|---|---|---|---|---|---|---|---|---|---|
| base d=15 | 1370 | 25.849 | 431.493 | 8.141 | 3.481 | 0.980 | 7.464 | 4.342 | -51.082 | 314.680 |
| d=5 | 1727 | 32.585 | 935.203 | 17.645 | 5.505 | 0.983 | 7.934 | 4.135 | -57.214 | 533.624 |
| d=30 | 1118 | 21.094 | 263.101 | 4.964 | 2.575 | 0.979 | 5.361 | 2.869 | -50.616 | 182.099 |
| d=60 | 924 | 17.434 | 123.963 | 2.339 | 1.482 | 0.973 | 2.045 | 1.155 | -49.882 | 13.263 |
| fee flat 0.05 | 1370 | 25.849 | 419.450 | 7.914 | 3.384 | 0.980 | 7.295 | 4.233 | -51.123 | 304.505 |
| fee flat 0.03 | 1370 | 25.849 | 431.493 | 8.141 | 3.481 | 0.980 | 7.464 | 4.342 | -51.082 | 314.680 |
| slip +1c | 1370 | 25.849 | 310.000 | 5.849 | 2.507 | 0.980 | 5.591 | 3.179 | -51.077 | 205.597 |
| slip +2c | 1370 | 25.849 | 192.532 | 3.633 | 1.561 | 0.980 | 3.602 | 2.003 | -51.073 | 98.820 |
| cap $10 | 1370 | 25.849 | 231.812 | 4.374 | 3.277 | 0.980 | 7.529 | 4.434 | -30.385 | 170.409 |
| cap $200 | 1370 | 25.849 | 623.997 | 11.774 | 3.725 | 0.980 | 7.831 | 4.447 | -95.695 | 413.283 |
| ttl 10 | 1151 | 21.717 | 298.510 | 5.632 | 3.065 | 0.980 | 6.047 | 3.387 | -51.082 | 209.553 |
| ttl 60 | 1548 | 29.208 | 421.001 | 7.943 | 2.782 | 0.977 | 6.507 | 3.422 | -51.082 | 283.131 |
| max_fills 3 | 2368 | 44.679 | 595.068 | 11.228 | 2.697 | 0.978 | 5.517 | 3.366 | -87.126 | 407.772 |
| incl. post-buzzer fills | 1448 | 27.321 | 459.846 | 8.676 | 3.493 | 0.981 | 7.976 | 4.626 | -51.082 | 342.391 |

### By market type
| typ | n | games | pnl | c_per_share | win | avg_px |
|---|---|---|---|---|---|---|
| 1h_moneyline | 11 | 11 | 2.276 | 4.932 | 1.000 | 0.954 |
| 1h_spread | 48 | 32 | 24.338 | 4.867 | 1.000 | 0.963 |
| 1h_total | 52 | 40 | 25.151 | 4.558 | 1.000 | 0.964 |
| spread | 568 | 237 | 240.037 | 4.855 | 0.986 | 0.949 |
| total | 691 | 215 | 139.691 | 2.199 | 0.973 | 0.953 |

### By month
| month | n | pnl | c_per_share | win |
|---|---|---|---|---|
| 2026-01 | 704 | 215.822 | 2.959 | 0.974 |
| 2026-02 | 666 | 215.671 | 4.227 | 0.986 |

### Post-buzzer split
| set | n | pnl | c_per_share | win | avg_px |
|---|---|---|---|---|---|
| fills before game end | 1370 | 431.493 | 3.481 | 0.980 | 0.945 |
| fills at/after game end (post-buzzer) | 78 | 28.353 | 3.677 | 1.000 | 0.962 |
| all | 1448 | 459.846 | 3.493 | 0.981 | 0.946 |

signal timing: {'n_signals': 756886, 'n_sig_before_end': 741323, 'n_sig_after_end': 15563}

### Placebos
| strategy | n | c_per_share | sharpe200 | note |
|---|---|---|---|---|
| model strategy | 1370.000 | 3.481 | 7.464 |  |
| placebo: random side, same signals/limits (30 draws, mean) | 2845.433 | -0.391 |  | sd 0.09c |
| placebo: buy market favourite (last print >= 0.85) at same times, any price<=0.999 | 2117.000 | 1.329 | 5.673 | win 0.984, avg_px 0.971 |
| placebo: buy market favourite (last print >= 0.97) at same times, any price<=0.999 | 1725.000 | 1.387 | 15.401 | win 0.993, avg_px 0.980 |

Price-matched (fill price bucket) model vs favourite-placebo:
| pb | n_model | c_per_share_model | win_model | n_fav | c_per_share_fav | win_fav |
|---|---|---|---|---|---|---|
| (0.0, 0.85] | 33 | 33.497 | 0.970 | 11 | 5.984 | 0.455 |
| (0.85, 0.9] | 61 | 6.966 | 0.984 | 47 | 5.216 | 0.979 |
| (0.9, 0.95] | 406 | 3.851 | 0.963 | 235 | 3.381 | 0.962 |
| (0.95, 0.97] | 259 | -0.057 | 0.977 | 188 | -1.843 | 0.968 |
| (0.97, 0.985] | 600 | 1.753 | 0.993 | 752 | 1.498 | 0.989 |
| (0.985, 1.0] | 11 | 1.096 | 1.000 | 884 | 0.851 | 0.997 |

### PREREG pass bar
| check | passed |
|---|---|
| Sharpe200 >= 5 | True |
| game-clustered t >= 3 | True |
| mean >= +0.5c/share net | True |
| positive with +1c slip | True |
| positive without top 10 games | True |
| positive at d=30s | True |
| beats random-side placebo | True |
| beats favourite placebo (c/share) | True |

### Compounding at frozen f=0.25
| B0 | f | geo_growth_pct_per_day | arith_growth_pct_per_day | max_dd_pct | final_equity | n_trades | mean_stake | frac_capacity_bound |
|---|---|---|---|---|---|---|---|---|
| 100.000 | 0.250 | 4.492 | 5.015 | -32.991 | 1026.404 | 1223.000 | 20.189 | 0.892 |
| 1000.000 | 0.250 | 1.989 | 2.046 | -7.576 | 2840.524 | 1282.000 | 31.757 | 0.980 |
| 10000.000 | 0.250 | 0.505 | 0.510 | -1.189 | 13060.495 | 1282.000 | 44.848 | 0.998 |

Capacity curve:
| B0 | geo_growth_pct_per_day | pnl_per_day | mean_stake | frac_stake_limited_by_book |
|---|---|---|---|---|
| 100.000 | 4.492 | 17.479 | 20.189 | 0.892 |
| 300.000 | 3.204 | 24.460 | 25.340 | 0.958 |
| 1000.000 | 1.989 | 34.727 | 31.757 | 0.980 |
| 3000.000 | 1.125 | 45.782 | 37.970 | 0.992 |
| 10000.000 | 0.505 | 57.745 | 44.848 | 0.998 |
| 30000.000 | 0.186 | 58.642 | 45.561 | 1.000 |
| 100000.000 | 0.058 | 58.642 | 45.561 | 1.000 |

### Hand-checks (3 per market type)

```
{"typ": "1h_moneyline", "market_id": 1274899, "slug": "", "line": NaN, "yes_team": "lac", "side": "NO", "p_model": 1.0, "limit": 0.99, "sig_ts": 1769573403, "fill_ts": 1769573409, "fill_px": 0.9800000190734863, "print_size": 3.680000066757202, "shares": 1.840000033378601, "yes_final": 0.0, "pnl": 0.03571804652523754}
ESPN plays around the signal state:
       seq  period  clock_s  home_score  away_score          wc                         type_text
95763  222       2      0.0          54          53  1769573383  Ref-Initiated Review (Supported)
95764  223       2      0.0          54          53  1769573388                        End Period
95765  224       3    720.0          54          53  1769574424                      Substitution
raw tape +-3s of fill:
                 ts  yes_price   size    tby
2748538  1769573409       0.02   3.68  False
2748539  1769573409       0.01  25.00  False
```

```
{"typ": "1h_moneyline", "market_id": 1358477, "slug": "", "line": NaN, "yes_team": "cle", "side": "NO", "p_model": 1.0, "limit": 0.99, "sig_ts": 1770692960, "fill_ts": 1770692963, "fill_px": 0.9399999976158142, "print_size": 7.369999885559082, "shares": 3.684999942779541, "yes_final": 0.0, "pnl": 0.2148649855907367}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc          type_text
142103  239       2      0.9          59          54  1770692937  Defensive Rebound
142104  240       2      0.0          59          54  1770692945         End Period
142105  241       3    720.0          59          54  1770693857       Substitution
raw tape +-3s of fill:
                 ts  yes_price   size    tby
4166013  1770692963       0.06   7.37  False
4166014  1770692963       0.01   5.00  False
4166015  1770692963       0.06   7.37  False
4166016  1770692963       0.06   5.63  False
4166017  1770692963       0.03  25.00  False
4166018  1770692963       0.02  25.00  False
4166019  1770692963       0.02   5.00  False
```

```
{"typ": "1h_moneyline", "market_id": 1358510, "slug": "", "line": NaN, "yes_team": "phi", "side": "YES", "p_model": 1.0, "limit": 0.99, "sig_ts": 1770696617, "fill_ts": 1770696619, "fill_px": 0.9800000190734863, "print_size": 5.0, "shares": 2.5, "yes_final": 1.0, "pnl": 0.04852995363762602}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc          type_text
143561  234       2      0.0          64          65  1770696594  Offensive Rebound
143562  235       2      0.0          64          65  1770696602         End Period
143563  236       3    720.0          64          65  1770697434       Substitution
raw tape +-3s of fill:
                 ts  yes_price  size   tby
4166891  1770696619       0.98   5.0  True
4166892  1770696619       0.99   5.0  True
4166893  1770696619       0.97   5.0  True
```

```
{"typ": "1h_spread", "market_id": 1413053, "slug": "", "line": -4.5, "yes_team": "atl", "side": "NO", "p_model": 1.0, "limit": 0.99, "sig_ts": 1771796261, "fill_ts": 1771796268, "fill_px": 0.949999988079071, "print_size": 5.0, "shares": 2.5, "yes_final": 0.0, "pnl": 0.12143752916017547}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc          type_text
166815  235       2      0.1          60          56  1771796244  Offensive Rebound
166816  236       2      0.0          60          56  1771796246         End Period
166817  237       3    720.0          60          56  1771797133       Substitution
raw tape +-3s of fill:
                 ts  yes_price  size    tby
5213129  1771796268       0.05   5.0  False
5213130  1771796268       0.01   5.0  False
5213131  1771796268       0.01   5.0  False
5213132  1771796268       0.01  15.0  False
5213133  1771796268       0.02   5.0  False
5213134  1771796268       0.01   5.0  False
5213135  1771796268       0.02   5.0  False
```

```
{"typ": "1h_spread", "market_id": 1270019, "slug": "", "line": -3.5, "yes_team": "cle", "side": "YES", "p_model": 1.0, "limit": 0.99, "sig_ts": 1769476545, "fill_ts": 1769476557, "fill_px": 0.9599999785423279, "print_size": 5.630000114440918, "shares": 2.815000057220459, "yes_final": 1.0, "pnl": 0.1093571808729995}
ESPN plays around the signal state:
       seq  period  clock_s  home_score  away_score          wc                      type_text
89996  236       2      0.0          61          56  1769476530  Ref-Initiated Review (Stands)
89997  237       2      0.0          61          56  1769476530                     End Period
89998  238       3    720.0          61          56  1769476546                   Substitution
raw tape +-3s of fill:
                 ts  yes_price        size   tby
2645601  1769476557       0.96    5.630000  True
2645602  1769476557       0.97   76.077499  True
2645603  1769476559       0.97  123.919998  True
2645604  1769476559       0.97  100.000000  True
```

```
{"typ": "1h_spread", "market_id": 1423843, "slug": "", "line": -2.5, "yes_team": "lal", "side": "YES", "p_model": 1.0, "limit": 0.99, "sig_ts": 1771994334, "fill_ts": 1771994340, "fill_px": 0.9800000190734863, "print_size": 5.0, "shares": 2.5, "yes_final": 1.0, "pnl": 0.04852995363762602}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc          type_text
177341  239       2      0.1          56          53  1771994316  Offensive Rebound
177342  240       2      0.0          56          53  1771994319         End Period
177343  241       3    720.0          56          53  1771995234       Substitution
raw tape +-3s of fill:
                 ts  yes_price        size   tby
5341133  1771994340       0.98    5.000000  True
5341134  1771994340       0.99  101.059998  True
5341135  1771994340       0.99    5.000000  True
5341136  1771994340       0.99    8.190000  True
5341137  1771994340       0.95    3.940000  True
5341138  1771994340       0.99    5.000000  True
5341139  1771994342       0.96   19.950001  True
5341140  1771994342       0.96    5.050000  True
```

```
{"typ": "1h_total", "market_id": 1179538, "slug": "", "line": 119.5, "yes_team": NaN, "side": "YES", "p_model": 1.0, "limit": 0.99, "sig_ts": 1768354420, "fill_ts": 1768354426, "fill_px": 0.9800000190734863, "print_size": 6.860000133514404, "shares": 3.430000066757202, "yes_final": 1.0, "pnl": 0.06658309768671247}
ESPN plays around the signal state:
       seq  period  clock_s  home_score  away_score          wc              type_text
46070  219       2    105.0          67          52  1768354395              Dunk Shot
46071  220       2     99.0          69          52  1768354405     Driving Layup Shot
46072  221       2     99.0          69          52  1768354412  Defensive Goaltending
raw tape +-3s of fill:
                 ts  yes_price   size   tby
1570769  1768354426       0.98   6.86  True
1570770  1768354426       0.99  60.00  True
1570771  1768354426       0.98   8.12  True
1570772  1768354426       0.99  15.26  True
1570773  1768354426       0.99  16.25  True
1570774  1768354426       0.99  35.00  True
1570775  1768354426       0.97   9.50  True
1570776  1768354426       0.99  10.00  True
```

```
{"typ": "1h_total", "market_id": 1086096, "slug": "", "line": 116.5, "yes_team": NaN, "side": "NO", "p_model": 1.0, "limit": 0.99, "sig_ts": 1767402593, "fill_ts": 1767402605, "fill_px": 0.9399999976158142, "print_size": 5.480000019073486, "shares": 2.740000009536743, "yes_final": 0.0, "pnl": 0.15976392719389307}
ESPN plays around the signal state:
      seq  period  clock_s  home_score  away_score          wc          type_text
4990  228       2      3.7          64          50  1767402570  Defensive Rebound
4991  229       2      0.0          64          50  1767402578         End Period
4992  230       3    720.0          64          50  1767402581       Substitution
raw tape +-3s of fill:
                ts  yes_price       size    tby
467611  1767402605       0.06   5.480000  False
467612  1767402605       0.02   5.780000  False
467613  1767402605       0.01  11.520000  False
467614  1767402605       0.01  35.000000  False
467615  1767402605       0.02  20.370001  False
```

```
{"typ": "1h_total", "market_id": 1339943, "slug": "", "line": 118.5, "yes_team": NaN, "side": "YES", "p_model": 1.0, "limit": 0.99, "sig_ts": 1770341746, "fill_ts": 1770341753, "fill_px": 0.9800000190734863, "print_size": 10.260000228881836, "shares": 5.130000114440918, "yes_final": 1.0, "pnl": 0.09958346708593357}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc           type_text
126839  230       2     48.0          56          60  1770341725   Defensive Rebound
126840  231       2     41.8          59          60  1770341731           Jump Shot
126841  232       2     21.8          59          60  1770341755  Bad Pass\nTurnover
raw tape +-3s of fill:
                 ts  yes_price    size   tby
3952048  1770341753       0.98   10.26  True
3952049  1770341753       0.99   30.00  True
3952050  1770341753       0.99   17.50  True
3952051  1770341753       0.99  100.00  True
3952052  1770341753       0.99   15.00  True
3952053  1770341753       0.99   35.00  True
3952054  1770341753       0.99   35.00  True
```

```
{"typ": "spread", "market_id": 1413064, "slug": "", "line": -9.5, "yes_team": "min", "side": "NO", "p_model": 0.9711997912603805, "limit": 0.9611997912603805, "sig_ts": 1771811030, "fill_ts": 1771811040, "fill_px": 0.9399999976158142, "print_size": 7.0, "shares": 3.5, "yes_final": 0.0, "pnl": 0.20407800847897306}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc            type_text
169717  305       3    292.0          70          82  1771810996   Driving Layup Shot
169718  306       3    273.0          70          82  1771811015  Step Back Jump Shot
169719  307       3    268.0          70          82  1771811020    Defensive Rebound
raw tape +-3s of fill:
                 ts  yes_price  size    tby
5214133  1771811040       0.06   7.0  False
```

```
{"typ": "spread", "market_id": 1143333, "slug": "", "line": -15.5, "yes_team": "gsw", "side": "YES", "p_model": 0.982526889605896, "limit": 0.972526889605896, "sig_ts": 1768021520, "fill_ts": 1768021534, "fill_px": 0.9700000286102295, "print_size": 47.790000915527344, "shares": 23.895000457763672, "yes_final": 1.0, "pnl": 0.6959890138825768}
ESPN plays around the signal state:
       seq  period  clock_s  home_score  away_score          wc            type_text
34373  380       4    340.0         120          92  1768021487  Free Throw - 3 of 3
34374  381       4    327.0         120          92  1768021505        Shooting Foul
34375  382       4    327.0         120          93  1768021545  Free Throw - 1 of 2
raw tape +-3s of fill:
                 ts  yes_price       size   tby
1116046  1768021534       0.97  47.790001  True
```

```
{"typ": "spread", "market_id": 1185133, "slug": "", "line": -2.5, "yes_team": "gsw", "side": "YES", "p_model": 0.9768628862597308, "limit": 0.9668628862597308, "sig_ts": 1768541067, "fill_ts": 1768541070, "fill_px": 0.9599999785423279, "print_size": 1.125, "shares": 0.5625, "yes_final": 1.0, "pnl": 0.02185201171960216}
ESPN plays around the signal state:
       seq  period  clock_s  home_score  away_score          wc                       type_text
55913  389       4    425.0         110          96  1768540853  Coach's Challenge (Overturned)
55914  390       4    411.0         113          96  1768541052                       Jump Shot
55915  391       4    400.0         113          98  1768541065             Fade Away Jump Shot
raw tape +-3s of fill:
                 ts  yes_price   size   tby
1666147  1768541070       0.96  1.125  True
1666148  1768541072       0.96  4.450  True
```

```
{"typ": "total", "market_id": 1437004, "slug": "", "line": 225.5, "yes_team": NaN, "side": "NO", "p_model": 0.9733719822135625, "limit": 0.9633719822135625, "sig_ts": 1772168130, "fill_ts": 1772168144, "fill_px": 0.9200000166893005, "print_size": 5.0, "shares": 2.5, "yes_final": 0.0, "pnl": 0.19447995931841433}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc          type_text
185487  306       3    176.0          62          59  1772168099          Jump Shot
185488  307       3    160.0          62          59  1772168115          Jump Shot
185489  308       3    158.0          62          59  1772168117  Defensive Rebound
raw tape +-3s of fill:
                 ts  yes_price  size    tby
5381886  1772168144       0.08   5.0  False
```

```
{"typ": "total", "market_id": 1367244, "slug": "", "line": 214.5, "yes_team": NaN, "side": "YES", "p_model": 0.9761223154126254, "limit": 0.9661223154126254, "sig_ts": 1770864932, "fill_ts": 1770864939, "fill_px": 0.8500000238418579, "print_size": 1.917646050453186, "shares": 0.958823025226593, "yes_final": 1.0, "pnl": 0.14015593350138805}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc                   type_text
150734  172       2    328.0          40          61  1770864902         Free Throw - 2 of 2
150735  173       2    315.0          40          64  1770864917            Pullup Jump Shot
150736  174       2    290.0          40          64  1770864929  Driving Floating Jump Shot
raw tape +-3s of fill:
                 ts  yes_price      size   tby
4293594  1770864939       0.85  1.917646  True
```

```
{"typ": "total", "market_id": 1452210, "slug": "", "line": 222.5, "yes_team": NaN, "side": "YES", "p_model": 0.9977641085225936, "limit": 0.9877641085225936, "sig_ts": 1772246491, "fill_ts": 1772246503, "fill_px": 0.9700000286102295, "print_size": 5.0, "shares": 2.5, "yes_final": 1.0, "pnl": 0.07281743048224598}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc            type_text
186890  272       3    281.0          74          94  1772246450        Shooting Foul
186891  273       3    281.0          74          95  1772246476  Free Throw - 1 of 2
186892  274       3    281.0          74          95  1772246478         Substitution
raw tape +-3s of fill:
                 ts  yes_price  size   tby
5442084  1772246503       0.97   5.0  True
```


## C2_LOCK_ALL

cfg: `{'types': ('moneyline', 'spread', 'total', '1h_moneyline', '1h_spread', '1h_total'), 'p_min': 0.95, 'edge': 0.02, 'd': 15, 'ttl': 20, 'max_fills': 1, 'cap': 50.0, 'pre_only': True}`

### Base (fills before the game's last ESPN play)
| n | games | trades_per_day | pnl | pnl_per_day | cost_per_day | c_per_share | win_rate | sharpe200 | sharpe252 | sharpe365 | t_game | worst_game | best_game | pnl_ex_top10 | avg_px |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1208.000 | 347.000 | 22.792 | 680.097 | 12.832 | 260.391 | 4.514 | 0.962 | 7.169 | 8.047 | 9.685 | 4.261 | -67.535 | 30.131 | 507.705 | 0.916 |

### Stress
| label | n | trades_per_day | pnl | pnl_per_day | c_per_share | win_rate | sharpe200 | t_game | worst_game | pnl_ex_top10 |
|---|---|---|---|---|---|---|---|---|---|---|
| base d=15 | 1208 | 22.792 | 680.097 | 12.832 | 4.514 | 0.962 | 7.169 | 4.261 | -67.535 | 507.705 |
| d=5 | 1530 | 28.868 | 1335.781 | 25.203 | 6.797 | 0.965 | 10.506 | 5.334 | -57.214 | 936.651 |
| d=30 | 994 | 18.755 | 447.333 | 8.440 | 3.560 | 0.959 | 5.390 | 2.960 | -54.273 | 305.271 |
| d=60 | 843 | 15.906 | 364.346 | 6.874 | 3.219 | 0.953 | 4.887 | 2.620 | -50.120 | 219.627 |
| fee flat 0.05 | 1208 | 22.792 | 657.974 | 12.415 | 4.367 | 0.962 | 6.963 | 4.131 | -67.739 | 488.363 |
| fee flat 0.03 | 1208 | 22.792 | 680.097 | 12.832 | 4.514 | 0.962 | 7.169 | 4.261 | -67.535 | 507.705 |
| slip +1c | 1208 | 22.792 | 531.624 | 10.031 | 3.542 | 0.962 | 5.758 | 3.385 | -68.434 | 372.936 |
| slip +2c | 1208 | 22.792 | 384.427 | 7.253 | 2.572 | 0.962 | 4.269 | 2.484 | -69.319 | 239.254 |
| cap $10 | 1208 | 22.792 | 316.767 | 5.977 | 4.564 | 0.962 | 8.164 | 4.809 | -30.397 | 241.588 |
| cap $200 | 1208 | 22.792 | 697.459 | 13.160 | 3.050 | 0.962 | 3.147 | 1.770 | -201.223 | 421.051 |
| ttl 10 | 999 | 18.849 | 529.639 | 9.993 | 4.281 | 0.962 | 6.484 | 3.933 | -50.638 | 391.864 |
| ttl 60 | 1340 | 25.283 | 688.722 | 12.995 | 3.921 | 0.960 | 7.227 | 3.932 | -63.400 | 507.699 |
| max_fills 3 | 2112 | 39.849 | 972.845 | 18.356 | 3.555 | 0.957 | 5.951 | 3.432 | -107.610 | 723.792 |
| incl. post-buzzer fills | 1244 | 23.472 | 699.567 | 13.199 | 4.547 | 0.963 | 7.394 | 4.403 | -67.535 | 527.175 |

### By market type
| typ | n | games | pnl | c_per_share | win | avg_px |
|---|---|---|---|---|---|---|
| 1h_moneyline | 5 | 5 | 1.865 | 7.466 | 1.000 | 0.922 |
| 1h_spread | 26 | 18 | 21.431 | 6.140 | 1.000 | 0.948 |
| 1h_total | 22 | 18 | 20.836 | 6.327 | 1.000 | 0.942 |
| moneyline | 167 | 165 | 38.370 | 0.969 | 0.952 | 0.922 |
| spread | 443 | 224 | 341.349 | 7.640 | 0.973 | 0.914 |
| total | 545 | 197 | 256.246 | 4.316 | 0.952 | 0.923 |

### By month
| month | n | pnl | c_per_share | win |
|---|---|---|---|---|
| 2026-01 | 625 | 358.857 | 4.113 | 0.957 |
| 2026-02 | 583 | 321.240 | 5.064 | 0.967 |

### Post-buzzer split
| set | n | pnl | c_per_share | win | avg_px |
|---|---|---|---|---|---|
| fills before game end | 1208 | 680.097 | 4.514 | 0.962 | 0.916 |
| fills at/after game end (post-buzzer) | 36 | 19.470 | 6.128 | 1.000 | 0.937 |
| all | 1244 | 699.567 | 4.547 | 0.963 | 0.916 |

signal timing: {'n_signals': 865517, 'n_sig_before_end': 848247, 'n_sig_after_end': 17270}

### Placebos
| strategy | n | c_per_share | sharpe200 | note |
|---|---|---|---|---|
| model strategy | 1208.000 | 4.514 | 7.169 |  |
| placebo: random side, same signals/limits (30 draws, mean) | 3259.767 | -0.675 |  | sd 0.64c |
| placebo: buy market favourite (last print >= 0.85) at same times, any price<=0.999 | 2809.000 | 1.561 | 6.081 | win 0.977, avg_px 0.960 |
| placebo: buy market favourite (last print >= 0.95) at same times, any price<=0.999 | 2597.000 | 0.548 | 1.976 | win 0.982, avg_px 0.970 |

Price-matched (fill price bucket) model vs favourite-placebo:
| pb | n_model | c_per_share_model | win_model | n_fav | c_per_share_fav | win_fav |
|---|---|---|---|---|---|---|
| (0.0, 0.85] | 79.000 | 19.472 | 0.937 | 19 | 8.449 | 0.579 |
| (0.85, 0.9] | 186.000 | 4.398 | 0.952 | 131 | 2.749 | 0.962 |
| (0.9, 0.95] | 657.000 | 3.573 | 0.959 | 633 | 3.254 | 0.964 |
| (0.95, 0.97] | 151.000 | 2.669 | 0.980 | 330 | 2.430 | 0.976 |
| (0.97, 0.985] | 135.000 | 1.697 | 0.985 | 895 | 0.947 | 0.984 |
| (0.985, 1.0] |  |  |  | 801 | 0.110 | 0.993 |

### PREREG pass bar
| check | passed |
|---|---|
| Sharpe200 >= 5 | True |
| game-clustered t >= 3 | True |
| mean >= +0.5c/share net | True |
| positive with +1c slip | True |
| positive without top 10 games | True |
| positive at d=30s | True |
| beats random-side placebo | True |
| beats favourite placebo (c/share) | True |

### Compounding at frozen f=0.25
| B0 | f | geo_growth_pct_per_day | arith_growth_pct_per_day | max_dd_pct | final_equity | n_trades | mean_stake | frac_capacity_bound |
|---|---|---|---|---|---|---|---|---|
| 100.000 | 0.250 | 5.392 | 6.402 | -41.725 | 1617.479 | 1091.000 | 39.988 | 0.827 |
| 1000.000 | 0.250 | 2.169 | 2.674 | -40.373 | 3117.976 | 1118.000 | 75.587 | 0.929 |
| 10000.000 | 0.250 | -0.119 | 0.134 | -31.609 | 9388.388 | 1119.000 | 141.721 | 0.987 |

Capacity curve:
| B0 | geo_growth_pct_per_day | pnl_per_day | mean_stake | frac_stake_limited_by_book |
|---|---|---|---|---|
| 100.000 | 5.392 | 28.632 | 39.988 | 0.827 |
| 300.000 | 3.757 | 34.319 | 53.008 | 0.890 |
| 1000.000 | 2.169 | 39.962 | 75.587 | 0.929 |
| 3000.000 | 0.836 | 31.390 | 103.231 | 0.958 |
| 10000.000 | -0.119 | -11.540 | 141.721 | 0.987 |
| 30000.000 | -0.575 | -149.084 | 171.948 | 0.996 |
| 100000.000 | -0.275 | -256.633 | 184.239 | 1.000 |

### Hand-checks (3 per market type)

```
{"typ": "1h_moneyline", "market_id": 1413067, "slug": "", "line": NaN, "yes_team": "nyk", "side": "NO", "p_model": 1.0, "limit": 0.98, "sig_ts": 1771812456, "fill_ts": 1771812458, "fill_px": 0.9700000286102295, "print_size": 15.0, "shares": 7.5, "yes_final": 0.0, "pnl": 0.21845229144673795}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc            type_text
170127  241       2      0.2          53          52  1771812432  Free Throw - 3 of 3
170128  242       2      0.0          53          52  1771812441           End Period
170129  243       3    720.0          53          52  1771813359         Substitution
raw tape +-3s of fill:
                 ts  yes_price   size    tby
5214204  1771812458       0.03  15.00  False
5214205  1771812458       0.01   5.00  False
5214206  1771812458       0.02   8.94  False
5214207  1771812458       0.01   5.00  False
5214208  1771812458       0.01   8.64  False
5214209  1771812458       0.05   5.00  False
5214210  1771812458       0.02   5.00  False
5214211  1771812458       0.01   5.00  False
5214212  1771812458       0.03   5.67  False
5214213  1771812458       0.02   5.00  False
5214214  1771812458       0.04  11.57  False
5214215  1771812458       0.01  10.17  False
```

```
{"typ": "1h_moneyline", "market_id": 1358477, "slug": "", "line": NaN, "yes_team": "cle", "side": "NO", "p_model": 1.0, "limit": 0.98, "sig_ts": 1770692960, "fill_ts": 1770692963, "fill_px": 0.9399999976158142, "print_size": 7.369999885559082, "shares": 3.684999942779541, "yes_final": 0.0, "pnl": 0.2148649855907367}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc          type_text
142103  239       2      0.9          59          54  1770692937  Defensive Rebound
142104  240       2      0.0          59          54  1770692945         End Period
142105  241       3    720.0          59          54  1770693857       Substitution
raw tape +-3s of fill:
                 ts  yes_price   size    tby
4166013  1770692963       0.06   7.37  False
4166014  1770692963       0.01   5.00  False
4166015  1770692963       0.06   7.37  False
4166016  1770692963       0.06   5.63  False
4166017  1770692963       0.03  25.00  False
4166018  1770692963       0.02  25.00  False
4166019  1770692963       0.02   5.00  False
```

```
{"typ": "1h_moneyline", "market_id": 1462553, "slug": "", "line": NaN, "yes_team": "hou", "side": "YES", "p_model": 1.0, "limit": 0.98, "sig_ts": 1772315126, "fill_ts": 1772315127, "fill_px": 0.8199999928474426, "print_size": 10.449999809265137, "shares": 5.224999904632568, "yes_final": 1.0, "pnl": 0.9173637196388342}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc          type_text
188849  235       2      0.1          51          52  1772315096  Offensive Rebound
188850  236       2      0.0          51          52  1772315111         End Period
188851  237       3    720.0          51          52  1772315999       Substitution
raw tape +-3s of fill:
                 ts  yes_price       size   tby
5470604  1772315125       0.82   6.097559  True
5470605  1772315127       0.82  10.450000  True
5470606  1772315129       0.99   5.000000  True
5470607  1772315129       0.97   5.970000  True
5470608  1772315129       0.91  10.000000  True
5470609  1772315129       0.99   5.000000  True
5470610  1772315129       0.99   6.110000  True
5470611  1772315129       0.98   5.000000  True
5470612  1772315129       0.98   5.000000  True
5470613  1772315129       0.99   8.000000  True
5470614  1772315129       0.99   5.000000  True
```

```
{"typ": "1h_spread", "market_id": 1415198, "slug": "", "line": -0.5, "yes_team": "lac", "side": "NO", "p_model": 1.0, "limit": 0.98, "sig_ts": 1771816134, "fill_ts": 1771816140, "fill_px": 0.949999988079071, "print_size": 3.940000057220459, "shares": 1.9700000286102295, "yes_final": 0.0, "pnl": 0.0956927743679605}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc          type_text
171043  237       2      0.1          53          57  1771816115  Offensive Rebound
171044  238       2      0.0          53          57  1771816119         End Period
171045  239       3    720.0          53          57  1771817117     Technical Foul
raw tape +-3s of fill:
                 ts  yes_price   size    tby
5274590  1771816140       0.05   3.94  False
5274591  1771816140       0.04  11.47  False
5274592  1771816140       0.03  14.59  False
5274593  1771816142       0.03   0.41  False
5274594  1771816142       0.01   5.00  False
5274595  1771816142       0.02   5.00  False
5274596  1771816142       0.01   7.75  False
5274597  1771816142       0.01  11.16  False
5274598  1771816142       0.03   5.38  False
5274599  1771816142       0.01   5.00  False
5274600  1771816142       0.02   9.53  False
5274601  1771816142       0.02   5.00  False
5274602  1771816142       0.01   5.00  False
```

```
{"typ": "1h_spread", "market_id": 1401266, "slug": "", "line": -3.5, "yes_team": "lal", "side": "YES", "p_model": 1.0, "limit": 0.98, "sig_ts": 1771647549, "fill_ts": 1771647552, "fill_px": 0.949999988079071, "print_size": 0.9200000166893005, "shares": 0.46000000834465027, "yes_final": 1.0, "pnl": 0.02234450577081377}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc          type_text
162245  216       2      2.1          72          65  1771647529  Defensive Rebound
162246  217       2      0.0          72          65  1771647534         End Period
162247  218       3    720.0          72          65  1771648450       Substitution
raw tape +-3s of fill:
                 ts  yes_price  size   tby
4967033  1771647552       0.95  0.92  True
```

```
{"typ": "1h_spread", "market_id": 1414125, "slug": "", "line": -1.5, "yes_team": "lac", "side": "NO", "p_model": 1.0, "limit": 0.98, "sig_ts": 1771816134, "fill_ts": 1771816140, "fill_px": 0.9599999785423279, "print_size": 5.420000076293945, "shares": 2.7100000381469727, "yes_final": 0.0, "pnl": 0.10527813794437324}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc          type_text
171043  237       2      0.1          53          57  1771816115  Offensive Rebound
171044  238       2      0.0          53          57  1771816119         End Period
171045  239       3    720.0          53          57  1771817117     Technical Foul
raw tape +-3s of fill:
                 ts  yes_price   size    tby
5217863  1771816140       0.04   5.42  False
5217864  1771816140       0.05   5.00  False
5217865  1771816140       0.04   6.29  False
5217866  1771816142       0.01   5.00  False
5217867  1771816142       0.02   3.43  False
5217868  1771816142       0.03  15.00  False
5217869  1771816142       0.01   5.09  False
5217870  1771816142       0.01   5.09  False
5217871  1771816142       0.02   5.39  False
5217872  1771816142       0.02   1.57  False
5217873  1771816142       0.01   5.00  False
5217874  1771816142       0.03   6.57  False
5217875  1771816142       0.02   5.00  False
5217876  1771816142       0.01   5.00  False
5217877  1771816142       0.01  12.49  False
```

```
{"typ": "1h_total", "market_id": 1389810, "slug": "", "line": 104.5, "yes_team": NaN, "side": "YES", "p_model": 1.0, "limit": 0.98, "sig_ts": 1771549509, "fill_ts": 1771549522, "fill_px": 0.9700000286102295, "print_size": 15.0, "shares": 7.5, "yes_final": 1.0, "pnl": 0.21845229144673795}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc                         type_text
154047  203       2      9.2          49          53  1771549479                Driving Layup Shot
154048  204       2      0.3          52          53  1771549494                         Jump Shot
154049  205       2      0.0          52          53  1771549512  Ref-Initiated Review (Supported)
raw tape +-3s of fill:
                 ts  yes_price   size   tby
4740701  1771549522       0.97  15.00  True
4740702  1771549522       0.98   5.00  True
4740703  1771549522       0.96   5.31  True
4740704  1771549522       0.99  20.33  True
4740705  1771549522       0.99  35.00  True
4740706  1771549522       0.96  15.00  True
4740707  1771549522       0.99   5.00  True
4740708  1771549522       0.99   6.21  True
4740709  1771549522       0.95   8.26  True
4740710  1771549522       0.86   8.27  True
4740711  1771549522       0.99   1.41  True
4740712  1771549522       0.99  28.59  True
4740713  1771549522       0.94   6.35  True
4740714  1771549522       0.98  12.49  True
4740715  1771549522       0.99   5.00  True
4740716  1771549522       0.99  14.67  True
4740717  1771549522       0.99   9.43  True
4740718  1771549522       0.98   5.00  True
```

```
{"typ": "1h_total", "market_id": 1326574, "slug": "", "line": 114.5, "yes_team": NaN, "side": "NO", "p_model": 1.0, "limit": 0.98, "sig_ts": 1770177843, "fill_ts": 1770177854, "fill_px": 0.9700000286102295, "print_size": 52.59000015258789, "shares": 26.295000076293945, "yes_final": 0.0, "pnl": 0.7658937360344749}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc          type_text
121492  225       2      0.2          55          58  1770177820  Offensive Rebound
121493  226       2      0.0          55          58  1770177828         End Period
121494  227       3    720.0          55          58  1770178802       Substitution
raw tape +-3s of fill:
                 ts  yes_price     size    tby
3672352  1770177854       0.03  52.5900  False
3672353  1770177854       0.04   8.1700  False
3672354  1770177854       0.07   6.3800  False
3672355  1770177854       0.04  25.0000  False
3672356  1770177854       0.03  47.4100  False
3672357  1770177854       0.03  12.5808  False
```

```
{"typ": "1h_total", "market_id": 1102908, "slug": "", "line": 121.5, "yes_team": NaN, "side": "YES", "p_model": 1.0, "limit": 0.98, "sig_ts": 1767557352, "fill_ts": 1767557355, "fill_px": 0.8889999985694885, "print_size": 1747.5999755859375, "shares": 56.24296951293945, "yes_final": 1.0, "pnl": 6.07646970111001}
ESPN plays around the signal state:
       seq  period  clock_s  home_score  away_score          wc                         type_text
13106  244       2      3.6          56          63  1767557324               Free Throw - 2 of 2
13107  245       2      0.0          56          66  1767557337                  Pullup Jump Shot
13108  246       2      0.0          56          66  1767557349  Ref-Initiated Review (Supported)
raw tape +-3s of fill:
                ts  yes_price         size   tby
629874  1767557355      0.889  1747.599976  True
629875  1767557355      0.010   200.000000  True
629876  1767557355      0.035    25.000000  True
629877  1767557355      0.036    27.400000  True
```

```
{"typ": "moneyline", "market_id": 1136375, "slug": "", "line": NaN, "yes_team": "tor", "side": "YES", "p_model": 0.9519506921572517, "limit": 0.9319506921572517, "sig_ts": 1768438901, "fill_ts": 1768438902, "fill_px": 0.8700000047683716, "print_size": 11.0, "shares": 5.5, "yes_final": 1.0, "pnl": 0.6963384738191962}
ESPN plays around the signal state:
       seq  period  clock_s  home_score  away_score          wc            type_text
49399  191       2    265.0          38          60  1768438864  Free Throw - 1 of 2
49400  192       2    265.0          38          61  1768438886  Free Throw - 2 of 2
49401  193       2    258.0          38          61  1768438897        Personal Foul
raw tape +-3s of fill:
                 ts  yes_price         size    tby
1016887  1768438900       0.84  2051.919922   True
1016888  1768438900       0.87     5.000000   True
1016889  1768438900       0.87     5.000000   True
1016890  1768438902       0.85     2.000000  False
1016891  1768438902       0.87    11.000000   True
1016892  1768438902       0.87    11.000000   True
1016893  1768438902       0.86    50.000000  False
1016894  1768438902       0.84    25.000000   True
1016895  1768438902       0.86     5.000000  False
1016896  1768438902       0.84    56.000000  False
1016897  1768438902       0.85  2203.000000  False
1016898  1768438902       0.86   142.857147  False
1016899  1768438902       0.87    40.000000   True
1016900  1768438902       0.85  2000.000000  False
1016901  1768438902       0.87     7.000000   True
1016902  1768438902       0.84   274.809998  False
1016903  1768438902       0.86    10.000000   True
1016904  1768438904       0.85    75.000000   True
```

```
{"typ": "moneyline", "market_id": 1143463, "slug": "", "line": NaN, "yes_team": "mil", "side": "NO", "p_model": 0.9565855453749122, "limit": 0.9365855453749122, "sig_ts": 1768530630, "fill_ts": 1768530648, "fill_px": 0.9300000071525574, "print_size": 1.0752569437026978, "shares": 0.5376284718513489, "yes_final": 0.0, "pnl": 0.0365840009199854}
ESPN plays around the signal state:
       seq  period  clock_s  home_score  away_score          wc          type_text
54844  255       3    645.0          69          53  1768530603  Defensive Rebound
54845  256       3    633.0          72          53  1768530615          Jump Shot
54846  257       3    613.0          72          56  1768530634          Jump Shot
raw tape +-3s of fill:
                 ts  yes_price       size    tby
1171405  1768530646       0.08  10.000000   True
1171406  1768530646       0.08  10.000000   True
1171407  1768530648       0.07   1.075257  False
1171408  1768530650       0.07   1.075257  False
```

```
{"typ": "moneyline", "market_id": 1372864, "slug": "", "line": NaN, "yes_team": "atl", "side": "YES", "p_model": 0.9826921676114161, "limit": 0.9626921676114161, "sig_ts": 1771554083, "fill_ts": 1771554094, "fill_px": 0.9599999785423279, "print_size": 25.0, "shares": 12.5, "yes_final": 1.0, "pnl": 0.48560026043560356}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc           type_text
155233  480       4    314.0          94         106  1771554067   Offensive Rebound
155234  481       4    312.0          94         108  1771554068   Putback Dunk Shot
155235  482       4    304.0          94         108  1771554076  Driving Layup Shot
raw tape +-3s of fill:
                 ts  yes_price        size    tby
4355727  1771554094       0.96   25.000000   True
4355728  1771554094       0.96   51.419998  False
4355729  1771554096       0.96  250.000000  False
4355730  1771554096       0.96   25.000000  False
```

```
{"typ": "spread", "market_id": 1324517, "slug": "", "line": -1.5, "yes_team": "gsw", "side": "NO", "p_model": 0.9955072744006055, "limit": 0.9755072744006055, "sig_ts": 1770181461, "fill_ts": 1770181468, "fill_px": 0.9700000286102295, "print_size": 0.8700000047683716, "shares": 0.4350000023841858, "yes_final": 0.0, "pnl": 0.012670232973354914}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc           type_text
121663  396       4    380.0          82          98  1770181432           Jump Shot
121664  397       4    366.0          82          98  1770181446  Lost Ball Turnover
121665  398       4    358.0          82         100  1770181455  Cutting Layup Shot
raw tape +-3s of fill:
                 ts  yes_price     size    tby
3544722  1770181468       0.03   0.8700  False
3544723  1770181468       0.01  15.0000  False
3544724  1770181468       0.01  20.0000  False
3544725  1770181468       0.01  65.1576  False
```

```
{"typ": "spread", "market_id": 1262136, "slug": "", "line": -12.5, "yes_team": "det", "side": "YES", "p_model": 0.9903063213818079, "limit": 0.9703063213818078, "sig_ts": 1769380425, "fill_ts": 1769380442, "fill_px": 0.949999988079071, "print_size": 94.7300033569336, "shares": 47.3650016784668, "yes_final": 1.0, "pnl": 2.3007555090002287}
ESPN plays around the signal state:
       seq  period  clock_s  home_score  away_score          wc           type_text
87265  467       4    198.0         134         112  1769380391  Layup Shot Putback
87266  468       4    185.0         134         112  1769380410         Kicked Ball
87267  469       4    185.0         134         112  1769380415        Substitution
raw tape +-3s of fill:
                 ts  yes_price       size   tby
2541545  1769380442       0.95  94.730003  True
2541546  1769380442       0.99  10.107500  True
```

```
{"typ": "spread", "market_id": 1268210, "slug": "", "line": -5.5, "yes_team": "min", "side": "NO", "p_model": 0.9503591232132922, "limit": 0.9303591232132922, "sig_ts": 1769386260, "fill_ts": 1769386268, "fill_px": 0.9200000166893005, "print_size": 5.0, "shares": 2.5, "yes_final": 0.0, "pnl": 0.19447995931841433}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc           type_text
191328  326       3    131.0          61          78  1769386217        Substitution
191329  327       3    114.0          61          78  1769386245  Driving Layup Shot
191330  328       3    113.0          61          78  1769386246   Offensive Rebound
raw tape +-3s of fill:
                 ts  yes_price  size    tby
2626267  1769386268       0.08   5.0  False
```

```
{"typ": "total", "market_id": 1132883, "slug": "", "line": 220.5, "yes_team": NaN, "side": "NO", "p_model": 0.9757464473141191, "limit": 0.9557464473141191, "sig_ts": 1767850126, "fill_ts": 1767850127, "fill_px": 0.949999988079071, "print_size": 20.0, "shares": 10.0, "yes_final": 0.0, "pnl": 0.4857501166407019}
ESPN plays around the signal state:
       seq  period  clock_s  home_score  away_score          wc                      type_text
29265  513       4     31.9         103          97  1767850082                  Shooting Foul
29266  514       4     31.9         103          97  1767850111                   Full Timeout
29267  515       4     31.9         103          97  1767850112  Coach's Challenge (Supported)
raw tape +-3s of fill:
                ts  yes_price  size    tby
997568  1767850127       0.05  20.0  False
```

```
{"typ": "total", "market_id": 1297357, "slug": "", "line": 230.5, "yes_team": NaN, "side": "YES", "p_model": 0.9584886784734578, "limit": 0.9384886784734577, "sig_ts": 1769823869, "fill_ts": 1769823888, "fill_px": 0.8899999856948853, "print_size": 60.0, "shares": 30.0, "yes_final": 1.0, "pnl": 3.211890421807766}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc          type_text
104323  338       3     82.0          77         107  1769823840          Jump Shot
104324  339       3     68.0          77         107  1769823854   Pullup Jump Shot
104325  340       3     66.0          77         107  1769823856  Defensive Rebound
raw tape +-3s of fill:
                 ts  yes_price  size   tby
3062916  1769823888       0.89  60.0  True
```

```
{"typ": "total", "market_id": 1202380, "slug": "", "line": 233.5, "yes_team": NaN, "side": "YES", "p_model": 0.9670048779538813, "limit": 0.9470048779538813, "sig_ts": 1768705928, "fill_ts": 1768705938, "fill_px": 0.9200000166893005, "print_size": 100.0, "shares": 50.0, "yes_final": 1.0, "pnl": 3.8895991863682866}
ESPN plays around the signal state:
       seq  period  clock_s  home_score  away_score          wc            type_text
63133  322       3    168.0          98          84  1768705894         Substitution
63134  323       3    168.0          99          84  1768705913  Free Throw - 2 of 2
63135  324       3    161.0          99          84  1768705925       Offensive Foul
raw tape +-3s of fill:
                 ts  yes_price   size   tby
1844086  1768705938       0.92  100.0  True
```


## C3_EXACT

cfg: `{'types': ('moneyline', 'spread', 'total', '1h_moneyline', '1h_spread', '1h_total'), 'p_min': 0.99, 'edge': 0.005, 'exact_only': True, 'd': 15, 'ttl': 20, 'max_fills': 1, 'cap': 50.0, 'pre_only': True}`

### Base (fills before the game's last ESPN play)
| n | games | trades_per_day | pnl | pnl_per_day | cost_per_day | c_per_share | win_rate | sharpe200 | sharpe252 | sharpe365 | t_game | worst_game | best_game | pnl_ex_top10 | avg_px |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 345.000 | 161.000 | 6.509 | 101.393 | 1.913 | 72.235 | 2.578 | 1.000 | 9.126 | 10.244 | 12.329 | 5.080 | 0.001 | 15.668 | 46.778 | 0.973 |

### Stress
| label | n | trades_per_day | pnl | pnl_per_day | c_per_share | win_rate | sharpe200 | t_game | worst_game | pnl_ex_top10 |
|---|---|---|---|---|---|---|---|---|---|---|
| base d=15 | 345 | 6.509 | 101.393 | 1.913 | 2.578 | 1.000 | 9.126 | 5.080 | 0.001 | 46.778 |
| d=5 | 921 | 17.377 | 581.584 | 10.973 | 5.209 | 1.000 | 5.867 | 2.956 | 0.000 | 212.981 |
| d=30 | 53 | 1.000 | 22.048 | 0.416 | 2.709 | 1.000 | 5.336 | 3.158 | 0.010 | 3.531 |
| d=60 | 15 | 0.283 | 5.910 | 0.112 | 2.872 | 1.000 | 3.407 | 1.889 | 0.024 | 0.091 |
| fee flat 0.05 | 345 | 6.509 | 99.488 | 1.877 | 2.530 | 1.000 | 9.109 | 5.068 | 0.001 | 45.848 |
| fee flat 0.03 | 345 | 6.509 | 101.393 | 1.913 | 2.578 | 1.000 | 9.126 | 5.080 | 0.001 | 46.778 |
| slip +1c | 345 | 6.509 | 65.254 | 1.231 | 1.662 | 1.000 | 7.057 | 3.712 | 0.000 | 18.904 |
| slip +2c | 345 | 6.509 | 50.378 | 0.951 | 1.285 | 1.000 | 6.336 | 3.293 | 0.000 | 11.080 |
| cap $10 | 345 | 6.509 | 52.003 | 0.981 | 2.280 | 1.000 | 8.512 | 4.971 | 0.001 | 31.638 |
| cap $200 | 345 | 6.509 | 135.347 | 2.554 | 2.839 | 1.000 | 7.303 | 3.839 | 0.001 | 50.056 |
| ttl 10 | 310 | 5.849 | 84.322 | 1.591 | 2.483 | 1.000 | 8.254 | 4.479 | 0.001 | 36.380 |
| ttl 60 | 357 | 6.736 | 105.513 | 1.991 | 2.597 | 1.000 | 9.484 | 5.237 | 0.001 | 50.464 |
| max_fills 3 | 363 | 6.849 | 115.014 | 2.170 | 2.709 | 1.000 | 7.838 | 4.301 | 0.001 | 48.383 |
| incl. post-buzzer fills | 617 | 11.642 | 151.942 | 2.867 | 2.100 | 1.000 | 11.361 | 6.826 | 0.001 | 90.397 |

### By market type
| typ | n | games | pnl | c_per_share | win | avg_px |
|---|---|---|---|---|---|---|
| 1h_moneyline | 22 | 22 | 3.089 | 2.337 | 1.000 | 0.972 |
| 1h_spread | 112 | 71 | 28.949 | 2.968 | 1.000 | 0.978 |
| 1h_total | 144 | 88 | 36.420 | 2.126 | 1.000 | 0.981 |
| total | 67 | 38 | 32.935 | 2.962 | 1.000 | 0.967 |

### By month
| month | n | pnl | c_per_share | win |
|---|---|---|---|---|
| 2026-01 | 202 | 65.008 | 2.669 | 1.000 |
| 2026-02 | 143 | 36.385 | 2.431 | 1.000 |

### Post-buzzer split
| set | n | pnl | c_per_share | win | avg_px |
|---|---|---|---|---|---|
| fills before game end | 345 | 101.393 | 2.578 | 1.000 | 0.973 |
| fills at/after game end (post-buzzer) | 272 | 50.550 | 1.530 | 1.000 | 0.984 |
| all | 617 | 151.942 | 2.100 | 1.000 | 0.978 |

signal timing: {'n_signals': 556247, 'n_sig_before_end': 543069, 'n_sig_after_end': 13178}

### Placebos
| strategy | n | c_per_share | sharpe200 | note |
|---|---|---|---|---|
| model strategy | 345.000 | 2.578 | 9.126 |  |
| placebo: random side, same signals/limits (30 draws, mean) | 1141.100 | -0.220 |  | sd 0.05c |
| placebo: buy market favourite (last print >= 0.85) at same times, any price<=0.999 | 248.000 | 1.667 | 7.282 | win 0.980, avg_px 0.953 |
| placebo: buy market favourite (last print >= 0.99) at same times, any price<=0.999 | 112.000 | 1.118 | 4.602 | win 0.991, avg_px 0.936 |

Price-matched (fill price bucket) model vs favourite-placebo:
| pb | n_model | c_per_share_model | win_model | n_fav | c_per_share_fav | win_fav |
|---|---|---|---|---|---|---|
| (0.0, 0.85] | 4 | 35.517 | 1.000 | 5 | -1.030 | 0.000 |
| (0.85, 0.9] | 7 | 9.975 | 1.000 | 4 | 9.767 | 1.000 |
| (0.9, 0.95] | 23 | 5.713 | 1.000 | 9 | 7.548 | 1.000 |
| (0.95, 0.97] | 15 | 3.885 | 1.000 | 6 | 3.885 | 1.000 |
| (0.97, 0.985] | 88 | 2.184 | 1.000 | 37 | 2.255 | 1.000 |
| (0.985, 1.0] | 208 | 0.970 | 1.000 | 187 | 0.797 | 1.000 |

### PREREG pass bar
| check | passed |
|---|---|
| Sharpe200 >= 5 | True |
| game-clustered t >= 3 | True |
| mean >= +0.5c/share net | True |
| positive with +1c slip | True |
| positive without top 10 games | True |
| positive at d=30s | True |
| beats random-side placebo | True |
| beats favourite placebo (c/share) | True |

### Compounding at frozen f=0.25
| B0 | f | geo_growth_pct_per_day | arith_growth_pct_per_day | max_dd_pct | final_equity | n_trades | mean_stake | frac_capacity_bound |
|---|---|---|---|---|---|---|---|---|
| 100.000 | 0.250 | 1.916 | 1.942 | 0.000 | 273.460 | 280.000 | 30.285 | 0.446 |
| 1000.000 | 0.250 | 0.991 | 1.017 | 0.000 | 1686.789 | 333.000 | 65.145 | 0.937 |
| 10000.000 | 0.250 | 0.290 | 0.294 | 0.000 | 11660.586 | 334.000 | 113.965 | 0.997 |

Capacity curve:
| B0 | geo_growth_pct_per_day | pnl_per_day | mean_stake | frac_stake_limited_by_book |
|---|---|---|---|---|
| 100.000 | 1.916 | 3.273 | 30.285 | 0.446 |
| 300.000 | 1.520 | 6.932 | 47.981 | 0.835 |
| 1000.000 | 0.991 | 12.958 | 65.145 | 0.937 |
| 3000.000 | 0.607 | 21.408 | 91.782 | 0.973 |
| 10000.000 | 0.290 | 31.332 | 113.965 | 0.997 |
| 30000.000 | 0.104 | 32.095 | 115.587 | 1.000 |
| 100000.000 | 0.032 | 32.095 | 115.587 | 1.000 |

### Hand-checks (3 per market type)

```
{"typ": "1h_moneyline", "market_id": 1433167, "slug": "", "line": NaN, "yes_team": "okc", "side": "NO", "p_model": 1.0, "limit": 0.995, "sig_ts": 1772069934, "fill_ts": 1772069936, "fill_px": 0.9900000095367432, "print_size": 9.0, "shares": 4.5, "yes_final": 0.0, "pnl": 0.043663458302034996}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc          type_text
178304  227       2      0.1          58          52  1772069913  Offensive Rebound
178305  228       2      0.0          58          52  1772069919         End Period
178306  229       3    720.0          58          52  1772070752       Substitution
raw tape +-3s of fill:
                 ts  yes_price  size    tby
5374144  1772069936       0.01   9.0  False
```

```
{"typ": "1h_moneyline", "market_id": 1423833, "slug": "", "line": NaN, "yes_team": "bos", "side": "YES", "p_model": 1.0, "limit": 0.995, "sig_ts": 1771988579, "fill_ts": 1771988584, "fill_px": 0.9900000095367432, "print_size": 5.059999942779541, "shares": 2.5299999713897705, "yes_final": 1.0, "pnl": 0.024548566278872662}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc          type_text
176884  217       2      0.5          46          50  1771988558  Defensive Rebound
176885  218       2      0.0          46          50  1771988564         End Period
176886  219       3    720.0          46          50  1771989160       Substitution
raw tape +-3s of fill:
                 ts  yes_price       size   tby
5340943  1771988584       0.99   5.060000  True
5340944  1771988584       0.99  51.299999  True
5340945  1771988584       0.98   5.000000  True
5340946  1771988584       0.99   7.160000  True
5340947  1771988584       0.95  15.000000  True
5340948  1771988584       0.99   5.450000  True
5340949  1771988584       0.99   5.000000  True
5340950  1771988584       0.99   5.000000  True
```

```
{"typ": "1h_moneyline", "market_id": 1141282, "slug": "", "line": NaN, "yes_team": "nyk", "side": "NO", "p_model": 1.0, "limit": 0.995, "sig_ts": 1768014190, "fill_ts": 1768014194, "fill_px": 0.9300000071525574, "print_size": 10.0600004196167, "shares": 5.03000020980835, "yes_final": 0.0, "pnl": 0.34227638962178175}
ESPN plays around the signal state:
       seq  period  clock_s  home_score  away_score          wc          type_text
33719  214       2      0.0          62          60  1768014169  Offensive Rebound
33720  215       2      0.0          62          60  1768014175         End Period
33721  216       3    720.0          62          60  1768015104       Substitution
raw tape +-3s of fill:
                 ts  yes_price   size    tby
1105197  1768014194       0.07  10.06  False
1105198  1768014194       0.01  10.84  False
1105199  1768014194       0.03   6.23  False
```

```
{"typ": "1h_spread", "market_id": 1423361, "slug": "", "line": -5.5, "yes_team": "phi", "side": "YES", "p_model": 1.0, "limit": 0.995, "sig_ts": 1771982079, "fill_ts": 1771982090, "fill_px": 0.8999999761581421, "print_size": 100.0, "shares": 50.0, "yes_final": 1.0, "pnl": 4.865001165308058}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc            type_text
173019  249       2      0.5          65          75  1771982052  Free Throw - 3 of 3
173020  250       2      0.0          65          75  1771982064           End Period
173021  251       3    720.0          65          75  1771982946         Substitution
raw tape +-3s of fill:
                 ts  yes_price     size   tby
5339712  1771982090       0.90   100.00  True
5339713  1771982090       0.97   300.00  True
5339714  1771982090       0.96     6.26  True
5339715  1771982090       0.33    31.00  True
5339716  1771982090       0.50     5.00  True
5339717  1771982090       0.99  1200.00  True
5339718  1771982090       0.89     5.13  True
```

```
{"typ": "1h_spread", "market_id": 1232671, "slug": "", "line": -5.5, "yes_team": "det", "side": "YES", "p_model": 1.0, "limit": 0.995, "sig_ts": 1769047684, "fill_ts": 1769047688, "fill_px": 0.9900000095367432, "print_size": 5.0, "shares": 2.5, "yes_final": 1.0, "pnl": 0.024257476834463887}
ESPN plays around the signal state:
       seq  period  clock_s  home_score  away_score          wc          type_text
74978  252       2      0.0          62          68  1769047667  Offensive Rebound
74979  253       2      0.0          62          68  1769047669         End Period
74980  254       3    720.0          62          68  1769048567       Substitution
raw tape +-3s of fill:
                 ts  yes_price  size   tby
2171701  1769047688       0.99   5.0  True
```

```
{"typ": "1h_spread", "market_id": 1324724, "slug": "", "line": -1.5, "yes_team": "ind", "side": "NO", "p_model": 1.0, "limit": 0.995, "sig_ts": 1770167041, "fill_ts": 1770167044, "fill_px": 0.9800000190734863, "print_size": 7.730000019073486, "shares": 3.865000009536743, "yes_final": 0.0, "pnl": 0.07502730850889691}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc          type_text
118153  211       2      0.1          56          56  1770167025  Defensive Rebound
118154  212       2      0.0          56          56  1770167026         End Period
118155  213       3    720.0          56          56  1770167905       Substitution
raw tape +-3s of fill:
                 ts  yes_price  size    tby
3546304  1770167044       0.02  7.73  False
```

```
{"typ": "1h_total", "market_id": 1328475, "slug": "", "line": 111.5, "yes_team": NaN, "side": "YES", "p_model": 1.0, "limit": 0.995, "sig_ts": 1770167685, "fill_ts": 1770167686, "fill_px": 0.9900000095367432, "print_size": 23.479999542236328, "shares": 11.739999771118164, "yes_final": 1.0, "pnl": 0.11391310899380408}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc           type_text
117674  245       2     66.0          61          50  1770167665   Offensive Rebound
117675  246       2     64.0          64          50  1770167670           Jump Shot
117676  247       2     47.5          64          50  1770167685  Bad Pass\nTurnover
raw tape +-3s of fill:
                 ts  yes_price   size   tby
3675429  1770167686       0.99  23.48  True
3675430  1770167686       0.99  30.00  True
3675431  1770167686       0.99  28.48  True
3675432  1770167686       0.99   6.52  True
```

```
{"typ": "1h_total", "market_id": 1316947, "slug": "", "line": 105.5, "yes_team": NaN, "side": "YES", "p_model": 1.0, "limit": 0.995, "sig_ts": 1770080510, "fill_ts": 1770080522, "fill_px": 0.9900000095367432, "print_size": 35.0, "shares": 17.5, "yes_final": 1.0, "pnl": 0.1698023378412472}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc            type_text
116184  209       2     72.0          54          57  1770080482     Pullup Jump Shot
116185  210       2     62.0          54          57  1770080495        Personal Foul
116186  211       2     62.0          55          57  1770080530  Free Throw - 1 of 2
raw tape +-3s of fill:
                 ts  yes_price  size   tby
3473999  1770080522       0.99  35.0  True
3474000  1770080522       0.99  35.0  True
3474001  1770080522       0.99  30.0  True
```

```
{"typ": "1h_total", "market_id": 1257118, "slug": "", "line": 126.5, "yes_team": NaN, "side": "NO", "p_model": 1.0, "limit": 0.995, "sig_ts": 1769312753, "fill_ts": 1769312754, "fill_px": 0.9900000095367432, "print_size": 17.829999923706055, "shares": 8.914999961853027, "yes_final": 0.0, "pnl": 0.0865021620215585}
ESPN plays around the signal state:
       seq  period  clock_s  home_score  away_score          wc          type_text
86521  277       2      0.0          52          73  1769312730  Offensive Rebound
86522  278       2      0.0          52          73  1769312738         End Period
86523  279       3    720.0          52          73  1769313573       Substitution
raw tape +-3s of fill:
                 ts  yes_price       size    tby
2441592  1769312754       0.01  17.830000  False
2441593  1769312754       0.01  28.860001  False
2441594  1769312756       0.01   6.140000  False
2441595  1769312756       0.02   8.480000  False
2441596  1769312756       0.01  25.000000  False
2441597  1769312756       0.02  25.000000  False
2441598  1769312756       0.01  30.000000  False
2441599  1769312756       0.03   5.380000  False
```

```
{"typ": "total", "market_id": 1415736, "slug": "", "line": 232.5, "yes_team": NaN, "side": "YES", "p_model": 1.0, "limit": 0.995, "sig_ts": 1771792503, "fill_ts": 1771792504, "fill_px": 0.9900000095367432, "print_size": 50.0, "shares": 25.0, "yes_final": 1.0, "pnl": 0.24257476834463887}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc            type_text
166568  480       4     18.7         119         113  1771792488         Substitution
166569  481       4     18.7         120         113  1771792488  Free Throw - 2 of 2
166570  482       4     13.1         120         113  1771792518            Jump Shot
raw tape +-3s of fill:
                 ts  yes_price  size   tby
5276200  1771792504       0.99  50.0  True
```

```
{"typ": "total", "market_id": 1210116, "slug": "", "line": 254.5, "yes_team": NaN, "side": "YES", "p_model": 1.0, "limit": 0.995, "sig_ts": 1768695630, "fill_ts": 1768695638, "fill_px": 0.9900000095367432, "print_size": 15.0, "shares": 7.5, "yes_final": 1.0, "pnl": 0.07277243050339166}
ESPN plays around the signal state:
       seq  period  clock_s  home_score  away_score          wc                       type_text
60293  478       4     61.0         133         120  1768695609               Defensive Rebound
60294  479       4     57.0         135         120  1768695615             Alley Oop Dunk Shot
60295  480       4     41.3         135         120  1768695636  Turnaround Fade Away Jump Shot
raw tape +-3s of fill:
                 ts  yes_price  size   tby
1928016  1768695638       0.99  15.0  True
1928017  1768695638       0.99  25.5  True
1928018  1768695638       0.99   5.0  True
1928019  1768695638       0.99   8.0  True
1928020  1768695638       0.99  27.0  True
1928021  1768695638       0.99  10.0  True
```

```
{"typ": "total", "market_id": 1358168, "slug": "", "line": 235.5, "yes_team": NaN, "side": "YES", "p_model": 1.0, "limit": 0.995, "sig_ts": 1770698149, "fill_ts": 1770698159, "fill_px": 0.9900000095367432, "print_size": 25.0, "shares": 12.5, "yes_final": 1.0, "pnl": 0.12128738417231943}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc            type_text
142355  491       4      0.9         117         118  1770698114  Free Throw - 1 of 2
142356  492       4      0.9         117         119  1770698134  Free Throw - 2 of 2
142357  493       4      0.9         117         119  1770698173         Full Timeout
raw tape +-3s of fill:
                 ts  yes_price   size   tby
4163935  1770698159       0.99  25.00  True
4163936  1770698159       0.98   5.63  True
```
