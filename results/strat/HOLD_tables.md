# HOLD tables (generated)

World: {'split': 'HOLD', 'n_markets': 36064, 'n_games': 831, 'n_days': 151, 'n_bad_sync_games': 1, 'n_unresolved': 0, 'n_fills': 13113808, 'fill_months': ['2026-03', '2026-04', '2026-05', '2026-06', '2026-09', '2026-10', '2026-11', '2026-12'], 'seasons': (2026, 2027), 'fee': 'market fee_rate (NaN->0)'}


## C1_LOCK_NONML

cfg: `{'types': ('total', 'spread', '1h_moneyline', '1h_spread', '1h_total'), 'p_min': 0.97, 'edge': 0.01, 'd': 15, 'ttl': 20, 'max_fills': 1, 'cap': 50.0, 'pre_only': True, 'market_fee': True}`

### Base (fills before the game's last ESPN play)
| n | games | trades_per_day | pnl | pnl_per_day | cost_per_day | c_per_share | win_rate | sharpe200 | sharpe252 | sharpe365 | t_game | worst_game | best_game | pnl_ex_top10 | avg_px |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 3130.000 | 643.000 | 20.728 | 1452.363 | 9.618 | 296.841 | 3.020 | 0.973 | 3.361 | 3.772 | 4.540 | 3.057 | -182.302 | 204.889 | 761.395 | 0.932 |

### Stress
| label | n | trades_per_day | pnl | pnl_per_day | c_per_share | win_rate | sharpe200 | t_game | worst_game | pnl_ex_top10 |
|---|---|---|---|---|---|---|---|---|---|---|
| base d=15 | 3130 | 20.728 | 1452.363 | 9.618 | 3.020 | 0.973 | 3.361 | 3.057 | -182.302 | 761.395 |
| d=5 | 3826 | 25.338 | 2251.013 | 14.907 | 4.130 | 0.977 | 3.501 | 3.076 | -182.415 | 1009.325 |
| d=30 | 2809 | 18.603 | 1128.169 | 7.471 | 2.656 | 0.971 | 3.504 | 2.932 | -150.297 | 616.740 |
| d=60 | 2370 | 15.695 | 734.217 | 4.862 | 2.014 | 0.969 | 2.426 | 2.165 | -172.190 | 409.827 |
| fee flat 0.05 | 3130 | 20.728 | 1404.461 | 9.301 | 2.920 | 0.973 | 3.260 | 2.960 | -182.302 | 716.128 |
| fee flat 0.03 | 3130 | 20.728 | 1452.737 | 9.621 | 3.020 | 0.973 | 3.366 | 3.060 | -181.727 | 760.681 |
| slip +1c | 3130 | 20.728 | 984.273 | 6.518 | 2.057 | 0.973 | 2.315 | 2.087 | -186.404 | 313.964 |
| slip +2c | 3130 | 20.728 | 531.587 | 3.520 | 1.116 | 0.973 | 1.263 | 1.132 | -190.403 | -119.784 |
| cap $10 | 3130 | 20.728 | 1003.906 | 6.648 | 5.180 | 0.973 | 4.210 | 3.706 | -42.054 | 439.124 |
| cap $200 | 3130 | 20.728 | 1586.791 | 10.509 | 1.796 | 0.973 | 1.584 | 1.456 | -570.029 | 683.889 |
| ttl 10 | 2373 | 15.715 | 787.861 | 5.218 | 2.191 | 0.973 | 2.156 | 1.974 | -183.386 | 316.793 |
| ttl 60 | 3993 | 26.444 | 1959.551 | 12.977 | 3.125 | 0.970 | 4.351 | 4.097 | -178.437 | 1194.284 |
| max_fills 3 | 4880 | 32.318 | 1718.585 | 11.381 | 2.289 | 0.972 | 2.471 | 2.233 | -406.089 | 830.650 |
| incl. post-buzzer fills | 3229 | 21.384 | 1537.139 | 10.180 | 3.108 | 0.971 | 3.534 | 3.233 | -182.302 | 846.171 |

### By market type
| typ | n | games | pnl | c_per_share | win | avg_px |
|---|---|---|---|---|---|---|
| 1h_moneyline | 7 | 7 | 11.537 | 17.274 | 1.000 | 0.887 |
| 1h_spread | 29 | 22 | 326.056 | 62.671 | 1.000 | 0.871 |
| 1h_total | 40 | 30 | 101.041 | 15.110 | 0.925 | 0.737 |
| spread | 1639 | 476 | 394.582 | 1.553 | 0.976 | 0.948 |
| total | 1415 | 429 | 619.147 | 2.889 | 0.970 | 0.940 |

### By month
| month | n | pnl | c_per_share | win |
|---|---|---|---|---|
| 2026-03 | 934 | 549.338 | 7.086 | 0.985 |
| 2026-04 | 597 | 379.234 | 6.007 | 0.982 |
| 2026-05 | 152 | -25.957 | -0.805 | 0.947 |
| 2026-06 | 131 | 19.205 | 0.618 | 0.977 |
| 2026-10 | 289 | 355.006 | 5.736 | 0.972 |
| 2026-11 | 894 | 96.202 | 0.504 | 0.959 |
| 2026-12 | 133 | 79.335 | 3.255 | 0.970 |

### Post-buzzer split
| set | n | pnl | c_per_share | win | avg_px |
|---|---|---|---|---|---|
| fills before game end | 3130 | 1452.363 | 3.020 | 0.973 | 0.932 |
| fills at/after game end (post-buzzer) | 99 | 84.776 | 6.212 | 0.909 | 0.759 |
| all | 3229 | 1537.139 | 3.108 | 0.971 | 0.927 |

signal timing: {'n_signals': 4781942, 'n_sig_before_end': 4669489, 'n_sig_after_end': 112453}

### Placebos
| strategy | n | c_per_share | sharpe200 | note |
|---|---|---|---|---|
| model strategy | 3130.000 | 3.020 | 3.361 |  |
| placebo: random side, same signals/limits (30 draws, mean) | 8171.833 | -0.457 |  | sd 0.11c |
| placebo: buy market favourite (last print >= 0.85) at same times, any price<=0.999 | 5499.000 | 0.533 | 1.174 | win 0.985, avg_px 0.970 |
| placebo: buy market favourite (last print >= 0.97) at same times, any price<=0.999 | 4158.000 | 0.034 | 0.088 | win 0.990, avg_px 0.983 |

Price-matched (fill price bucket) model vs favourite-placebo:
| pb | n_model | c_per_share_model | win_model | n_fav | c_per_share_fav | win_fav |
|---|---|---|---|---|---|---|
| (0.0, 0.85] | 130 | 39.377 | 0.900 | 28 | 12.147 | 0.714 |
| (0.85, 0.9] | 188 | 4.202 | 0.936 | 135 | 6.295 | 0.956 |
| (0.9, 0.95] | 1049 | 0.804 | 0.962 | 666 | -0.288 | 0.959 |
| (0.95, 0.97] | 594 | 1.576 | 0.985 | 396 | 2.828 | 0.990 |
| (0.97, 0.985] | 1134 | 1.139 | 0.990 | 1529 | -0.500 | 0.985 |
| (0.985, 1.0] | 35 | 1.255 | 1.000 | 2745 | 0.491 | 0.996 |

### PREREG pass bar
| check | passed |
|---|---|
| Sharpe200 >= 5 | False |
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
| 100.000 | 0.250 | 2.572 | 2.961 | -37.489 | 4628.307 | 2854.000 | 69.830 | 0.938 |
| 1000.000 | 0.250 | 1.337 | 1.438 | -25.302 | 7429.550 | 2962.000 | 79.097 | 0.985 |
| 10000.000 | 0.250 | 0.397 | 0.408 | -11.279 | 18189.880 | 2971.000 | 87.300 | 0.999 |

Capacity curve:
| B0 | geo_growth_pct_per_day | pnl_per_day | mean_stake | frac_stake_limited_by_book |
|---|---|---|---|---|
| 100.000 | 2.572 | 29.989 | 69.830 | 0.938 |
| 300.000 | 1.949 | 34.644 | 73.046 | 0.968 |
| 1000.000 | 1.337 | 42.580 | 79.097 | 0.985 |
| 3000.000 | 0.825 | 48.844 | 83.473 | 0.995 |
| 10000.000 | 0.397 | 54.238 | 87.300 | 0.999 |
| 30000.000 | 0.169 | 57.524 | 89.471 | 1.000 |
| 100000.000 | 0.058 | 60.675 | 92.104 | 1.000 |

### Hand-checks (3 per market type)

```
{"typ": "1h_moneyline", "market_id": 6526706, "slug": "", "line": NaN, "yes_team": "bos", "side": "YES", "p_model": 1.0, "limit": 0.99, "sig_ts": 1793567224, "fill_ts": 1793567241, "fill_px": 0.75, "print_size": 6.666664123535156, "shares": 3.333332061767578, "yes_final": 1.0, "pnl": 0.8020830273628236}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc            type_text
275269  274       3    469.0          52          64  1793567201    Offensive Rebound
275270  275       3    462.0          52          64  1793567209        Shooting Foul
275271  276       3    462.0          52          65  1793567239  Free Throw - 1 of 2
raw tape +-3s of fill:
                  ts  yes_price      size   tby
10832002  1793567241       0.75  6.666664  True
```

```
{"typ": "1h_moneyline", "market_id": 1624685, "slug": "", "line": NaN, "yes_team": "phx", "side": "NO", "p_model": 1.0, "limit": 0.99, "sig_ts": 1773795975, "fill_ts": 1773795977, "fill_px": 0.9800000190734863, "print_size": 10.0, "shares": 5.0, "yes_final": 0.0, "pnl": 0.09999990463256836}
ESPN plays around the signal state:
       seq  period  clock_s  home_score  away_score          wc          type_text
61798  243       2      0.1          64          63  1773795955  Offensive Rebound
61799  244       2      0.0          64          63  1773795960         End Period
61800  245       3    720.0          64          63  1773796827       Substitution
raw tape +-3s of fill:
                 ts  yes_price        size    tby
2560773  1773795977       0.02   10.000000  False
2560774  1773795977       0.02    5.000000  False
2560775  1773795977       0.02   77.870598  False
2560776  1773795977       0.02    5.000000  False
2560777  1773795977       0.02    4.160000  False
2560778  1773795979       0.01    5.000000  False
2560779  1773795979       0.01    5.000000  False
2560780  1773795979       0.01    5.000000  False
2560781  1773795979       0.03    5.580000  False
2560782  1773795979       0.02  122.120003  False
```

```
{"typ": "1h_moneyline", "market_id": 1491172, "slug": "", "line": NaN, "yes_team": "okc", "side": "YES", "p_model": 1.0, "limit": 0.99, "sig_ts": 1772589944, "fill_ts": 1772589947, "fill_px": 0.9800000190734863, "print_size": 7.849999904632568, "shares": 3.924999952316284, "yes_final": 1.0, "pnl": 0.07849992418289276}
ESPN plays around the signal state:
       seq  period  clock_s  home_score  away_score          wc                         type_text
10147  245       2      0.0          54          55  1772589927  Ref-Initiated Review (Supported)
10148  246       2      0.0          54          55  1772589929                        End Period
10149  247       3    720.0          54          55  1772590786                      Substitution
raw tape +-3s of fill:
                ts  yes_price       size   tby
785744  1772589947       0.98   7.850000  True
785745  1772589947       0.99   5.000000  True
785746  1772589947       0.99   5.000000  True
785747  1772589947       0.96   6.250000  True
785748  1772589947       0.99  56.939499  True
785749  1772589947       0.98   5.000000  True
785750  1772589947       0.97   5.440000  True
785751  1772589947       0.99   5.000000  True
785752  1772589947       0.98   5.000000  True
785753  1772589949       0.99   7.940000  True
```

```
{"typ": "1h_spread", "market_id": 6473597, "slug": "", "line": -15.5, "yes_team": "nop", "side": "NO", "p_model": 1.0, "limit": 0.99, "sig_ts": 1793491923, "fill_ts": 1793491930, "fill_px": 0.9890000224113464, "print_size": 5.0, "shares": 2.5, "yes_final": 0.0, "pnl": 0.02749994397163391}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc           type_text
272790  244       2     15.6          63          48  1793491890  Driving Layup Shot
272791  245       2      0.0          63          48  1793491908          End Period
272792  246       3    720.0          63          48  1793492826        Substitution
raw tape +-3s of fill:
                  ts  yes_price        size    tby
10751511  1793491929      0.010   80.000000   True
10751512  1793491929      0.010   20.000000   True
10751513  1793491929      0.010   80.000000   True
10751514  1793491929      0.010   60.000000   True
10751515  1793491929      0.010  740.000000   True
10751516  1793491930      0.010  276.179993   True
10751517  1793491930      0.011    5.000000  False
10751518  1793491932      0.011  104.089996  False
10751519  1793491933      0.040   20.000000   True
```

```
{"typ": "1h_spread", "market_id": 7017159, "slug": "", "line": -13.5, "yes_team": "orl", "side": "YES", "p_model": 1.0, "limit": 0.99, "sig_ts": 1794618223, "fill_ts": 1794618229, "fill_px": 0.9700000286102295, "print_size": 5.789999961853027, "shares": 2.8949999809265137, "yes_final": 1.0, "pnl": 0.08263769552178447}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc         type_text
218671  227       2      6.6          52          36  1794618201  Pullup Jump Shot
218672  228       2      0.0          52          37  1794618208        End Period
218673  229       3    720.0          52          37  1794619159      Substitution
raw tape +-3s of fill:
                  ts  yes_price       size   tby
11886709  1794618229       0.97   5.790000  True
11886710  1794618229       0.97  10.206166  True
```

```
{"typ": "1h_spread", "market_id": 6676469, "slug": "", "line": -8.5, "yes_team": "lal", "side": "NO", "p_model": 1.0, "limit": 0.99, "sig_ts": 1793852222, "fill_ts": 1793852229, "fill_px": 0.9599999785423279, "print_size": 10.3125, "shares": 5.15625, "yes_final": 0.0, "pnl": 0.19635010555163038}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc          type_text
290871  261       2      2.3          54          61  1793852205  Offensive Rebound
290872  262       2      0.0          54          61  1793852207         End Period
290873  263       3    720.0          54          61  1793853135       Substitution
raw tape +-3s of fill:
                  ts  yes_price       size    tby
11129920  1793852229       0.04  10.312500  False
11129921  1793852229       0.03  25.515432  False
11129922  1793852229       0.04  10.312500  False
11129923  1793852229       0.04  10.312500  False
```

```
{"typ": "1h_total", "market_id": 1505278, "slug": "", "line": 110.5, "yes_team": NaN, "side": "NO", "p_model": 1.0, "limit": 0.99, "sig_ts": 1772763298, "fill_ts": 1772763299, "fill_px": 0.8899999856948853, "print_size": 83.42696380615234, "shares": 41.71348190307617, "yes_final": 0.0, "pnl": 4.588483606054524}
ESPN plays around the signal state:
       seq  period  clock_s  home_score  away_score          wc          type_text
16890  232       2      0.1          55          54  1772763275  Offensive Rebound
16891  233       2      0.0          55          54  1772763283         End Period
16892  234       3    720.0          55          54  1772764155       Substitution
raw tape +-3s of fill:
                 ts  yes_price        size    tby
1065534  1772763299       0.11   83.426964  False
1065535  1772763301       0.01   30.000000  False
1065536  1772763301       0.11  368.970001  False
1065537  1772763301       0.01    5.000000  False
1065538  1772763301       0.02    5.000000  False
1065539  1772763301       0.03    5.430000  False
1065540  1772763301       0.01    5.130000  False
1065541  1772763301       0.03   23.020000  False
1065542  1772763301       0.01    5.000000  False
1065543  1772763301       0.01   35.000000  False
1065544  1772763301       0.01    9.520000  False
1065545  1772763301       0.01   35.000000  False
1065546  1772763301       0.02    5.000000  False
1065547  1772763301       0.01    5.000000  False
```

```
{"typ": "1h_total", "market_id": 6680313, "slug": "", "line": 112.5, "yes_team": NaN, "side": "YES", "p_model": 1.0, "limit": 0.99, "sig_ts": 1793846538, "fill_ts": 1793846541, "fill_px": 0.9700000286102295, "print_size": 1.030900001525879, "shares": 0.5154500007629395, "yes_final": 1.0, "pnl": 0.014713506217751027}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc            type_text
288802  242       2      0.5          55          57  1793846496        Shooting Foul
288803  243       2      0.5          56          57  1793846523  Free Throw - 1 of 2
288804  244       2      0.5          57          57  1793846539  Free Throw - 2 of 2
raw tape +-3s of fill:
                  ts  yes_price     size   tby
11130767  1793846541       0.97   1.0309  True
11130768  1793846542       0.97  30.0000  True
```

```
{"typ": "1h_total", "market_id": 1505561, "slug": "", "line": 120.5, "yes_team": NaN, "side": "YES", "p_model": 1.0, "limit": 0.99, "sig_ts": 1772770037, "fill_ts": 1772770039, "fill_px": 0.9800000190734863, "print_size": 88.61000061035156, "shares": 44.30500030517578, "yes_final": 1.0, "pnl": 0.886099161052698}
ESPN plays around the signal state:
       seq  period  clock_s  home_score  away_score          wc            type_text
18841  254       2     50.5          58          62  1772769994        Shooting Foul
18842  255       2     50.5          58          63  1772770022  Free Throw - 1 of 2
18843  256       2     50.5          58          64  1772770034  Free Throw - 2 of 2
raw tape +-3s of fill:
                 ts  yes_price        size   tby
1066833  1772770039       0.98   88.610001  True
1066834  1772770039       0.97    5.260000  True
1066835  1772770039       0.98  231.214249  True
1066836  1772770039       0.97   21.660000  True
1066837  1772770039       0.98    5.000000  True
1066838  1772770039       0.98    5.000000  True
1066839  1772770039       0.97    1.390000  True
```

```
{"typ": "spread", "market_id": 7480988, "slug": "", "line": -11.5, "yes_team": "phx", "side": "NO", "p_model": 0.9840474318722959, "limit": 0.9740474318722959, "sig_ts": 1796182759, "fill_ts": 1796182778, "fill_px": 0.968999981880188, "print_size": 1.031967043876648, "shares": 0.515983521938324, "yes_final": 0.0, "pnl": 0.015220516640344508}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc           type_text
358454  286       3    373.0          57          70  1796182729  Bad Pass\nTurnover
358455  287       3    357.0          57          70  1796182744  Bad Pass\nTurnover
358456  288       3    353.0          57          70  1796182749       Shooting Foul
raw tape +-3s of fill:
                  ts  yes_price      size    tby
12927233  1796182778      0.031  1.031967  False
```

```
{"typ": "spread", "market_id": 7525148, "slug": "", "line": -9.5, "yes_team": "phi", "side": "YES", "p_model": 0.9714006266842905, "limit": 0.9614006266842905, "sig_ts": 1796262883, "fill_ts": 1796262897, "fill_px": 0.949999988079071, "print_size": 5.0, "shares": 2.5, "yes_final": 1.0, "pnl": 0.1190625284612179}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc                  type_text
360532  356       4    643.0         103          78  1796262856          Defensive Rebound
360533  357       4    629.0         105          78  1796262868  Driving Finger Roll Layup
360534  358       4    617.0         105          78  1796262880                  Jump Shot
raw tape +-3s of fill:
                  ts  yes_price  size   tby
12998329  1796262897       0.95   5.0  True
```

```
{"typ": "spread", "market_id": 1546014, "slug": "", "line": -6.5, "yes_team": "bkn", "side": "YES", "p_model": 0.9889184116625279, "limit": 0.9789184116625279, "sig_ts": 1773106875, "fill_ts": 1773106887, "fill_px": 0.9599999785423279, "print_size": 5.579999923706055, "shares": 2.7899999618530273, "yes_final": 1.0, "pnl": 0.11160005834102549}
ESPN plays around the signal state:
       seq  period  clock_s  home_score  away_score          wc                   type_text
31104  405       4    341.0         117          96  1773106837                Substitution
31105  406       4    334.0         117          96  1773106860  Driving Floating Jump Shot
31106  407       4    334.0         117          96  1773106860           Offensive Rebound
raw tape +-3s of fill:
                 ts  yes_price     size   tby
1677775  1773106887       0.96  5.58000  True
1677776  1773106887       0.98  3.71755  True
```

```
{"typ": "total", "market_id": 7001555, "slug": "", "line": 268.5, "yes_team": NaN, "side": "NO", "p_model": 0.9728999508580394, "limit": 0.9628999508580394, "sig_ts": 1794621163, "fill_ts": 1794621178, "fill_px": 0.9599999785423279, "print_size": 122.0, "shares": 52.083335876464844, "yes_final": 0.0, "pnl": 1.983334496353918}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc           type_text
219597  181       2    361.0          46          37  1794621135   Running Dunk Shot
219598  182       2    348.0          48          37  1794621148  Cutting Layup Shot
219599  183       2    337.0          48          39  1794621159  Floating Jump Shot
raw tape +-3s of fill:
                  ts  yes_price   size    tby
11806398  1794621178       0.04  122.0  False
```

```
{"typ": "total", "market_id": 6149453, "slug": "", "line": 255.5, "yes_team": NaN, "side": "NO", "p_model": 0.9708543696138536, "limit": 0.9608543696138536, "sig_ts": 1792972641, "fill_ts": 1792972646, "fill_px": 0.9490000009536743, "print_size": 1250.0, "shares": 52.68703842163086, "yes_final": 0.0, "pnl": 2.6870389092568985}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc          type_text
254790  364       3     58.8          78         100  1792972609  Defensive Rebound
254791  365       3     42.1          78         100  1792972626  Driving Hook Shot
254792  366       3     42.1          78         100  1792972626  Offensive Rebound
raw tape +-3s of fill:
                 ts  yes_price    size    tby
9705211  1792972646      0.051  1250.0  False
```

```
{"typ": "total", "market_id": 2121815, "slug": "", "line": 220.5, "yes_team": NaN, "side": "YES", "p_model": 1.0, "limit": 0.99, "sig_ts": 1777688815, "fill_ts": 1777688818, "fill_px": 0.9399999976158142, "print_size": 32.939998626708984, "shares": 16.469999313354492, "yes_final": 1.0, "pnl": 0.960332758193949}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc         type_text
172954  518       5     10.9         109         110  1777688781      Substitution
172955  519       5      1.2         112         110  1777688800  Pullup Jump Shot
172956  520       5      1.2         112         110  1777688811      Full Timeout
raw tape +-3s of fill:
                 ts  yes_price       size   tby
6772088  1777688818       0.94  32.939999  True
6772089  1777688818       0.94   5.053190  True
6772090  1777688818       0.99   5.000000  True
```


## C2_LOCK_ALL

cfg: `{'types': ('moneyline', 'spread', 'total', '1h_moneyline', '1h_spread', '1h_total'), 'p_min': 0.95, 'edge': 0.02, 'd': 15, 'ttl': 20, 'max_fills': 1, 'cap': 50.0, 'pre_only': True, 'market_fee': True}`

### Base (fills before the game's last ESPN play)
| n | games | trades_per_day | pnl | pnl_per_day | cost_per_day | c_per_share | win_rate | sharpe200 | sharpe252 | sharpe365 | t_game | worst_game | best_game | pnl_ex_top10 | avg_px |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 3275.000 | 685.000 | 21.689 | 1637.045 | 10.841 | 347.276 | 2.809 | 0.945 | 2.943 | 3.304 | 3.976 | 2.638 | -272.128 | 203.955 | 790.558 | 0.900 |

### Stress
| label | n | trades_per_day | pnl | pnl_per_day | c_per_share | win_rate | sharpe200 | t_game | worst_game | pnl_ex_top10 |
|---|---|---|---|---|---|---|---|---|---|---|
| base d=15 | 3275 | 21.689 | 1637.045 | 10.841 | 2.809 | 0.945 | 2.943 | 2.638 | -272.128 | 790.558 |
| d=5 | 3901 | 25.834 | 3230.291 | 21.393 | 4.753 | 0.951 | 4.190 | 3.963 | -270.850 | 1853.422 |
| d=30 | 3015 | 19.967 | 1467.841 | 9.721 | 2.706 | 0.940 | 3.253 | 2.657 | -295.115 | 790.645 |
| d=60 | 2700 | 17.881 | 1217.276 | 8.061 | 2.445 | 0.934 | 2.219 | 1.974 | -214.312 | 402.425 |
| fee flat 0.05 | 3275 | 21.689 | 1551.212 | 10.273 | 2.662 | 0.945 | 2.795 | 2.501 | -272.128 | 706.979 |
| fee flat 0.03 | 3275 | 21.689 | 1641.860 | 10.873 | 2.817 | 0.945 | 2.953 | 2.645 | -270.944 | 791.253 |
| slip +1c | 3275 | 21.689 | 1070.043 | 7.086 | 1.846 | 0.945 | 1.944 | 1.738 | -276.635 | 257.473 |
| slip +2c | 3275 | 21.689 | 509.333 | 3.373 | 0.883 | 0.945 | 0.931 | 0.832 | -281.069 | -272.375 |
| cap $10 | 3275 | 21.689 | 1225.936 | 8.119 | 5.435 | 0.945 | 4.496 | 4.154 | -55.888 | 616.080 |
| cap $200 | 3275 | 21.689 | 1570.568 | 10.401 | 1.412 | 0.945 | 1.265 | 1.095 | -720.924 | 239.524 |
| ttl 10 | 2599 | 17.212 | 1058.221 | 7.008 | 2.315 | 0.945 | 2.145 | 1.951 | -270.850 | 436.904 |
| ttl 60 | 4250 | 28.146 | 1974.715 | 13.078 | 2.524 | 0.937 | 2.758 | 2.449 | -302.088 | 814.127 |
| max_fills 3 | 5419 | 35.887 | 2308.581 | 15.289 | 2.363 | 0.946 | 2.406 | 2.141 | -542.640 | 1107.990 |
| incl. post-buzzer fills | 3339 | 22.113 | 1727.612 | 11.441 | 2.908 | 0.942 | 3.090 | 2.779 | -272.128 | 881.125 |

### By market type
| typ | n | games | pnl | c_per_share | win | avg_px |
|---|---|---|---|---|---|---|
| 1h_moneyline | 3 | 3 | 11.252 | 21.404 | 1.000 | 0.763 |
| 1h_spread | 19 | 14 | 324.142 | 76.567 | 1.000 | 0.813 |
| 1h_total | 28 | 19 | 98.338 | 19.522 | 0.893 | 0.632 |
| moneyline | 264 | 257 | 56.528 | 0.866 | 0.928 | 0.921 |
| spread | 1504 | 484 | 321.478 | 1.186 | 0.946 | 0.911 |
| total | 1457 | 443 | 825.307 | 3.487 | 0.946 | 0.903 |

### By month
| month | n | pnl | c_per_share | win |
|---|---|---|---|---|
| 2026-03 | 807 | 491.755 | 5.543 | 0.958 |
| 2026-04 | 573 | 342.205 | 4.865 | 0.958 |
| 2026-05 | 170 | 114.390 | 3.204 | 0.941 |
| 2026-06 | 119 | -23.765 | -0.970 | 0.916 |
| 2026-10 | 360 | 273.260 | 3.333 | 0.922 |
| 2026-11 | 1082 | 290.196 | 1.170 | 0.936 |
| 2026-12 | 164 | 149.004 | 4.436 | 0.963 |

### Post-buzzer split
| set | n | pnl | c_per_share | win | avg_px |
|---|---|---|---|---|---|
| fills before game end | 3275 | 1637.045 | 2.809 | 0.945 | 0.900 |
| fills at/after game end (post-buzzer) | 64 | 90.567 | 8.086 | 0.828 | 0.619 |
| all | 3339 | 1727.612 | 2.908 | 0.942 | 0.894 |

signal timing: {'n_signals': 5590801, 'n_sig_before_end': 5471620, 'n_sig_after_end': 119181}

### Placebos
| strategy | n | c_per_share | sharpe200 | note |
|---|---|---|---|---|
| model strategy | 3275.000 | 2.809 | 2.943 |  |
| placebo: random side, same signals/limits (30 draws, mean) | 10300.433 | -0.561 |  | sd 0.21c |
| placebo: buy market favourite (last print >= 0.85) at same times, any price<=0.999 | 7887.000 | 0.227 | 0.539 | win 0.974, avg_px 0.960 |
| placebo: buy market favourite (last print >= 0.95) at same times, any price<=0.999 | 6620.000 | -0.171 | -0.422 | win 0.983, avg_px 0.974 |

Price-matched (fill price bucket) model vs favourite-placebo:
| pb | n_model | c_per_share_model | win_model | n_fav | c_per_share_fav | win_fav |
|---|---|---|---|---|---|---|
| (0.0, 0.85] | 324.000 | 17.568 | 0.892 | 67 | -16.099 | 0.687 |
| (0.85, 0.9] | 623.000 | 0.211 | 0.915 | 398 | 0.735 | 0.925 |
| (0.9, 0.95] | 1869.000 | 1.311 | 0.951 | 1650 | 1.025 | 0.955 |
| (0.95, 0.97] | 280.000 | 2.661 | 0.993 | 760 | 1.351 | 0.978 |
| (0.97, 0.985] | 179.000 | 2.843 | 1.000 | 2131 | -0.180 | 0.979 |
| (0.985, 1.0] |  |  |  | 2881 | -0.058 | 0.992 |

### PREREG pass bar
| check | passed |
|---|---|
| Sharpe200 >= 5 | False |
| game-clustered t >= 3 | False |
| mean >= +0.5c/share net | True |
| positive with +1c slip | True |
| positive without top 10 games | True |
| positive at d=30s | True |
| beats random-side placebo | True |
| beats favourite placebo (c/share) | True |

### Compounding at frozen f=0.25
| B0 | f | geo_growth_pct_per_day | arith_growth_pct_per_day | max_dd_pct | final_equity | n_trades | mean_stake | frac_capacity_bound |
|---|---|---|---|---|---|---|---|---|
| 100.000 | 0.250 | 2.167 | 4.422 | -87.642 | 2545.623 | 2804.000 | 71.875 | 0.849 |
| 1000.000 | 0.250 | 1.216 | 2.097 | -76.176 | 6202.204 | 2982.000 | 94.467 | 0.926 |
| 10000.000 | 0.250 | 0.504 | 0.627 | -29.954 | 21359.254 | 3107.000 | 147.696 | 0.989 |

Capacity curve:
| B0 | geo_growth_pct_per_day | pnl_per_day | mean_stake | frac_stake_limited_by_book |
|---|---|---|---|---|
| 100.000 | 2.167 | 16.196 | 71.875 | 0.849 |
| 300.000 | 1.781 | 26.583 | 83.824 | 0.894 |
| 1000.000 | 1.216 | 34.452 | 94.467 | 0.926 |
| 3000.000 | 0.759 | 42.335 | 110.604 | 0.956 |
| 10000.000 | 0.504 | 75.227 | 147.696 | 0.989 |
| 30000.000 | 0.350 | 138.067 | 183.050 | 0.996 |
| 100000.000 | 0.233 | 278.690 | 220.404 | 0.999 |

### Hand-checks (3 per market type)

```
{"typ": "1h_moneyline", "market_id": 1481406, "slug": "", "line": NaN, "yes_team": "den", "side": "NO", "p_model": 1.0, "limit": 0.98, "sig_ts": 1772507024, "fill_ts": 1772507031, "fill_px": 0.75, "print_size": 5.510000228881836, "shares": 2.755000114440918, "yes_final": 0.0, "pnl": 0.6887500286102295}
ESPN plays around the signal state:
      seq  period  clock_s  home_score  away_score          wc                         type_text
6350  202       2      0.0          67          66  1772507006  Ref-Initiated Review (Supported)
6351  203       2      0.0          67          66  1772507009                        End Period
6352  204       3    720.0          67          66  1772507945                      Substitution
raw tape +-3s of fill:
                ts  yes_price  size    tby
623576  1772507031       0.25  5.51  False
623577  1772507031       0.26  7.91  False
623578  1772507031       0.26  5.72  False
```

```
{"typ": "1h_moneyline", "market_id": 6526706, "slug": "", "line": NaN, "yes_team": "bos", "side": "YES", "p_model": 1.0, "limit": 0.98, "sig_ts": 1793567224, "fill_ts": 1793567241, "fill_px": 0.75, "print_size": 6.666664123535156, "shares": 3.333332061767578, "yes_final": 1.0, "pnl": 0.8020830273628236}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc            type_text
275269  274       3    469.0          52          64  1793567201    Offensive Rebound
275270  275       3    462.0          52          64  1793567209        Shooting Foul
275271  276       3    462.0          52          65  1793567239  Free Throw - 1 of 2
raw tape +-3s of fill:
                  ts  yes_price      size   tby
10832002  1793567241       0.75  6.666664  True
```

```
{"typ": "1h_moneyline", "market_id": 1647106, "slug": "", "line": NaN, "yes_team": "lac", "side": "NO", "p_model": 1.0, "limit": 0.98, "sig_ts": 1773968657, "fill_ts": 1773968659, "fill_px": 0.7900000214576721, "print_size": 92.96810150146484, "shares": 46.48405075073242, "yes_final": 0.0, "pnl": 9.761649660214289}
ESPN plays around the signal state:
       seq  period  clock_s  home_score  away_score          wc          type_text
69472  214       2      1.0          55          52  1773968638  Offensive Rebound
69473  215       2      0.0          55          52  1773968642         End Period
69474  216       3    720.0          55          52  1773969553       Substitution
raw tape +-3s of fill:
                 ts  yes_price       size    tby
2828720  1773968659       0.21  92.968102  False
2828721  1773968659       0.31  20.000000  False
2828722  1773968659       0.31  25.000000  False
2828723  1773968659       0.14  50.130001  False
2828724  1773968659       0.21  26.000000  False
2828725  1773968659       0.21  33.000000  False
2828726  1773968659       0.31   5.080000  False
2828727  1773968659       0.21   7.030000  False
2828728  1773968661       0.31  30.000000  False
```

```
{"typ": "1h_spread", "market_id": 6081350, "slug": "", "line": -0.5, "yes_team": "hou", "side": "YES", "p_model": 1.0, "limit": 0.98, "sig_ts": 1792810129, "fill_ts": 1792810136, "fill_px": 0.009999999776482582, "print_size": 405.0, "shares": 202.5, "yes_final": 1.0, "pnl": 200.47500004526228}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc                         type_text
208136  236       2      0.0          59          61  1792810114  Ref-Initiated Review (Supported)
208137  237       2      0.0          59          61  1792810114                        End Period
208138  238       3    720.0          59          61  1792811150                      Substitution
raw tape +-3s of fill:
                 ts  yes_price   size   tby
9548034  1792810136       0.01  405.0  True
9548035  1792810136       0.01  100.0  True
```

```
{"typ": "1h_spread", "market_id": 7093177, "slug": "", "line": -2.5, "yes_team": "phx", "side": "YES", "p_model": 1.0, "limit": 0.98, "sig_ts": 1794885196, "fill_ts": 1794885206, "fill_px": 0.9700000286102295, "print_size": 0.44999998807907104, "shares": 0.22499999403953552, "yes_final": 1.0, "pnl": 0.006422618695110255}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc          type_text
323828  251       2      1.0          52          56  1794885180  Offensive Rebound
323829  252       2      0.0          52          56  1794885181         End Period
323830  253       3    720.0          52          56  1794886104       Substitution
raw tape +-3s of fill:
                  ts  yes_price       size   tby
12145742  1794885206       0.97   0.450000  True
12145743  1794885206       0.97  21.432966  True
12145744  1794885206       0.97  21.432966  True
```

```
{"typ": "1h_spread", "market_id": 6526765, "slug": "", "line": -5.5, "yes_team": "bos", "side": "NO", "p_model": 1.0, "limit": 0.98, "sig_ts": 1793566682, "fill_ts": 1793566692, "fill_px": 0.6200000047683716, "print_size": 1.612902045249939, "shares": 0.8064510226249695, "yes_final": 0.0, "pnl": 0.2969513917516536}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc          type_text
275237  242       3    634.0          50          58  1793566639  Defensive Rebound
275238  243       3    626.0          50          58  1793566667          Jump Shot
275239  244       3    626.0          50          58  1793566667  Defensive Rebound
raw tape +-3s of fill:
                  ts  yes_price      size    tby
10832292  1793566692       0.38  1.612902  False
```

```
{"typ": "1h_total", "market_id": 6714680, "slug": "", "line": 107.5, "yes_team": NaN, "side": "NO", "p_model": 1.0, "limit": 0.98, "sig_ts": 1793938178, "fill_ts": 1793938188, "fill_px": 0.9300000071525574, "print_size": 7.139999866485596, "shares": 3.569999933242798, "yes_final": 0.0, "pnl": 0.23827962110765027}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc          type_text
292362  235       2      1.7          53          53  1793938161  Offensive Rebound
292363  236       2      0.0          53          53  1793938163         End Period
292364  237       3    720.0          53          53  1793939097       Substitution
raw tape +-3s of fill:
                  ts  yes_price  size    tby
11172127  1793938188       0.07  7.14  False
11172128  1793938188       0.08  5.00  False
```

```
{"typ": "1h_total", "market_id": 6530304, "slug": "", "line": 106.5, "yes_team": NaN, "side": "NO", "p_model": 1.0, "limit": 0.98, "sig_ts": 1793569174, "fill_ts": 1793569194, "fill_px": 0.9599999785423279, "print_size": 80.0, "shares": 40.0, "yes_final": 0.0, "pnl": 1.523200818824769}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc          type_text
275388  393       4    563.0          79          85  1793569144  Defensive Rebound
275389  394       4    548.0          79          85  1793569159          Jump Shot
275390  395       4    548.0          79          85  1793569159  Offensive Rebound
raw tape +-3s of fill:
                  ts  yes_price  size    tby
10833112  1793569194       0.04  80.0  False
10833113  1793569194       0.10   5.0  False
10833114  1793569194       0.01  12.0  False
10833115  1793569194       0.03  41.0  False
10833116  1793569194       0.01  22.0  False
```

```
{"typ": "1h_total", "market_id": 6530423, "slug": "", "line": 100.5, "yes_team": NaN, "side": "YES", "p_model": 1.0, "limit": 0.98, "sig_ts": 1793568858, "fill_ts": 1793568876, "fill_px": 0.8399999737739563, "print_size": 31.0, "shares": 15.5, "yes_final": 1.0, "pnl": 2.375840392682553}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc           type_text
275373  378       4    652.0          79          79  1793568837  Lost Ball Turnover
275374  379       4    646.0          79          79  1793568843  Running Layup Shot
275375  380       4    646.0          79          79  1793568843   Offensive Rebound
raw tape +-3s of fill:
                  ts  yes_price  size   tby
10833375  1793568876       0.84  31.0  True
```

```
{"typ": "moneyline", "market_id": 2049254, "slug": "", "line": NaN, "yes_team": "atl", "side": "NO", "p_model": 0.9522722264079074, "limit": 0.9322722264079074, "sig_ts": 1777427075, "fill_ts": 1777427084, "fill_px": 0.9300000071525574, "print_size": 5.0, "shares": 2.5, "yes_final": 0.0, "pnl": 0.17011748257994652}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc           type_text
176741  262       3    534.0          73          55  1777427046           Jump Shot
176742  263       3    520.0          73          55  1777427060  Lost Ball Turnover
176743  264       3    517.0          73          55  1777427064  Bad Pass\nTurnover
raw tape +-3s of fill:
                 ts  yes_price       size    tby
6413438  1777427084       0.07   5.000000  False
6413439  1777427084       0.07  91.526871  False
6413440  1777427084       0.07  11.000000  False
6413441  1777427086       0.08  12.500000   True
```

```
{"typ": "moneyline", "market_id": 1483520, "slug": "", "line": NaN, "yes_team": "chi", "side": "NO", "p_model": 0.9607741768814401, "limit": 0.94077417688144, "sig_ts": 1773025346, "fill_ts": 1773025349, "fill_px": 0.9399999976158142, "print_size": 339.0638122558594, "shares": 53.191490173339844, "yes_final": 0.0, "pnl": 3.1914895372187857}
ESPN plays around the signal state:
       seq  period  clock_s  home_score  away_score          wc                       type_text
30124  399       4    674.0         106          89  1773025329                       Jump Shot
30125  400       4    671.0         106          89  1773025331               Defensive Rebound
30126  401       4    661.0         106          91  1773025341  Turnaround Fade Away Jump Shot
raw tape +-3s of fill:
                ts  yes_price        size    tby
751533  1773025349       0.06  339.063812  False
751534  1773025349       0.07   66.000000   True
751535  1773025349       0.07   42.930000   True
751536  1773025349       0.07   17.070000   True
751537  1773025349       0.07  133.000000   True
751538  1773025351       0.05    1.560000  False
751539  1773025351       0.07    1.310000   True
```

```
{"typ": "moneyline", "market_id": 6110056, "slug": "", "line": NaN, "yes_team": "lal", "side": "YES", "p_model": 0.9515573485642415, "limit": 0.9315573485642414, "sig_ts": 1793414930, "fill_ts": 1793414937, "fill_px": 0.9300000071525574, "print_size": 5.0, "shares": 2.5, "yes_final": 0.0, "pnl": -2.3250000178813934}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc            type_text
212557  135       2    700.0          15          39  1793414900  Free Throw - 1 of 2
212558  136       2    700.0          15          40  1793414915  Free Throw - 2 of 2
212559  137       2    675.0          15          40  1793414941   Driving Layup Shot
raw tape +-3s of fill:
                 ts  yes_price   size   tby
9675047  1793414937       0.93    5.0  True
9675048  1793414937       0.93  295.0  True
```

```
{"typ": "spread", "market_id": 1572530, "slug": "", "line": -16.5, "yes_team": "det", "side": "YES", "p_model": 0.9834043409295378, "limit": 0.9634043409295378, "sig_ts": 1773364369, "fill_ts": 1773364383, "fill_px": 0.9300000071525574, "print_size": 120.20999908447266, "shares": 53.7634391784668, "yes_final": 1.0, "pnl": 3.7634403579465925}
ESPN plays around the signal state:
       seq  period  clock_s  home_score  away_score          wc          type_text
41231  402       4    374.0         120          90  1773364341  Defensive Rebound
41232  403       4    368.0         120          90  1773364354          Jump Shot
41233  404       4    367.0         120          90  1773364356  Offensive Rebound
raw tape +-3s of fill:
                 ts  yes_price        size   tby
2034658  1773364383       0.93  120.209999  True
2034659  1773364383       0.93    2.790000  True
```

```
{"typ": "spread", "market_id": 1552998, "slug": "", "line": -16.5, "yes_team": "mia", "side": "YES", "p_model": 0.9758560895228088, "limit": 0.9558560895228088, "sig_ts": 1773193589, "fill_ts": 1773193601, "fill_px": 0.8999999761581421, "print_size": 5.166659832000732, "shares": 2.583329916000366, "yes_final": 1.0, "pnl": 0.2583330531914214}
ESPN plays around the signal state:
       seq  period  clock_s  home_score  away_score          wc           type_text
34085  442       4    423.0         135         108  1773193557  Driving Layup Shot
34086  443       4    407.0         135         108  1773193574  Floating Jump Shot
34087  444       4    405.0         135         108  1773193576   Defensive Rebound
raw tape +-3s of fill:
                 ts  yes_price       size   tby
1791361  1773193601        0.9   5.166660  True
1791362  1773193601        0.9  21.780001  True
```

```
{"typ": "spread", "market_id": 7023561, "slug": "", "line": -6.5, "yes_team": "dal", "side": "NO", "p_model": 0.9527518663831961, "limit": 0.9327518663831961, "sig_ts": 1794706373, "fill_ts": 1794706390, "fill_px": 0.8700000047683716, "print_size": 164.16000366210938, "shares": 57.47126388549805, "yes_final": 0.0, "pnl": 7.146264043937554}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc            type_text
313769  218       2     75.0          63          52  1794706343  Free Throw - 1 of 2
313770  219       2     75.0          64          52  1794706358  Free Throw - 2 of 2
313771  220       2     63.0          64          52  1794706373   Driving Layup Shot
raw tape +-3s of fill:
                  ts  yes_price        size    tby
11902480  1794706390       0.13  164.160004  False
```

```
{"typ": "total", "market_id": 6969578, "slug": "", "line": 233.5, "yes_team": NaN, "side": "YES", "p_model": 0.9580538515477133, "limit": 0.9380538515477133, "sig_ts": 1794536385, "fill_ts": 1794536394, "fill_px": 0.9300000071525574, "print_size": 30.0, "shares": 15.0, "yes_final": 1.0, "pnl": 1.001174897325039}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc            type_text
311887  425       4    219.0         110         114  1794536353  Free Throw - 2 of 2
311888  426       4    205.0         112         114  1794536370            Jump Shot
311889  427       4    205.0         112         114  1794536370    Defensive Rebound
raw tape +-3s of fill:
                  ts  yes_price  size   tby
11763264  1794536394       0.93  30.0  True
```

```
{"typ": "total", "market_id": 1555623, "slug": "", "line": 220.5, "yes_team": NaN, "side": "YES", "p_model": 0.9980231404748944, "limit": 0.9780231404748944, "sig_ts": 1773194415, "fill_ts": 1773194419, "fill_px": 0.9300000071525574, "print_size": 5.579999923706055, "shares": 2.7899999618530273, "yes_final": 1.0, "pnl": 0.19529997737407712}
ESPN plays around the signal state:
       seq  period  clock_s  home_score  away_score          wc            type_text
33597  429       4    284.0          91         126  1773194372     Pullup Jump Shot
33598  430       4    284.0          91         126  1773194400        Personal Foul
33599  431       4    284.0          91         126  1773194412  Free Throw - 1 of 1
raw tape +-3s of fill:
                 ts  yes_price     size   tby
1797073  1773194419       0.93  5.58000  True
1797074  1773194419       0.94  5.11765  True
```

```
{"typ": "total", "market_id": 7246094, "slug": "", "line": 220.5, "yes_team": NaN, "side": "YES", "p_model": 0.9639436541410938, "limit": 0.9439436541410938, "sig_ts": 1795395132, "fill_ts": 1795395142, "fill_px": 0.9399999976158142, "print_size": 23.670000076293945, "shares": 11.835000038146973, "yes_final": 1.0, "pnl": 0.6767253291565419}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc          type_text
339135  164       2    313.0          49          55  1795395101  Cutting Dunk Shot
339136  165       2    297.0          49          55  1795395117          Jump Shot
339137  166       2    297.0          49          55  1795395118  Defensive Rebound
raw tape +-3s of fill:
                  ts  yes_price   size   tby
12521620  1795395142       0.94  23.67  True
```


## C3_EXACT

cfg: `{'types': ('moneyline', 'spread', 'total', '1h_moneyline', '1h_spread', '1h_total'), 'p_min': 0.99, 'edge': 0.005, 'exact_only': True, 'd': 15, 'ttl': 20, 'max_fills': 1, 'cap': 50.0, 'pre_only': True, 'market_fee': True}`

### Base (fills before the game's last ESPN play)
| n | games | trades_per_day | pnl | pnl_per_day | cost_per_day | c_per_share | win_rate | sharpe200 | sharpe252 | sharpe365 | t_game | worst_game | best_game | pnl_ex_top10 | avg_px |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 271.000 | 169.000 | 1.795 | 533.564 | 3.534 | 19.690 | 14.510 | 0.982 | 2.514 | 2.822 | 3.396 | 2.205 | -13.245 | 201.000 | 39.486 | 0.809 |

### Stress
| label | n | trades_per_day | pnl | pnl_per_day | c_per_share | win_rate | sharpe200 | t_game | worst_game | pnl_ex_top10 |
|---|---|---|---|---|---|---|---|---|---|---|
| base d=15 | 271 | 1.795 | 533.564 | 3.534 | 14.510 | 0.982 | 2.514 | 2.205 | -13.245 | 39.486 |
| d=5 | 1447 | 9.583 | 1635.664 | 10.832 | 9.819 | 0.997 | 3.076 | 2.741 | -13.713 | 493.822 |
| d=30 | 98 | 0.649 | 327.652 | 2.170 | 22.587 | 0.969 | 2.393 | 2.134 | -0.420 | 18.793 |
| d=60 | 62 | 0.411 | 146.779 | 0.972 | 20.388 | 0.952 | 1.935 | 1.809 | -0.515 | 3.275 |
| fee flat 0.05 | 271 | 1.795 | 530.312 | 3.512 | 14.421 | 0.982 | 2.501 | 2.193 | -13.245 | 38.046 |
| fee flat 0.03 | 271 | 1.795 | 532.587 | 3.527 | 14.483 | 0.982 | 2.510 | 2.201 | -13.182 | 39.116 |
| slip +1c | 271 | 1.795 | 499.032 | 3.305 | 13.600 | 0.982 | 2.379 | 2.082 | -13.877 | 13.881 |
| slip +2c | 271 | 1.795 | 481.328 | 3.188 | 13.128 | 0.982 | 2.322 | 2.030 | -14.138 | 4.832 |
| cap $10 | 271 | 1.795 | 477.676 | 3.163 | 23.602 | 0.982 | 2.273 | 1.983 | -9.337 | 19.789 |
| cap $200 | 271 | 1.795 | 552.805 | 3.661 | 10.976 | 0.982 | 2.604 | 2.284 | -13.245 | 57.998 |
| ttl 10 | 227 | 1.503 | 348.525 | 2.308 | 11.981 | 0.987 | 1.892 | 1.655 | -13.382 | 19.269 |
| ttl 60 | 310 | 2.053 | 689.851 | 4.569 | 16.597 | 0.984 | 3.030 | 2.664 | -13.185 | 72.779 |
| max_fills 3 | 302 | 2.000 | 595.270 | 3.942 | 14.126 | 0.977 | 2.670 | 2.354 | -16.361 | 41.601 |
| incl. post-buzzer fills | 636 | 4.212 | 655.297 | 4.340 | 8.281 | 0.976 | 3.008 | 2.678 | -13.245 | 128.338 |

### By market type
| typ | n | games | pnl | c_per_share | win | avg_px |
|---|---|---|---|---|---|---|
| 1h_moneyline | 13 | 13 | 12.157 | 9.186 | 1.000 | 0.935 |
| 1h_spread | 59 | 46 | 328.843 | 40.585 | 1.000 | 0.932 |
| 1h_total | 104 | 78 | 106.703 | 8.488 | 0.971 | 0.893 |
| total | 95 | 63 | 85.861 | 5.811 | 0.979 | 0.930 |

### By month
| month | n | pnl | c_per_share | win |
|---|---|---|---|---|
| 2026-03 | 134 | 221.616 | 14.346 | 1.000 |
| 2026-04 | 12 | 3.481 | 1.150 | 1.000 |
| 2026-05 | 7 | 1.984 | 3.546 | 1.000 |
| 2026-10 | 28 | 213.901 | 37.188 | 0.929 |
| 2026-11 | 80 | 105.129 | 9.960 | 0.975 |
| 2026-12 | 10 | -12.548 | -8.766 | 0.900 |

### Post-buzzer split
| set | n | pnl | c_per_share | win | avg_px |
|---|---|---|---|---|---|
| fills before game end | 271 | 533.564 | 14.510 | 0.982 | 0.809 |
| fills at/after game end (post-buzzer) | 365 | 121.734 | 2.874 | 0.973 | 0.913 |
| all | 636 | 655.297 | 8.281 | 0.976 | 0.865 |

signal timing: {'n_signals': 2365967, 'n_sig_before_end': 2292587, 'n_sig_after_end': 73380}

### Placebos
| strategy | n | c_per_share | sharpe200 | note |
|---|---|---|---|---|
| model strategy | 271.000 | 14.510 | 2.514 |  |
| placebo: random side, same signals/limits (30 draws, mean) | 2610.867 | -0.171 |  | sd 0.07c |
| placebo: buy market favourite (last print >= 0.85) at same times, any price<=0.999 | 213.000 | 1.580 | 4.125 | win 0.977, avg_px 0.937 |
| placebo: buy market favourite (last print >= 0.99) at same times, any price<=0.999 | 101.000 | 0.834 | 5.565 | win 0.990, avg_px 0.989 |

Price-matched (fill price bucket) model vs favourite-placebo:
| pb | n_model | c_per_share_model | win_model | n_fav | c_per_share_fav | win_fav |
|---|---|---|---|---|---|---|
| (0.0, 0.85] | 34 | 60.681 | 0.882 | 7 | 0.517 | 0.429 |
| (0.85, 0.9] | 12 | 4.797 | 0.917 | 6 | 10.703 | 1.000 |
| (0.9, 0.95] | 8 | 6.353 | 1.000 | 7 | 5.494 | 0.857 |
| (0.95, 0.97] | 9 | 3.734 | 1.000 | 7 | 3.660 | 1.000 |
| (0.97, 0.985] | 47 | 2.241 | 1.000 | 25 | 2.157 | 1.000 |
| (0.985, 1.0] | 161 | 0.975 | 1.000 | 161 | 0.790 | 1.000 |

### PREREG pass bar
| check | passed |
|---|---|
| Sharpe200 >= 5 | False |
| game-clustered t >= 3 | False |
| mean >= +0.5c/share net | True |
| positive with +1c slip | True |
| positive without top 10 games | True |
| positive at d=30s | True |
| beats random-side placebo | True |
| beats favourite placebo (c/share) | True |

### Compounding at frozen f=0.25
| B0 | f | geo_growth_pct_per_day | arith_growth_pct_per_day | max_dd_pct | final_equity | n_trades | mean_stake | frac_capacity_bound |
|---|---|---|---|---|---|---|---|---|
| 100.000 | 0.250 | 1.816 | 2.541 | -4.957 | 1515.365 | 251.000 | 45.427 | 0.625 |
| 1000.000 | 0.250 | 0.693 | 0.737 | -2.709 | 2837.783 | 257.000 | 80.874 | 0.926 |
| 10000.000 | 0.250 | 0.133 | 0.134 | -0.642 | 12220.640 | 257.000 | 139.291 | 0.988 |

Capacity curve:
| B0 | geo_growth_pct_per_day | pnl_per_day | mean_stake | frac_stake_limited_by_book |
|---|---|---|---|---|
| 100.000 | 1.816 | 9.373 | 45.427 | 0.625 |
| 300.000 | 1.228 | 10.554 | 61.174 | 0.839 |
| 1000.000 | 0.693 | 12.171 | 80.874 | 0.926 |
| 3000.000 | 0.347 | 13.652 | 110.197 | 0.965 |
| 10000.000 | 0.133 | 14.706 | 139.291 | 0.988 |
| 30000.000 | 0.048 | 15.072 | 146.165 | 1.000 |
| 100000.000 | 0.015 | 15.072 | 146.165 | 1.000 |

### Hand-checks (3 per market type)

```
{"typ": "1h_moneyline", "market_id": 1491172, "slug": "", "line": NaN, "yes_team": "okc", "side": "YES", "p_model": 1.0, "limit": 0.995, "sig_ts": 1772589944, "fill_ts": 1772589947, "fill_px": 0.9800000190734863, "print_size": 7.849999904632568, "shares": 3.924999952316284, "yes_final": 1.0, "pnl": 0.07849992418289276}
ESPN plays around the signal state:
       seq  period  clock_s  home_score  away_score          wc                         type_text
10147  245       2      0.0          54          55  1772589927  Ref-Initiated Review (Supported)
10148  246       2      0.0          54          55  1772589929                        End Period
10149  247       3    720.0          54          55  1772590786                      Substitution
raw tape +-3s of fill:
                ts  yes_price       size   tby
785744  1772589947       0.98   7.850000  True
785745  1772589947       0.99   5.000000  True
785746  1772589947       0.99   5.000000  True
785747  1772589947       0.96   6.250000  True
785748  1772589947       0.99  56.939499  True
785749  1772589947       0.98   5.000000  True
785750  1772589947       0.97   5.440000  True
785751  1772589947       0.99   5.000000  True
785752  1772589947       0.98   5.000000  True
785753  1772589949       0.99   7.940000  True
```

```
{"typ": "1h_moneyline", "market_id": 1491175, "slug": "", "line": NaN, "yes_team": "mem", "side": "YES", "p_model": 1.0, "limit": 0.995, "sig_ts": 1772590274, "fill_ts": 1772590279, "fill_px": 0.9900000095367432, "print_size": 5.0, "shares": 2.5, "yes_final": 1.0, "pnl": 0.02499997615814209}
ESPN plays around the signal state:
       seq  period  clock_s  home_score  away_score          wc                      type_text
10655  245       2      0.0          57          62  1772590247  Ref-Initiated Review (Stands)
10656  246       2      0.0          57          62  1772590259                     End Period
10657  247       3    720.0          57          62  1772591158                   Substitution
raw tape +-3s of fill:
                ts  yes_price  size   tby
785856  1772590279       0.99   5.0  True
785857  1772590279       0.99   5.0  True
785858  1772590279       0.99   5.0  True
```

```
{"typ": "1h_moneyline", "market_id": 1491178, "slug": "", "line": NaN, "yes_team": "nop", "side": "NO", "p_model": 1.0, "limit": 0.995, "sig_ts": 1772599232, "fill_ts": 1772599235, "fill_px": 0.9900000095367432, "print_size": 99.98999786376953, "shares": 49.994998931884766, "yes_final": 0.0, "pnl": 0.49994951252938336}
ESPN plays around the signal state:
       seq  period  clock_s  home_score  away_score          wc          type_text
11153  242       2      7.1          54          51  1772599205  Defensive Rebound
11154  243       2      0.0          54          51  1772599217         End Period
11155  244       3    720.0          54          51  1772600078       Substitution
raw tape +-3s of fill:
                ts  yes_price       size    tby
785996  1772599235       0.01  99.989998  False
```

```
{"typ": "1h_spread", "market_id": 7067150, "slug": "", "line": -0.5, "yes_team": "atl", "side": "YES", "p_model": 1.0, "limit": 0.995, "sig_ts": 1794794657, "fill_ts": 1794794674, "fill_px": 0.9700000286102295, "print_size": 16.65999984741211, "shares": 8.329999923706055, "yes_final": 1.0, "pnl": 0.23777962070017103}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc                         type_text
319241  239       2      0.0          53          55  1794794642  Ref-Initiated Review (Supported)
319242  240       2      0.0          53          55  1794794642                        End Period
319243  241       3    720.0          53          55  1794795564                      Substitution
raw tape +-3s of fill:
                  ts  yes_price   size   tby
12055279  1794794674       0.97  16.66  True
```

```
{"typ": "1h_spread", "market_id": 1474205, "slug": "", "line": -5.5, "yes_team": "bos", "side": "YES", "p_model": 1.0, "limit": 0.995, "sig_ts": 1772417710, "fill_ts": 1772417713, "fill_px": 0.9800000190734863, "print_size": 1.6200000047683716, "shares": 0.8100000023841858, "yes_final": 1.0, "pnl": 0.016199984598159745}
ESPN plays around the signal state:
      seq  period  clock_s  home_score  away_score          wc                         type_text
3092  237       2      0.0          62          50  1772417644  Ref-Initiated Review (Supported)
3093  238       2      0.0          62          50  1772417695                        End Period
3094  239       3    720.0          62          50  1772418593                      Substitution
raw tape +-3s of fill:
                ts  yes_price  size   tby
518896  1772417713       0.98  1.62  True
518897  1772417713       0.99  5.00  True
518898  1772417713       0.99  5.00  True
518899  1772417713       0.98  5.00  True
518900  1772417713       0.99  5.00  True
```

```
{"typ": "1h_spread", "market_id": 6384702, "slug": "", "line": -4.5, "yes_team": "nop", "side": "NO", "p_model": 1.0, "limit": 0.995, "sig_ts": 1793322598, "fill_ts": 1793322616, "fill_px": 0.9800000190734863, "print_size": 40.0, "shares": 20.0, "yes_final": 0.0, "pnl": 0.39999961853027344}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc                         type_text
270823  240       2      0.0          63          61  1793322583  Ref-Initiated Review (Supported)
270824  241       2      0.0          63          61  1793322583                        End Period
270825  242       3    720.0          63          61  1793323530                      Substitution
raw tape +-3s of fill:
                  ts  yes_price   size    tby
10182193  1793322616       0.02  40.00  False
10182194  1793322616       0.01   3.74  False
10182195  1793322616       0.01  27.26  False
10182196  1793322616       0.01  12.74  False
```

```
{"typ": "1h_total", "market_id": 7017324, "slug": "", "line": 112.5, "yes_team": NaN, "side": "YES", "p_model": 1.0, "limit": 0.995, "sig_ts": 1794622028, "fill_ts": 1794622031, "fill_px": 0.9900000095367432, "print_size": 1.01010000705719, "shares": 0.505050003528595, "yes_final": 1.0, "pnl": 0.004800495703017205}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc           type_text
219669  253       2     10.2          60          51  1794621990   Offensive Rebound
219670  254       2      7.3          60          53  1794622013  Driving Layup Shot
219671  255       2      1.8          60          53  1794622020  Lost Ball Turnover
raw tape +-3s of fill:
                  ts  yes_price       size   tby
11886927  1794622031       0.99   1.010100  True
11886928  1794622033       0.99  38.959999  True
```

```
{"typ": "1h_total", "market_id": 1564982, "slug": "", "line": 111.5, "yes_team": NaN, "side": "YES", "p_model": 1.0, "limit": 0.995, "sig_ts": 1773369414, "fill_ts": 1773369417, "fill_px": 0.9900000095367432, "print_size": 35.0, "shares": 17.5, "yes_final": 1.0, "pnl": 0.17499983310699463}
ESPN plays around the signal state:
       seq  period  clock_s  home_score  away_score          wc          type_text
43984  210       2     27.1          54          56  1773369393  Defensive Rebound
43985  211       2     20.3          56          56  1773369399   Pullup Jump Shot
43986  212       2      3.4          56          56  1773369423      Personal Foul
raw tape +-3s of fill:
                 ts  yes_price   size   tby
1941429  1773369417       0.99  35.00  True
1941430  1773369417       0.99   5.00  True
1941431  1773369417       0.99   9.15  True
1941432  1773369417       0.99   5.00  True
1941433  1773369417       0.99   5.00  True
1941434  1773369417       0.99  35.00  True
```

```
{"typ": "1h_total", "market_id": 6530423, "slug": "", "line": 100.5, "yes_team": NaN, "side": "YES", "p_model": 1.0, "limit": 0.995, "sig_ts": 1793568858, "fill_ts": 1793568876, "fill_px": 0.8399999737739563, "print_size": 31.0, "shares": 15.5, "yes_final": 1.0, "pnl": 2.375840392682553}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc           type_text
275373  378       4    652.0          79          79  1793568837  Lost Ball Turnover
275374  379       4    646.0          79          79  1793568843  Running Layup Shot
275375  380       4    646.0          79          79  1793568843   Offensive Rebound
raw tape +-3s of fill:
                  ts  yes_price  size   tby
10833375  1793568876       0.84  31.0  True
```

```
{"typ": "total", "market_id": 1885039, "slug": "", "line": 256.5, "yes_team": NaN, "side": "YES", "p_model": 1.0, "limit": 0.995, "sig_ts": 1775441311, "fill_ts": 1775441327, "fill_px": 0.9900000095367432, "print_size": 20.0, "shares": 10.0, "yes_final": 1.0, "pnl": 0.09702990743637088}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc              type_text
130869  490       4     26.6         132         124  1775441296    Free Throw - 1 of 2
130870  491       4     26.6         133         124  1775441296    Free Throw - 2 of 2
130871  492       4     17.3         133         124  1775441324  Pullup Bank Jump Shot
raw tape +-3s of fill:
                 ts  yes_price  size   tby
5048267  1775441327       0.99  20.0  True
5048268  1775441327       0.99   5.0  True
5048269  1775441327       0.98   5.0  True
5048270  1775441327       0.98   5.0  True
```

```
{"typ": "total", "market_id": 1783840, "slug": "", "line": 213.5, "yes_team": NaN, "side": "YES", "p_model": 1.0, "limit": 0.995, "sig_ts": 1774830040, "fill_ts": 1774830046, "fill_px": 0.9900000095367432, "print_size": 5.0, "shares": 2.5, "yes_final": 1.0, "pnl": 0.02499997615814209}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc           type_text
104142  459       4     22.6         116          97  1774830022   Offensive Rebound
104143  460       4     22.6         116          99  1774830025  Layup Shot Putback
104144  461       4      5.2         116          99  1774830043  Lost Ball Turnover
raw tape +-3s of fill:
                 ts  yes_price   size   tby
4186557  1774830046       0.99   5.00  True
4186558  1774830046       0.99  35.00  True
4186559  1774830046       0.98   5.58  True
4186560  1774830046       0.99  15.00  True
4186561  1774830046       0.99   5.00  True
4186562  1774830046       0.98   5.00  True
4186563  1774830046       0.99  30.00  True
```

```
{"typ": "total", "market_id": 5909371, "slug": "", "line": 231.5, "yes_team": NaN, "side": "YES", "p_model": 1.0, "limit": 0.995, "sig_ts": 1792644011, "fill_ts": 1792644012, "fill_px": 0.800000011920929, "print_size": 86.0, "shares": 43.0, "yes_final": 1.0, "pnl": 8.599999487400055}
ESPN plays around the signal state:
        seq  period  clock_s  home_score  away_score          wc            type_text
206388  496       4     63.0         130         101  1792643988    Defensive Rebound
206389  497       4     55.9         130         103  1792643996   Running Layup Shot
206390  498       4     30.0         130         103  1792644025  Fade Away Jump Shot
raw tape +-3s of fill:
                 ts  yes_price   size    tby
9064624  1792644011       0.78   31.0  False
9064625  1792644012       0.80   86.0   True
9064626  1792644012       0.79  100.0   True
9064627  1792644014       0.79   24.0   True
9064628  1792644014       0.78   10.0   True
9064629  1792644015       0.74   24.0   True
```
