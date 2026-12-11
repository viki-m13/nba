# LIVE_NIGHT1 - paper-only live recorder, NBA night of 2026-12-10/11 (UTC)

Paper only: no orders were placed, no wallet/keys used.  Public read-only endpoints: Gamma, CLOB market websocket, Polymarket sports websocket, ESPN summary.

## 1. Coverage

- Games: 13; markets recorded (moneyline, every spread rung, every total rung, 1H moneyline/spread/total): 1349; tokens: 2698
- Markets by type: 1h_moneyline=13, 1h_spread=254, 1h_total=232, moneyline=13, spread=434, total=403
- Recorder counters at last status write: `{"clob": 35536351, "tob": 13265958, "sports": 7907, "sports_nba": 1868, "espn_plays": 6384, "polls": 15103, "signals": 15750, "jumps": 1739, "reconnects": 52, "errors": 0}`
- CLOB WS: 57,827,390 messages from 2026-12-11 01:43:07.522000 to 2026-12-11 05:50:09.054000 UTC; gaps > 30 s: 0
- Data on disk: 8011 MB

## 2. ESPN feed lag

- The first poll of each game after the (re)start is excluded from lag statistics (it contains a backlog of already-old plays).
- ESPN plays recorded: 4,414 over 13 games; summary polls: 26,653 (every ~2.5 s per live game)
- Lag = our receive time minus the play's ESPN `wallclock` (wallclock has 1 s resolution in most plays). Quantiles (s): {"p10": 23.78, "p25": 27.54, "p50": 33.54, "p75": 44.33, "p90": 56.16, "p99": 176.49}
- Same for scoring plays only (s): {"p10": 26.43, "p25": 31.38, "p50": 37.98, "p75": 45.35, "p90": 51.42, "p99": 77.32} (n=994)
- HTTP `Age` header present on 0% of polls.

## 3. Did the book move before our ESPN feed reported the play?

For 430 scoring plays where the home-moneyline mid moved >= 2c within 25 s of the ESPN wallclock, time at which the mid first covers half of that move:

- relative to ESPN wallclock (s): {"p10": -3.09, "p25": 0.25, "p50": 2.2, "p75": 4.83, "p90": 13.9, "p99": 23.04}
- relative to OUR ESPN receive time (s; negative = book moved BEFORE we saw the play): {"p10": -50.94, "p25": -42.86, "p50": -34.25, "p75": -26.67, "p90": -20.66, "p99": -5.77}
- Share of plays where the book had already covered half the move before our feed received the play: 100%

## 4. Paper trader: lock-harvest signals

- 2128 signals from each game's first poll after the restart were excluded (stale-backlog states).
- 10414 one-half-market signals logged before 03:04 UTC were excluded: a bug in the live 1H-done flag (NaN halftime score) produced false 'exact' 1H signals until it was fixed and the recorder restarted at 03:04 UTC.
- Signals logged: 23,871 (1141 distinct markets, 13 games); resolved: 100%
- Signal = ESPN play whose model probability for a side is above the config's p_min (C1_LOCK_NONML p>=0.97, edge 1c, types total/spread/1H; C2 p>=0.95 edge 2c incl. moneyline; C3 exact-only p>=0.99 edge 0.5c).  Limit = p - edge (cap 0.99).  Repeat signals on the same market-side are throttled (>=20 s apart, max 8, stop after the first fill at +0).

| mtype | C1 | C2 | C3 |
|---|---|---|---|
| 1h_moneyline | 54 | 54 | 54 |
| 1h_spread | 1184 | 1198 | 1198 |
| 1h_total | 1073 | 1101 | 1101 |
| moneyline | 0 | 115 | 14 |
| spread | 3608 | 4155 | 466 |
| total | 2986 | 3697 | 1813 |

### Paper fills by execution delay after our ESPN receive time (cap $50/fill, real per-market fee, one fill per market-side, resolved only)

| cfg | off | signals | with_ask | fillable | fills_dedup | usd | avg_px | win | pnl_usd | pnl_c_per_sh | med_depth_usd |
|---|---|---|---|---|---|---|---|---|---|---|---|
| C1 | 0 | 8923 | 2908 | 105 | 100 | 4638.890 | 0.268 | 0.880 | -332.091 | -1.920 | 1178.880 |
| C1 | 250ms | 8923 | 2891 | 108 | 100 | 4643.790 | 0.268 | 0.880 | -331.126 | -1.914 | 1140.750 |
| C1 | 1s | 8923 | 2878 | 112 | 101 | 4718.890 | 0.274 | 0.881 | -326.855 | -1.897 | 1084.930 |
| C1 | 3s | 8923 | 2880 | 108 | 94 | 4531.858 | 0.262 | 0.883 | -286.077 | -1.654 | 1210.775 |
| C1 | 15s | 8921 | 2790 | 122 | 97 | 4689.710 | 0.247 | 0.856 | -475.283 | -2.507 | 1010.560 |
| C1 | wc+16s | 8923 | 2908 | 106 | 100 | 4638.890 | 0.268 | 0.880 | -332.091 | -1.920 | 1174.080 |
| C2 | 0 | 10340 | 4775 | 293 | 120 | 5699.328 | 0.308 | 0.842 | -487.772 | -2.637 | 1329.470 |
| C2 | 250ms | 10340 | 4754 | 295 | 121 | 5672.218 | 0.307 | 0.860 | -372.927 | -2.018 | 1376.360 |
| C2 | 1s | 10340 | 4743 | 298 | 117 | 5515.398 | 0.289 | 0.863 | -348.094 | -1.826 | 1373.040 |
| C2 | 3s | 10340 | 4735 | 303 | 122 | 5901.888 | 0.303 | 0.852 | -443.729 | -2.275 | 1318.820 |
| C2 | 15s | 10338 | 4661 | 326 | 130 | 6261.110 | 0.301 | 0.838 | -545.881 | -2.622 | 1316.620 |
| C2 | wc+16s | 10340 | 4773 | 292 | 119 | 5649.328 | 0.306 | 0.849 | -437.561 | -2.372 | 1352.915 |
| C3 | 0 | 4652 | 75 | 52 | 13 | 559.230 | 0.009 | 0.385 | -315.451 | -0.501 | 29348.660 |
| C3 | 250ms | 4652 | 75 | 52 | 13 | 559.230 | 0.009 | 0.385 | -315.254 | -0.501 | 29348.660 |
| C3 | 1s | 4652 | 75 | 52 | 13 | 559.230 | 0.009 | 0.385 | -315.154 | -0.502 | 29348.660 |
| C3 | 3s | 4652 | 74 | 52 | 13 | 515.170 | 0.008 | 0.385 | -315.280 | -0.500 | 29348.660 |
| C3 | 15s | 4652 | 70 | 48 | 12 | 551.310 | 0.009 | 0.333 | -354.904 | -0.550 | 76076.190 |
| C3 | wc+16s | 4652 | 75 | 52 | 13 | 559.230 | 0.009 | 0.385 | -315.451 | -0.501 | 29348.660 |

- Prints captured (last_trade_price events): 35,309

### Backtest fill model applied to the same signals (prints from our own CLOB log)

| cfg | model | fills | usd | avg_px | win | pnl_usd | pnl_c_per_sh |
|---|---|---|---|---|---|---|---|
| C1 | backtest-style (first print >= wallclock+16s) | 9 | 203.749 | 0.956 | 0.889 | -42.621 | -19.999 |
| C2 | backtest-style (first print >= wallclock+16s) | 23 | 614.390 | 0.880 | 0.913 | -6.784 | -0.971 |
| C3 | backtest-style (first print >= wallclock+16s) | 6 | 66.813 | 0.905 | 0.833 | 3.513 | 4.760 |

### Paired: C1 signals the backtest model fills (9), price paid by backtest model vs ask visible to a millisecond trader

- backtest-model avg fill px 0.950; best ask at +0: 0.960, at +1s: 0.961, at +15s: 0.965
- share where an ask <= limit existed at +0 / +1s / +15s: 56% / 56% / 56%
- ask(+0) - backtest px: {"p10": 0.0, "p25": 0.0, "p50": 0.008, "p75": 0.02, "p90": 0.024, "p99": 0.038}

- C1 signals fillable at +0 that the backtest model does NOT fill (no qualifying print within 20 s of wallclock+16 s): 94 of 100; their paper P&L at +0: $-348.58 on $4338.89

## 4b. Hand-check of C3 (exact-state) signals end to end

- `7698597_0_C3_477` nba-nop-bkn-2026-12-10: **Pelicans vs. Nets: O/U 228.5** (YES token = 'Over', NO token = 'Under').  Play: "Julius Randle makes layup", period 5, clock 89s, score home 116 - away 113.  Model P(side) = 1.000 (exact=True), side = YES token (id matches market: True), best ask at +0 = 0.999 (size 10.0), limit 0.99.  Gamma yes_final = 1.0 -> side wins = 1.0.
- `7714872_1_C3_511` nba-min-sac-2026-12-10: **Spread: Kings (-2.5)** (YES token = 'Kings', NO token = 'Timberwolves').  Play: "End of Game", period 4, clock 0s, score home 109 - away 108.  Model P(side) = 1.000 (exact=True), side = NO token (id matches market: True), best ask at +0 = 0.001 (size 103247.1), limit 0.99.  Gamma yes_final = 1.0 -> side wins = 0.0.
- `7723876_0_C3_221` nba-min-sac-2026-12-10: **Timberwolves vs. Kings: 1H O/U 99.5** (YES token = 'Over', NO token = 'Under').  Play: "Terrence Shannon Jr. makes 26-foot three point jumper", period 2, clock 91s, score home 49 - away 51.  Model P(side) = 1.000 (exact=True), side = YES token (id matches market: True), best ask at +0 = 0.988 (size 20.0), limit 0.99.  Gamma yes_final = 1.0 -> side wins = 1.0.
- **Bug example (pre-fix, excluded from results)**: nba-nop-bkn-2026-12-10 Pelicans vs. Nets: 1H O/U 104.5; play period 2 clock 0s score 53-53; the model said P(side)=1.0 (exact) but the book asked 0.01 and Gamma resolved yes_final=1.0.  Cause: the live frame left the halftime score NaN until a period-3 play existed, so every 'exact 1H' comparison evaluated False and flipped the signal to the opposite token.  Token/outcome orientation (YES=outcome[0]) was verified correct in the examples above.

## 5. Cross-market lag inside the same game (Polymarket data only)

- Jump definition: moneyline YES mid, or the spread rung closest to 50%, moves >= 3c within 1 s (families: full-game margin ladder [moneyline + spreads], full-game totals, 1H margin, 1H totals; 4 s hold-off per family). Detected 3089 jumps in 13 games.
- Implied value of an alt rung after a jump: ladder fitted pre-jump by probit regression (mean mu, sigma), driver rung's new mid fixes mu', rung implied = its own pre-jump mid + [Phi((mu'-thr)/sigma) - Phi((mu-thr)/sigma)] (keeps each rung's idiosyncratic price).  This is an approximation (normal margin/total distribution).

| fam | drv_type | jumps | med_abs_move | med_sigma | med_fit_rms |
|---|---|---|---|---|---|
| m | moneyline | 309 | 0.033 | 5.954 | 0.088 |
| m | spread | 939 | 0.036 | 8.019 | 0.065 |
| m1 | 1h_moneyline | 56 | 0.045 | 8.492 | 0.129 |
| m1 | 1h_spread | 223 | 0.050 | 8.869 | 0.127 |
| t | total | 1196 | 0.035 | 10.819 | 0.084 |
| t1 | 1h_total | 366 | 0.045 | 8.155 | 0.108 |

### Time until each other rung reprices (>= 50% of the implied move; rungs whose implied move >= 1.5c; n=30859)

- latency from the jump-detection time (ms; negative = rung moved before the driver crossed our threshold): {"p10": -345, "p25": 25, "p50": 1618, "p75": 15577, "p90": 119715, "p99": 1028392}
- never repriced (>=50%) in the recorded tail: 8%; within 100 ms 26%; within 500 ms 35%; within 1 s 41%; within 3 s 53%; within 10 s 65%

| fam | count | mean | std | min | 50% | 90% | max |
|---|---|---|---|---|---|---|---|
| m | 12495.000 | 42569.397 | 184993.673 | -997.000 | 835.000 | 55895.600 | 3671333.000 |
| m1 | 1968.000 | 85369.473 | 239706.777 | -997.000 | 7519.000 | 221286.700 | 3616848.000 |
| t | 11641.000 | 64096.993 | 269733.428 | -998.000 | 1769.000 | 146781.000 | 7873939.000 |
| t1 | 2221.000 | 89551.227 | 255742.755 | -999.000 | 7210.000 | 215614.000 | 3257295.000 |

### Stale asks remaining after a jump (ask + fee <= implied value; depth = all ask levels with ask+fee <= implied - 1c)

| offset_ms | jumps | rung_sides_ask_below_implied | rung_sides_ge_1c_edge | jumps_with_any | median_depth_usd_per_jump | mean_depth_usd_per_jump | p90_depth_usd_per_jump | avg_edge_c |
|---|---|---|---|---|---|---|---|---|
| 100 | 3089 | 16488 | 7405 | 1797 | 5.700 | 2125.570 | 2568.548 | 4.234 |
| 500 | 3088 | 17265 | 7694 | 1856 | 10.000 | 2234.982 | 3134.855 | 4.216 |
| 1000 | 3088 | 18035 | 8061 | 1904 | 13.350 | 2308.490 | 3397.017 | 4.171 |
| 3000 | 3087 | 20839 | 9462 | 2069 | 48.330 | 2783.388 | 5036.972 | 4.137 |
| 10000 | 3082 | 25550 | 12383 | 2242 | 232.680 | 4468.850 | 9474.249 | 4.333 |

### Paper trade: after a jump, buy alt rungs with ask + fee <= implied - 1c (walk the book, $50 cap per rung-side per jump); P&L at resolution

(`midrange` = only rungs whose implied value is 0.15-0.85 and ask >= 10c, i.e. excluding the far tails where the normal approximation is poor.)

| rungs | offset_ms | which | fills | usd | avg_px | avg_implied_v | win | pnl_usd | pnl_c_per_sh |
|---|---|---|---|---|---|---|---|---|---|
| all | 100 | all fills | 7405 | 220163.556 | 0.021 | 0.077 | 0.013 | -89139.141 | -0.831 |
| all | 100 | first fill per market-side | 1084 | 35692.514 | 0.101 | 0.125 | 0.079 | -8543.562 | -2.421 |
| all | 500 | all fills | 7694 | 235618.877 | 0.022 | 0.078 | 0.013 | -95712.055 | -0.881 |
| all | 500 | first fill per market-side | 1109 | 37691.565 | 0.102 | 0.127 | 0.085 | -7384.999 | -2.003 |
| all | 1000 | all fills | 8061 | 250607.555 | 0.023 | 0.078 | 0.014 | -98619.979 | -0.899 |
| all | 1000 | first fill per market-side | 1147 | 39242.422 | 0.115 | 0.140 | 0.101 | -5475.630 | -1.599 |
| all | 3000 | all fills | 9462 | 314680.021 | 0.028 | 0.082 | 0.018 | -112690.505 | -0.988 |
| all | 3000 | first fill per market-side | 1246 | 46223.361 | 0.133 | 0.163 | 0.127 | -3524.560 | -1.018 |
| all | 10000 | all fills | 12383 | 452333.744 | 0.037 | 0.092 | 0.028 | -123383.524 | -0.999 |
| all | 10000 | first fill per market-side | 1419 | 57703.117 | 0.185 | 0.214 | 0.173 | -5225.370 | -1.675 |
| midrange | 100 | all fills | 3069 | 117483.849 | 0.347 | 0.397 | 0.257 | -33535.856 | -9.900 |
| midrange | 100 | first fill per market-side | 728 | 26624.840 | 0.354 | 0.393 | 0.289 | -5558.607 | -7.387 |
| midrange | 500 | all fills | 3264 | 128474.824 | 0.349 | 0.398 | 0.254 | -38489.570 | -10.459 |
| midrange | 500 | first fill per market-side | 753 | 28518.796 | 0.349 | 0.388 | 0.300 | -4732.767 | -5.790 |
| midrange | 1000 | all fills | 3507 | 138583.339 | 0.349 | 0.398 | 0.252 | -41941.939 | -10.554 |
| midrange | 1000 | first fill per market-side | 791 | 29772.956 | 0.342 | 0.381 | 0.293 | -5109.356 | -5.870 |
| midrange | 3000 | all fills | 4491 | 185778.775 | 0.345 | 0.393 | 0.259 | -51346.940 | -9.540 |
| midrange | 3000 | first fill per market-side | 854 | 34956.317 | 0.342 | 0.381 | 0.303 | -4923.199 | -4.811 |
| midrange | 10000 | all fills | 6590 | 291268.643 | 0.342 | 0.391 | 0.281 | -60029.472 | -7.050 |
| midrange | 10000 | first fill per market-side | 1032 | 45756.246 | 0.347 | 0.386 | 0.319 | -4916.802 | -3.731 |

### Really stale or correctly priced? (fills at +1 s, classified by whether the market later moved up to our implied value)

| cls | n | n_resolved | win_rate | mean_implied | mean_ask |
|---|---|---|---|---|---|
| no ask at +10s | 23 | 23 | 0.826 | 0.836 | 0.793 |
| repriced (ask reached implied-1c within 10 s) | 1191 | 1191 | 0.379 | 0.502 | 0.469 |
| stayed cheap (ask < implied-1c at +10 s) | 6847 | 6847 | 0.257 | 0.348 | 0.304 |

## 6. Polymarket sports score feed (wss://sports-api.polymarket.com/ws)

- Endpoint `wss://sports-api.polymarket.com/ws` needs no subscription message; it pushes JSON for all sports (NBA rows have `leagueAbbreviation=nba`, `gameId` = the Gamma event gameId, `homeTeam`, `awayTeam`, `status`, `score` "a-b", `period` (Q1..Q4/End Qn/HT/FT), `elapsed` (clock mm:ss, often empty), `live`, `ended`).
- NBA messages captured: 3,194 for 13 games.  Sample:
```
{"gameId": 20025112, "leagueAbbreviation": "nba", "homeTeam": "MIA", "awayTeam": "CLE", "status": "InProgress", "score": "42-69", "elapsed": "", "period": "HT", "live": true, "ended": false, "_recv": 1796953387076}
{"gameId": 20025122, "leagueAbbreviation": "nba", "homeTeam": "DAL", "awayTeam": "POR", "status": "InProgress", "score": "39-41", "elapsed": "", "period": "End Q1", "live": true, "ended": false, "_recv": 1796953387076}
```

