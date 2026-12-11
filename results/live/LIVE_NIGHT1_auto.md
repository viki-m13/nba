# LIVE_NIGHT1 - paper-only live recorder, NBA night of 2026-12-10/11 (UTC)

Paper only: no orders were placed, no wallet/keys used.  Public read-only endpoints: Gamma, CLOB market websocket, Polymarket sports websocket, ESPN summary.

## 1. Coverage

- Games: 13; markets recorded (moneyline, every spread rung, every total rung, 1H moneyline/spread/total): 1349; tokens: 2698
- Markets by type: 1h_moneyline=13, 1h_spread=254, 1h_total=232, moneyline=13, spread=434, total=403
- Recorder counters at last status write: `{"clob": 18677781, "tob": 6971645, "sports": 5348, "sports_nba": 1118, "espn_plays": 3765, "polls": 9352, "signals": 14443, "jumps": 1149, "reconnects": 11, "errors": 0}`
- CLOB WS: 22,083,712 messages from 2026-12-11 01:43:07.522000 to 2026-12-11 03:01:31.521000 UTC; gaps > 30 s: 0
- Data on disk: 3074 MB

## 2. ESPN feed lag

- The first poll of each game after the (re)start is excluded from lag statistics (it contains a backlog of already-old plays).
- ESPN plays recorded: 1,862 over 9 games; summary polls: 11,312 (every ~2.5 s per live game)
- Lag = our receive time minus the play's ESPN `wallclock` (wallclock has 1 s resolution in most plays). Quantiles (s): {"p10": 24.39, "p25": 28.16, "p50": 34.55, "p75": 46.48, "p90": 62.52, "p99": 188.61}
- Same for scoring plays only (s): {"p10": 27.27, "p25": 31.66, "p50": 38.32, "p75": 46.18, "p90": 52.51, "p99": 94.16} (n=414)
- HTTP `Age` header present on 0% of polls.

## 3. Did the book move before our ESPN feed reported the play?

For 199 scoring plays where the home-moneyline mid moved >= 2c within 25 s of the ESPN wallclock, time at which the mid first covers half of that move:

- relative to ESPN wallclock (s): {"p10": -3.37, "p25": 0.1, "p50": 1.98, "p75": 4.14, "p90": 13.96, "p99": 22.8}
- relative to OUR ESPN receive time (s; negative = book moved BEFORE we saw the play): {"p10": -53.41, "p25": -44.96, "p50": -34.56, "p75": -27.53, "p90": -20.96, "p99": -8.88}
- Share of plays where the book had already covered half the move before our feed received the play: 100%

## 4. Paper trader: lock-harvest signals

- 743 signals from each game's first poll after the restart were excluded (stale-backlog states).
- Signals logged: 19,824 (800 distinct markets, 9 games); resolved: 83%
- Signal = ESPN play whose model probability for a side is above the config's p_min (C1_LOCK_NONML p>=0.97, edge 1c, types total/spread/1H; C2 p>=0.95 edge 2c incl. moneyline; C3 exact-only p>=0.99 edge 0.5c).  Limit = p - edge (cap 0.99).  Repeat signals on the same market-side are throttled (>=20 s apart, max 8, stop after the first fill at +0).

| mtype | C1 | C2 | C3 |
|---|---|---|---|
| 1h_moneyline | 72 | 73 | 73 |
| 1h_spread | 1824 | 1834 | 1834 |
| 1h_total | 1704 | 1728 | 1728 |
| moneyline | 0 | 49 | 6 |
| spread | 2087 | 2392 | 199 |
| total | 1597 | 2090 | 534 |

### Paper fills by execution delay after our ESPN receive time (cap $50/fill, real per-market fee, one fill per market-side, resolved only)

| cfg | off | signals | with_ask | fillable | fills_dedup | usd | avg_px | win | pnl_usd | pnl_c_per_sh | med_depth_usd |
|---|---|---|---|---|---|---|---|---|---|---|---|
| C1 | 0 | 7310 | 1758 | 88 | 62 | 2787.501 | 0.056 | 0.589 | -1106.474 | -2.233 | 1751.835 |
| C1 | 250ms | 7310 | 1748 | 90 | 61 | 2737.501 | 0.057 | 0.582 | -1109.433 | -2.304 | 1724.005 |
| C1 | 1s | 7310 | 1739 | 96 | 62 | 2787.691 | 0.059 | 0.589 | -1108.430 | -2.336 | 1579.710 |
| C1 | 3s | 7310 | 1729 | 93 | 58 | 2671.478 | 0.058 | 0.560 | -1112.674 | -2.422 | 1687.680 |
| C1 | 15s | 7306 | 1677 | 105 | 59 | 2836.660 | 0.057 | 0.568 | -1245.057 | -2.507 | 1712.150 |
| C1 | wc+16s | 7310 | 1757 | 89 | 62 | 2787.501 | 0.056 | 0.589 | -1106.474 | -2.233 | 1736.330 |
| C2 | 0 | 8196 | 2808 | 176 | 65 | 2989.162 | 0.060 | 0.562 | -1150.883 | -2.309 | 1710.240 |
| C2 | 250ms | 8196 | 2798 | 177 | 65 | 2990.662 | 0.062 | 0.577 | -1083.419 | -2.234 | 1726.490 |
| C2 | 1s | 8196 | 2785 | 179 | 63 | 2900.062 | 0.061 | 0.579 | -1034.322 | -2.171 | 1724.100 |
| C2 | 3s | 8196 | 2768 | 178 | 64 | 2985.716 | 0.064 | 0.570 | -1100.673 | -2.375 | 1731.460 |
| C2 | 15s | 8192 | 2743 | 197 | 67 | 3268.120 | 0.065 | 0.560 | -1370.532 | -2.731 | 1808.870 |
| C2 | wc+16s | 8196 | 2806 | 175 | 64 | 2939.162 | 0.059 | 0.570 | -1100.672 | -2.211 | 1714.460 |
| C3 | 0 | 4374 | 77 | 76 | 26 | 1134.051 | 0.024 | 0.019 | -1176.530 | -2.460 | 11659.405 |
| C3 | 250ms | 4374 | 77 | 76 | 26 | 1134.051 | 0.024 | 0.019 | -1176.497 | -2.532 | 11659.405 |
| C3 | 1s | 4374 | 77 | 76 | 26 | 1134.051 | 0.025 | 0.019 | -1176.497 | -2.573 | 11659.405 |
| C3 | 3s | 4374 | 77 | 76 | 26 | 1134.051 | 0.026 | 0.019 | -1176.718 | -2.654 | 12034.240 |
| C3 | 15s | 4374 | 76 | 76 | 26 | 1258.820 | 0.026 | 0.019 | -1307.228 | -2.723 | 25152.070 |
| C3 | wc+16s | 4374 | 77 | 76 | 26 | 1134.051 | 0.024 | 0.019 | -1176.530 | -2.460 | 11659.405 |

- Prints captured (last_trade_price events): 13,987

### Backtest fill model applied to the same signals (prints from our own CLOB log)

| cfg | model | fills | usd | avg_px | win | pnl_usd | pnl_c_per_sh |
|---|---|---|---|---|---|---|---|
| C1 | backtest-style (first print >= wallclock+16s) | 1 | 3.335 | 0.950 | 1.000 | 0.167 | 4.763 |
| C2 | backtest-style (first print >= wallclock+16s) | 5 | 112.265 | 0.934 | 0.800 | 4.805 | 3.999 |
| C3 | backtest-style (first print >= wallclock+16s) | 0 | 0.000 | nan | nan | 0.000 | nan |

### Paired: C1 signals the backtest model fills (1), price paid by backtest model vs ask visible to a millisecond trader

- backtest-model avg fill px 0.950; best ask at +0: 0.950, at +1s: 0.950, at +15s: 0.950
- share where an ask <= limit existed at +0 / +1s / +15s: 100% / 100% / 100%
- ask(+0) - backtest px: {"p10": 0.0, "p25": 0.0, "p50": 0.0, "p75": 0.0, "p90": 0.0, "p99": 0.0}

- C1 signals fillable at +0 that the backtest model does NOT fill (no qualifying print within 20 s of wallclock+16 s): 61 of 62; their paper P&L at +0: $-1108.98 on $2737.50

## 5. Cross-market lag inside the same game (Polymarket data only)

- Jump definition: moneyline YES mid, or the spread rung closest to 50%, moves >= 3c within 1 s (families: full-game margin ladder [moneyline + spreads], full-game totals, 1H margin, 1H totals; 4 s hold-off per family). Detected 1339 jumps in 10 games.
- Implied value of an alt rung after a jump: ladder fitted pre-jump by probit regression (mean mu, sigma), driver rung's new mid fixes mu', rung implied = its own pre-jump mid + [Phi((mu'-thr)/sigma) - Phi((mu-thr)/sigma)] (keeps each rung's idiosyncratic price).  This is an approximation (normal margin/total distribution).

| fam | drv_type | jumps | med_abs_move | med_sigma | med_fit_rms |
|---|---|---|---|---|---|
| m | moneyline | 232 | 0.035 | 5.748 | 0.089 |
| m | spread | 361 | 0.040 | 8.098 | 0.067 |
| m1 | 1h_moneyline | 23 | 0.045 | 8.555 | 0.109 |
| m1 | 1h_spread | 79 | 0.050 | 7.918 | 0.131 |
| t | total | 534 | 0.035 | 11.149 | 0.128 |
| t1 | 1h_total | 110 | 0.045 | 6.843 | 0.107 |

### Time until each other rung reprices (>= 50% of the implied move; rungs whose implied move >= 1.5c; n=13613)

- latency from the jump-detection time (ms; negative = rung moved before the driver crossed our threshold): {"p10": -272, "p25": 116, "p50": 2733, "p75": 22735, "p90": 167737, "p99": 904982}
- never repriced (>=50%) in the recorded tail: 12%; within 100 ms 21%; within 500 ms 29%; within 1 s 34%; within 3 s 45%; within 10 s 58%

| fam | count | mean | std | min | 50% | 90% | max |
|---|---|---|---|---|---|---|---|
| m | 5209.000 | 36102.915 | 135405.393 | -997.000 | 1444.000 | 61339.400 | 1843211.000 |
| m1 | 744.000 | 71159.733 | 172890.747 | -997.000 | 5371.000 | 210708.600 | 2231715.000 |
| t | 5348.000 | 77286.932 | 201019.510 | -992.000 | 3824.000 | 259398.900 | 3253557.000 |
| t1 | 674.000 | 74791.708 | 207858.390 | -999.000 | 6264.000 | 197905.700 | 1747072.000 |

### Stale asks remaining after a jump (ask + fee <= implied value; depth = all ask levels with ask+fee <= implied - 1c)

| offset_ms | jumps | rung_sides_ask_below_implied | rung_sides_ge_1c_edge | jumps_with_any | median_depth_usd_per_jump | mean_depth_usd_per_jump | p90_depth_usd_per_jump | avg_edge_c |
|---|---|---|---|---|---|---|---|---|
| 100 | 1339 | 6377 | 3279 | 756 | 4.200 | 3133.356 | 3838.024 | 4.702 |
| 500 | 1339 | 6694 | 3423 | 781 | 8.700 | 3257.064 | 4400.888 | 4.687 |
| 1000 | 1339 | 6972 | 3585 | 802 | 13.000 | 3351.813 | 5022.460 | 4.650 |
| 3000 | 1337 | 8024 | 4159 | 881 | 66.980 | 3829.239 | 7065.684 | 4.536 |
| 10000 | 1333 | 9878 | 5303 | 970 | 313.650 | 5899.803 | 11797.228 | 4.781 |

### Paper trade: after a jump, buy alt rungs with ask + fee <= implied - 1c (walk the book, $50 cap per rung-side per jump); P&L at resolution

| offset_ms | which | fills | usd | avg_px | avg_implied_v | win | pnl_usd | pnl_c_per_sh |
|---|---|---|---|---|---|---|---|---|
| 100 | all fills | 2303 | 75093.734 | 0.037 | 0.101 | 0.028 | -19189.734 | -0.940 |
| 100 | first fill per market-side | 327 | 10716.930 | 0.147 | 0.174 | 0.107 | -3134.507 | -4.285 |
| 500 | all fills | 2362 | 78194.598 | 0.038 | 0.101 | 0.029 | -19467.111 | -0.939 |
| 500 | first fill per market-side | 331 | 11182.915 | 0.141 | 0.168 | 0.117 | -2208.552 | -2.784 |
| 1000 | all fills | 2430 | 80644.688 | 0.039 | 0.102 | 0.030 | -19665.320 | -0.948 |
| 1000 | first fill per market-side | 338 | 11134.428 | 0.154 | 0.180 | 0.119 | -2789.544 | -3.856 |
| 3000 | all fills | 2721 | 95329.192 | 0.043 | 0.105 | 0.035 | -20926.282 | -0.946 |
| 3000 | first fill per market-side | 358 | 12568.745 | 0.152 | 0.182 | 0.126 | -2488.870 | -3.000 |
| 10000 | all fills | 3188 | 117693.748 | 0.047 | 0.111 | 0.040 | -22686.502 | -0.914 |
| 10000 | first fill per market-side | 398 | 15478.199 | 0.165 | 0.195 | 0.141 | -2581.972 | -2.746 |

### Really stale or correctly priced? (fills at +1 s, classified by whether the market later moved up to our implied value)

| cls | n | n_resolved | win_rate | mean_implied | mean_ask |
|---|---|---|---|---|---|
| no ask at +10s | 7 | 6 | 0.833 | 0.875 | 0.837 |
| repriced (ask reached implied-1c within 10 s) | 587 | 396 | 0.455 | 0.521 | 0.487 |
| stayed cheap (ask < implied-1c at +10 s) | 2991 | 2028 | 0.365 | 0.433 | 0.385 |

## 6. Polymarket sports score feed (wss://sports-api.polymarket.com/ws)

- Endpoint `wss://sports-api.polymarket.com/ws` needs no subscription message; it pushes JSON for all sports (NBA rows have `leagueAbbreviation=nba`, `gameId` = the Gamma event gameId, `homeTeam`, `awayTeam`, `status`, `score` "a-b", `period` (Q1..Q4/End Qn/HT/FT), `elapsed` (clock mm:ss, often empty), `live`, `ended`).
- NBA messages captured: 1,320 for 9 games.  Sample:
```
{"gameId": 20025112, "leagueAbbreviation": "nba", "homeTeam": "MIA", "awayTeam": "CLE", "status": "InProgress", "score": "42-69", "elapsed": "", "period": "HT", "live": true, "ended": false, "_recv": 1796953387076}
{"gameId": 20025122, "leagueAbbreviation": "nba", "homeTeam": "DAL", "awayTeam": "POR", "status": "InProgress", "score": "39-41", "elapsed": "", "period": "End Q1", "live": true, "ended": false, "_recv": 1796953387076}
```

