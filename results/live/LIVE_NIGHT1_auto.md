# LIVE_NIGHT1 - paper-only live recorder, NBA night of 2026-12-10/11 (UTC)

Paper only: no orders were placed, no wallet/keys used.  Public read-only endpoints: Gamma, CLOB market websocket, Polymarket sports websocket, ESPN summary.

## 1. Coverage

- Games: 13; markets recorded (moneyline, every spread rung, every total rung, 1H moneyline/spread/total): 1349; tokens: 2698
- Markets by type: 1h_moneyline=13, 1h_spread=254, 1h_total=232, moneyline=13, spread=434, total=403
- Recorder counters at last status write: `{"clob": 439052, "tob": 160214, "sports": 188, "sports_nba": 30, "espn_plays": 1995, "polls": 229, "signals": 2052, "jumps": 12, "reconnects": 0, "errors": 0}`
- CLOB WS: 438,924 messages from 2026-12-11 01:43:07.522000 to 2026-12-11 01:44:30.896000 UTC; gaps > 30 s: 0
- Data on disk: 65 MB

## 2. ESPN feed lag

- The first poll of each game after the (re)start is excluded from lag statistics (it contains a backlog of already-old plays).
- ESPN plays recorded: 44 over 6 games; summary polls: 242 (every ~2.5 s per live game)
- Lag = our receive time minus the play's ESPN `wallclock` (wallclock has 1 s resolution in most plays). Quantiles (s): {"p10": 23.94, "p25": 25.93, "p50": 35.07, "p75": 49.73, "p90": 57.95, "p99": 71.74}
- Same for scoring plays only (s): {"p10": 26.46, "p25": 30.65, "p50": 45.0, "p75": 49.3, "p90": 50.93, "p99": 52.03} (n=6)
- HTTP `Age` header present on 0% of polls.

## 3. Did the book move before our ESPN feed reported the play?

For 1 scoring plays where the home-moneyline mid moved >= 2c within 25 s of the ESPN wallclock, time at which the mid first covers half of that move:

- relative to ESPN wallclock (s): {"p10": 11.3, "p25": 11.3, "p50": 11.3, "p75": 11.3, "p90": 11.3, "p99": 11.3}
- relative to OUR ESPN receive time (s; negative = book moved BEFORE we saw the play): {"p10": -15.58, "p25": -15.58, "p50": -15.58, "p75": -15.58, "p90": -15.58, "p99": -15.58}
- Share of plays where the book had already covered half the move before our feed received the play: 100%

## 4. Paper trader: lock-harvest signals

- 743 signals from each game's first poll after the restart were excluded (stale-backlog states).
- Signals logged: 1,454 (313 distinct markets, 6 games); resolved: 0%
- Signal = ESPN play whose model probability for a side is above the config's p_min (C1_LOCK_NONML p>=0.97, edge 1c, types total/spread/1H; C2 p>=0.95 edge 2c incl. moneyline; C3 exact-only p>=0.99 edge 0.5c).  Limit = p - edge (cap 0.99).  Repeat signals on the same market-side are throttled (>=20 s apart, max 8, stop after the first fill at +0).

| mtype | C1 | C2 | C3 |
|---|---|---|---|
| 1h_moneyline | 7 | 7 | 7 |
| 1h_spread | 176 | 176 | 176 |
| 1h_total | 160 | 160 | 160 |
| moneyline | 0 | 2 | 0 |
| spread | 114 | 139 | 0 |
| total | 72 | 98 | 0 |

### Paper fills by execution delay after our ESPN receive time (cap $50/fill, real per-market fee, one fill per market-side, resolved only)

| cfg | off | signals | with_ask | fillable | fills_dedup | usd | avg_px | win | pnl_usd | pnl_c_per_sh | med_depth_usd |
|---|---|---|---|---|---|---|---|---|---|---|---|
| C1 | 0 | 529 | 75 | 3 | 0 | 0.000 | nan | nan | 0.000 | nan | 81609.180 |
| C1 | 250ms | 529 | 75 | 3 | 0 | 0.000 | nan | nan | 0.000 | nan | 81609.180 |
| C1 | 1s | 529 | 75 | 3 | 0 | 0.000 | nan | nan | 0.000 | nan | 81609.180 |
| C1 | 3s | 529 | 70 | 3 | 0 | 0.000 | nan | nan | 0.000 | nan | 81609.180 |
| C1 | 15s | 529 | 64 | 4 | 0 | 0.000 | nan | nan | 0.000 | nan | 40853.785 |
| C1 | wc+16s | 529 | 75 | 3 | 0 | 0.000 | nan | nan | 0.000 | nan | 81609.180 |
| C2 | 0 | 582 | 114 | 3 | 0 | 0.000 | nan | nan | 0.000 | nan | 14383.230 |
| C2 | 250ms | 582 | 113 | 3 | 0 | 0.000 | nan | nan | 0.000 | nan | 14383.230 |
| C2 | 1s | 582 | 112 | 3 | 0 | 0.000 | nan | nan | 0.000 | nan | 14383.230 |
| C2 | 3s | 582 | 107 | 3 | 0 | 0.000 | nan | nan | 0.000 | nan | 14383.230 |
| C2 | 15s | 582 | 95 | 3 | 0 | 0.000 | nan | nan | 0.000 | nan | 14377.830 |
| C2 | wc+16s | 582 | 114 | 3 | 0 | 0.000 | nan | nan | 0.000 | nan | 14383.230 |
| C3 | 0 | 343 | 3 | 3 | 0 | 0.000 | nan | nan | 0.000 | nan | 81609.180 |
| C3 | 250ms | 343 | 3 | 3 | 0 | 0.000 | nan | nan | 0.000 | nan | 81609.180 |
| C3 | 1s | 343 | 3 | 3 | 0 | 0.000 | nan | nan | 0.000 | nan | 81609.180 |
| C3 | 3s | 343 | 3 | 3 | 0 | 0.000 | nan | nan | 0.000 | nan | 81609.180 |
| C3 | 15s | 343 | 3 | 3 | 0 | 0.000 | nan | nan | 0.000 | nan | 81603.780 |
| C3 | wc+16s | 343 | 3 | 3 | 0 | 0.000 | nan | nan | 0.000 | nan | 81609.180 |

- Prints captured (last_trade_price events): 170

### Backtest fill model applied to the same signals (prints from our own CLOB log)

| cfg | model | fills | usd | avg_px | win | pnl_usd | pnl_c_per_sh |
|---|---|---|---|---|---|---|---|
| C1 | backtest-style (first print >= wallclock+16s) | 0 | 0 | nan | nan | 0 | nan |
| C2 | backtest-style (first print >= wallclock+16s) | 0 | 0 | nan | nan | 0 | nan |
| C3 | backtest-style (first print >= wallclock+16s) | 0 | 0 | nan | nan | 0 | nan |

## 5. Cross-market lag inside the same game (Polymarket data only)

- Jump definition: moneyline YES mid, or the spread rung closest to 50%, moves >= 3c within 1 s (families: full-game margin ladder [moneyline + spreads], full-game totals, 1H margin, 1H totals; 4 s hold-off per family). Detected 14 jumps in 3 games.
- Implied value of an alt rung after a jump: ladder fitted pre-jump by probit regression (mean mu, sigma), driver rung's new mid fixes mu', rung implied = its own pre-jump mid + [Phi((mu'-thr)/sigma) - Phi((mu-thr)/sigma)] (keeps each rung's idiosyncratic price).  This is an approximation (normal margin/total distribution).

| fam | drv_type | jumps | med_abs_move | med_sigma | med_fit_rms |
|---|---|---|---|---|---|
| m | moneyline | 1 | 0.030 | 8.803 | 0.088 |
| m | spread | 3 | 0.035 | 8.776 | 0.072 |
| m1 | 1h_spread | 3 | 0.050 | 7.612 | 0.069 |
| t | total | 5 | 0.030 | 12.532 | 0.066 |
| t1 | 1h_total | 2 | 0.090 | 7.421 | 0.091 |

### Time until each other rung reprices (>= 50% of the implied move; rungs whose implied move >= 1.5c; n=128)

- latency from the jump-detection time (ms; negative = rung moved before the driver crossed our threshold): {"p10": -257, "p25": 242, "p50": 1552, "p75": 3162, "p90": 5782, "p99": 46757}
- never repriced (>=50%) in the recorded tail: 39%; within 100 ms 13%; within 500 ms 16%; within 1 s 25%; within 3 s 45%; within 10 s 58%

| fam | count | mean | std | min | 50% | 90% | max |
|---|---|---|---|---|---|---|---|
| m | 17.000 | 1626.294 | 2337.553 | -283.000 | 1114.000 | 3097.600 | 9377.000 |
| m1 | 13.000 | 8666.923 | 18408.290 | -866.000 | 2451.000 | 36097.000 | 55134.000 |
| t | 42.000 | 2571.071 | 3353.755 | -251.000 | 2100.500 | 5771.100 | 19457.000 |
| t1 | 6.000 | 3653.500 | 7022.641 | -849.000 | 1250.500 | 10451.500 | 17653.000 |

### Stale asks remaining after a jump (ask + fee <= implied value; depth = all ask levels with ask+fee <= implied - 1c)

| offset_ms | jumps | rung_sides_ask_below_implied | rung_sides_ge_1c_edge | jumps_with_any | median_depth_usd_per_jump | mean_depth_usd_per_jump | p90_depth_usd_per_jump | avg_edge_c |
|---|---|---|---|---|---|---|---|---|
| 100 | 14 | 32 | 12 | 4 | 0.000 | 2596.844 | 935.632 | 3.639 |
| 500 | 14 | 34 | 12 | 5 | 0.000 | 2734.659 | 1524.108 | 3.461 |
| 1000 | 14 | 35 | 13 | 5 | 0.000 | 2781.630 | 1550.498 | 3.445 |
| 3000 | 14 | 34 | 17 | 6 | 0.000 | 2766.134 | 784.288 | 3.529 |
| 10000 | 9 | 38 | 21 | 6 | 470.000 | 1448.028 | 3411.632 | 2.895 |

### Paper trade: after a jump, buy alt rungs with ask + fee <= implied - 1c (walk the book, $50 cap per rung-side per jump); P&L at resolution

| offset_ms | which | fills | usd | avg_px | avg_implied_v | win | pnl_usd | pnl_c_per_sh |
|---|---|---|---|---|---|---|---|---|
| 100 | all fills | 0 | 0.000 | nan | nan | nan | 0.000 | nan |
| 100 | first fill per market-side | 0 | 0.000 | nan | nan | nan | 0.000 | nan |
| 500 | all fills | 0 | 0.000 | nan | nan | nan | 0.000 | nan |
| 500 | first fill per market-side | 0 | 0.000 | nan | nan | nan | 0.000 | nan |
| 1000 | all fills | 0 | 0.000 | nan | nan | nan | 0.000 | nan |
| 1000 | first fill per market-side | 0 | 0.000 | nan | nan | nan | 0.000 | nan |
| 3000 | all fills | 0 | 0.000 | nan | nan | nan | 0.000 | nan |
| 3000 | first fill per market-side | 0 | 0.000 | nan | nan | nan | 0.000 | nan |
| 10000 | all fills | 0 | 0.000 | nan | nan | nan | 0.000 | nan |
| 10000 | first fill per market-side | 0 | 0.000 | nan | nan | nan | 0.000 | nan |

### Really stale or correctly priced? (fills at +1 s, classified by whether the market later moved up to our implied value)

| cls | n | n_resolved | win_rate | mean_implied | mean_ask |
|---|---|---|---|---|---|
| stayed cheap (ask < implied-1c at +10 s) | 13 | 0 | nan | 0.601 | 0.567 |

## 6. Polymarket sports score feed (wss://sports-api.polymarket.com/ws)

- Endpoint `wss://sports-api.polymarket.com/ws` needs no subscription message; it pushes JSON for all sports (NBA rows have `leagueAbbreviation=nba`, `gameId` = the Gamma event gameId, `homeTeam`, `awayTeam`, `status`, `score` "a-b", `period` (Q1..Q4/End Qn/HT/FT), `elapsed` (clock mm:ss, often empty), `live`, `ended`).
- NBA messages captured: 31 for 8 games.  Sample:
```
{"gameId": 20025112, "leagueAbbreviation": "nba", "homeTeam": "MIA", "awayTeam": "CLE", "status": "InProgress", "score": "42-69", "elapsed": "", "period": "HT", "live": true, "ended": false, "_recv": 1796953387076}
{"gameId": 20025122, "leagueAbbreviation": "nba", "homeTeam": "DAL", "awayTeam": "POR", "status": "InProgress", "score": "39-41", "elapsed": "", "period": "End Q1", "live": true, "ended": false, "_recv": 1796953387076}
```

