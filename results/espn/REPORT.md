# ESPN NBA game-state corpus + fair-value models

All numbers below are produced by the scripts in `src/espn/` (outputs in `results/espn/`, bulk data in
`/home/user/nbadata/espn/`, ~253 MB total, no raw JSON kept). No Polymarket/market prices are used anywhere in fitting or
evaluation (ESPN's own `winprobability` and `pickcenter` are stored only as benchmark/reference columns).

## 0. TL;DR

* Corpus: **9,261 games** (8,634 regular season, 37 play-in, 590 playoffs), seasons 2019-20 .. 2025-26 plus
  **342 games of 2026-27** (through the 2026-12-08 scoreboard date); 4.38 M plays; 195.5 k player-games. Zero fetch failures.
* **99.9 %** of games have wallclock (UTC, 1 s precision), **100 %** have >= 300 plays, **99.36 %** have a play-by-play whose final score
  equals the header final (`pbp_complete`; the 59 others are excluded from every fit/eval).
* Models (all fit on seasons <= 2024-25 only; see section 5 for exactly how 2025-26 was and was not used):
  win probability `wp.py`, totals / margin / OT `tm.py`, player pts/reb/ast `player.py`. All pure + vectorized, deterministic, unit-tested
  (`src/espn/tests/test_models.py`, 8 tests pass).
* Out-of-sample 2025-26 win-prob tail calibration is good: P >= 0.99 states (all bins >= 0.99 pooled) lose 13 independent games vs 14.5 expected; see section 6.
* **Honest caveat up front:** in the 0.95-0.99 bins the win-prob model is *slightly conservative* (observed win rate > predicted; 0.97-0.98 bin: 98.2 %
  observed vs 97.4 % predicted). Totals/margin/player tails are close but not perfect, details and the places they are worse are in sections 6-8.

## 1. Files

| path | what |
|---|---|
| `src/espn/fetch_espn.py` | resumable fetcher (<= 4 concurrent, UA `research-client/1.0`, backoff), parses and discards raw JSON |
| `src/espn/build_corpus.py` | shards -> `games`, `plays/season=*`, `player_box` + derived play fields (possession, flags, clocks, score repair) |
| `src/espn/pregame.py` | causal Elo p0, pregame margin/total (params in `results/espn/pregame_params.json`) |
| `src/espn/build_states.py` | per-play state table used for fitting/eval |
| `src/espn/player_stream.py` | per-play cumulative player pts/reb/ast + on-court minutes; reconciliation vs box |
| `src/espn/wp.py`, `fit_wp.py`, `eval_wp.py`, `params/wp_params.json` | win probability |
| `src/espn/tm.py`, `fit_tm.py`, `eval_tm.py`, `params/tm_models.pkl` | totals / margin / OT |
| `src/espn/player.py`, `fit_player.py`, `eval_player.py`, `params/player_models.pkl` | player remaining-stat model |
| `src/espn/evalutil.py`, `coverage_qc.py`, `verify_games.py`, `make_report.py`, `tests/` | helpers, QC, report |
| `/home/user/nbadata/espn/corpus/games.parquet` | one row/game |
| `/home/user/nbadata/espn/corpus/plays/season=YYYY/part.parquet` | plays, partitioned by season (year = season end, 2020 = 2019-20) |
| `/home/user/nbadata/espn/corpus/player_box.parquet`, `player_snaps.parquet`, `player_recon.parquet`, `player_feats.parquet`, `pregame.parquet`, `states.parquet` | box, 120-s player snapshots, reconciliation, causal player priors, p0, states |

## 2. Corpus coverage

Source: ESPN scoreboard (`dates=YYYYMMDD`, 2019-10-01..2026-07-05 and 2026-10-01..2026-12-08) -> 9,887 events -> 9,274 final
regular/play-in/post-season events -> minus 13 All-Star/Rising-Stars/non-NBA-team events (team id > 30) = **9,261 games**; each game's `summary` endpoint
was fetched once (0 failures). Preseason, postponed and cancelled events are excluded.

| season_label | games | reg | playin | post | pct_wallclock | pct_ge300_plays | pct_pbp_complete | pct_ot | pct_pickcenter | mean_plays |
|---|---|---|---|---|---|---|---|---|---|---|
| 2019-20 | 1,143 | 1,059 | 1 | 83 | 99.48 | 100.0 | 99.56 | 6.56 | 100.0 | 479 |
| 2020-21 | 1,171 | 1,080 | 6 | 85 | 99.91 | 100.0 | 99.66 | 5.12 | 100.0 | 465 |
| 2021-22 | 1,323 | 1,230 | 6 | 87 | 100.00 | 100.0 | 99.40 | 4.46 | 100.0 | 467 |
| 2022-23 | 1,320 | 1,230 | 6 | 84 | 100.00 | 100.0 | 99.24 | 6.36 | 100.0 | 470 |
| 2023-24 | 1,319 | 1,231 | 6 | 82 | 100.00 | 100.0 | 99.62 | 4.70 | 0.0 | 465 |
| 2024-25 | 1,321 | 1,231 | 6 | 84 | 100.00 | 100.0 | 99.70 | 5.00 | 0.0 | 473 |
| 2025-26 | 1,322 | 1,231 | 6 | 85 | 99.92 | 100.0 | 99.24 | 4.54 | 80.9 | 486 |
| 2026-27 | 342 | 342 | 0 | 0 | 100.00 | 100.0 | 96.20 | 4.09 | 100.0 | 495 |
| TOTAL | 9,261 | 8,634 | 37 | 590 | 99.91 | 100.0 | 99.36 | 5.18 | 68.8 | 473 |

* `pct_wallclock` = games with the API `wallclockAvailable` flag and > 90 % of plays carrying a wallclock.
* `pct_pbp_complete` = last-play running score equals header final score (and >= 300 plays). The 59 failures are 1-2 point disagreements
  (stat corrections after the feed was written) and one truncated feed (401468786: feed ends 89-85 vs 113-119 final). They stay in `games.parquet`
  with `pbp_complete=False` and are dropped from `states`, fits and evals.
* `pct_pickcenter` (ESPN pregame spread/OU/ML from the `pickcenter` block, columns `pc_*` in games): **absent for the whole of 2023-24 and 2024-25,
  81 % of 2025-26**. It is stored for reference only; models do not use it. 2026-27 is 100 %. Do not assume ESPN has a pregame line for a historical game.
* Regular season counts: 2019-20 = 1,059 (post-hiatus season as played), 2020-21 = 1,080, others 1,230-1,231 (2023-24 onward include the NBA Cup final, which ESPN tags as regular season).
* **Data defects found and handled**
  * ESPN's running `homeScore/awayScore` is sometimes *stale* on plays right after a basket (score drops back by 1-3 for a few plays).
    7,116 plays in 3,736 games are affected before repair. Scores in `plays` are repaired by a per-game running max (true score is monotone); raw columns kept
    as `home_score_raw/away_score_raw`.
  * Play feed is time-ordered (game clock never goes backwards in any game); wallclock is **not** strictly monotone: 0.7-0.8 % of plays have a wallclock
    earlier than the previous play (almost always -1 s, max -158 s). Use a running max if you need monotone time.
  * Play-type text drifts across seasons (`Jump Ball` vs `Jumpball`, ~30 turnover spellings); the flag columns normalize these.
  * 2019-20 player points attribution is worse (see section 8).

### Usage
```python
import sys; sys.path.insert(0, "src/espn")
import wp, tm, player
wp.win_prob(margin=3, secs_left=45, period=4, p0=0.62, poss=-1)                    # P(home wins)
tm.p_total_over(cur_total=198, secs_left=300, margin=4, line=216.5, period=4, pre_total=224)
tm.p_margin_over(cur_total=198, secs_left=300, margin=4, spread=6.5, period=4)     # P(home wins by > 6.5)
player.p_player_over("pts", cur=21, line=27.5, mins_played=30, secs_left=420, margin=-3, rate_pm=0.7, exp_min=34, starter=1, on_court=1)
```
(Seasons in file names/partitions use the END year: `season=2026` is 2025-26.)

### Derived play fields (in `plays`)
`clock_s` (seconds left in period), `game_sec_elapsed` (reg: 720/period, OT: 300), `secs_left_reg` (0 in OT), `secs_left_ot` (0 in regulation),
`secs_left_game` (reg: seconds left in regulation; OT: seconds left in that OT period), `wallclock_ts` (epoch seconds UTC),
flags `is_shot/is_three/is_ft/is_fg_made/is_ft_made/is_turnover/is_oreb/is_dreb/is_foul/is_sub/is_timeout`, `a1/a2/a3` participant athlete ids
(a1 = shooter / rebounder / entering player; a2 = assister / leaving player), `espn_wp` (ESPN's home win prob after the play).
Possession state **after each play**: `poss_home` (+1 home / -1 away / 0 unknown), `poss_pending` (tentative: after a missed shot / missed last FT before the rebound),
`ft_owed_home` (signed free throws still owed: +n home shoots n more). Derivation = rule-based state machine (made FG / last FT -> other team; rebound -> rebounding team;
turnover / non-shooting foul -> other team; jump ball -> `a3`'s team). **Validation:** on 2025-26, the team of the next shot or turnover agrees with
`poss_home` 98.2 % of the time (271,664 cases); 2.0 % of states have possession unknown. `poss_pending` is true for ~21 % of states (after misses).

## 3. ESPN wallclock: what it is and what it is not

* Wallclock is when ESPN *logged* the play (1 s resolution), not when it happened. It cannot be compared to true real time from this data alone, so the absolute
  lag is **not measurable here** (from the data: median tip->last play = 135 min). What can be measured is jitter and batching:
* Gap between consecutive plays (s), by season:

| season | n | frac_same_second | p50 | p90 | p99 | p999 | frac_backward | frac_gap_gt_60s | median_gap_scoring |
|---|---|---|---|---|---|---|---|---|---|
| 2020 | 546,110 | 0.1073 | 9.0 | 29.0 | 176.0 | 878.0 | 0.0073 | 0.0393 | 16.0 |
| 2021 | 543,645 | 0.1047 | 9.0 | 29.0 | 179.0 | 881.0 | 0.0072 | 0.0393 | 16.0 |
| 2022 | 615,951 | 0.1068 | 9.0 | 29.0 | 178.0 | 879.0 | 0.0074 | 0.0388 | 16.0 |
| 2023 | 619,045 | 0.1085 | 9.0 | 30.0 | 178.0 | 880.0 | 0.0076 | 0.0381 | 17.0 |
| 2024 | 612,608 | 0.1081 | 9.0 | 30.0 | 180.0 | 881.0 | 0.0078 | 0.0387 | 17.0 |
| 2025 | 623,317 | 0.1087 | 8.0 | 30.0 | 181.0 | 881.0 | 0.0081 | 0.0393 | 16.0 |
| 2026 | 641,032 | 0.1154 | 8.0 | 30.0 | 182.0 | 882.0 | 0.0084 | 0.0386 | 17.0 |
| 2027 | 168,873 | 0.3449 | 5.0 | 35.0 | 207.0 | 930.0 | 0.0177 | 0.0449 | 18.0 |

* Live-action pairs (game-clock advance 1-24 s): `wallclock gap - game-clock gap` (s), quantiles 10/50/90 %:

| season | q10 | q50 | q90 |
|---|---|---|---|
| 2020 | -0.8000 | 0.0 | 15.0 |
| 2021 | -1.0 | 0.0 | 15.0 |
| 2022 | -1.0 | 0.0 | 15.0 |
| 2023 | -1.0 | 0.0 | 15.0 |
| 2024 | -1.0 | 0.0 | 15.0 |
| 2025 | -1.0 | 0.0 | 16.0 |
| 2026 | -1.0 | 0.0 | 16.0 |
| 2027 | -1.0 | 0.0 | 27.6 |

  In 2020-2026 the median is 0 and the 90th percentile 15-16 s (stoppage-containing pairs dominate the upper tail), i.e. ESPN's log time tracks the game clock
  with about +-1 s resolution jitter in normal flow. **2026-27 is different:** 34 % of consecutive plays share a wallclock second (vs 11 %), 2.3 % of *live-action*
  pairs share one (vs 0.35-0.45 %), the q90 excess is 27.6 s and the backward-step rate doubles (1.8 %). That looks like the 2026-27 feed being written
  in bursts/with more latency variance; treat 2026-27 wallclock as noisier than history when calibrating latency assumptions.
* Wall seconds per game second over live-action pairs (<=30 s game gap) is 1.45-1.49 for 2020-2026 and 1.54 for 2026-27.
* Known unobservable: ESPN feed delay relative to Polymarket's/real-world events. Typically ESPN logs a few seconds after the event; this must be measured against
  Polymarket's own trade/price timestamps in a later step.

## 4. Pregame strength p0 (input to the in-game model)

Causal Elo (`pregame.py`): K=16, home-court 35 Elo points, season carry-over 0.6, margin-of-victory multiplier, computed using only games strictly
before each game (by date/id), then a logistic map `p0 = sigmoid(0.234 + 0.605 * (elo_h - elo_a)/100)`. K/home/carry were grid-searched and the
logistic and the OLS maps (pregame margin and total) fitted on **seasons <= 2024-25 only**; ratings roll forward causally through 2025-26 and 2026-27 as *inputs*.

| sample | n | log-loss | Brier | accuracy | log-loss of constant base rate |
|---|---|---|---|---|---|
| train<=2025 | 7,275 | 0.6308 | 0.2205 | 0.643 | 0.6878 |
| 2025-26 | 1,322 | 0.6008 | 0.2066 | 0.686 | 0.6870 |
| 2026-27 | 342 | 0.6308 | 0.2205 | 0.649 | 0.6929 |

The `p0` argument of `win_prob` is meant to be replaced by Polymarket's own pregame price; Elo p0 is only a fitting-time stand-in and is a weaker
prior than a market closing price would be (I did not measure any market price here, by design). `pre_total` (EWMA of team game totals, linear-calibrated; RMSE
19.2 vs 20.7 for a constant) is the stand-in for a pregame over/under.

## 5. Train / evaluation separation (hard rule) and what I peeked at

* Every fitted parameter (Elo hyper-parameters and maps, win-prob coefficients, totals/margin/OT gradient-boosted models and their residual quantile tables, player models,
  dispersion and calibration maps) is fit on seasons <= 2024-25 only. `fit_wp.py` / `fit_tm.py` assert `season <= 2025`; `fit_player.py` and `pregame.py` filter on it. `fit_player.py` uses 2019-20..2022-23 for the mean model and
  2023-24/2024-25 for dispersion + isotonic calibration. No 2025-26 or 2026-27 game influences a parameter.
* **Design-choice leakage, disclosed:** after the first evaluation runs I looked at 2025-26 (and 2026-27) tail tables. Consequences: (i) win prob - I refined the spline knots near
  the end of the game and added a hard 0/1 at clock 0 after a sanity check showed P(lead 1, 0 s left) = 0.90; 2025-26 log-loss moved 0.4464 -> 0.4465, i.e. no
  tuning to the evaluation set; (ii) totals/margin - after seeing too-thin tails in the last two minutes I made the residual-quantile tables conditional on a closeness regime
  (|margin| buckets, and sign for margin); (iii) player - after seeing over-confident high-probability points overs I added the held-out isotonic calibration layer and moved the
  mean model to 2019-20..2022-23. Those are *structural* changes motivated partly by the 2025-26 diagnostics, so the 2025-26 numbers for (ii) and (iii) are mildly optimistic.
  The 2026-27-to-date sample (never used to make any decision) is reported next to every table as the cleaner check (small: 329 games).

## 6. Model (a): in-game win probability

`wp.win_prob(margin, secs_left, period, p0=0.5, poss=None, ft_owed=None, poss_pending=None)` -> P(home wins). Vectorized numpy/scipy, params in `params/wp_params.json`.

Structure: Stern/Brownian base statistic `z0 = (margin + m0*t/2880) / (0.28*sqrt(t+6))`, `m0 = 13 * Phi^-1(p0)` (so p0 enters as a pregame drift), then a
logistic layer whose coefficients vary smoothly with `log(t+1)` (cubic B-spline, 14 basis functions) on `[1, z0, z0|z0|/6, possession, free throws owed, possession x pending]`
(84 coefficients, fit by logistic regression on 3,535,107 play-states from 7,561 games of 2019-20..2024-25). Clock at 0 with a non-zero margin returns exactly 1/0.
Possession adds little overall (log-loss 0.4472 -> 0.4465) but matters in the last minute (e.g. +2 with 15 s left at p0=0.5: 0.792 with the away team on the ball vs 0.909 with the home team on the ball).
Secs_left semantics: regulation seconds left if period <= 4, else seconds left in the OT period.

Overall (2025-26, 1,312 games, 634,588 play-states): log-loss **0.4465**, Brier 0.1494; ESPN's own win-prob on the same rows 0.4445 / 0.1484
(ESPN is marginally better overall, uses a market-informed prior); last 5 minutes: ours 0.1940 vs ESPN 0.1996.
2026-27 to date (329 games): ours 0.4642 vs ESPN 0.4477 (Elo p0 is weak early in a season; ESPN is clearly better there; last 5 min ours 0.1689 vs ESPN 0.1860).

### Tail reliability, 2025-26 out of sample
Favorite side only (pf = max(P, 1-P), outcome = favored side won). "n states" = all play-states in the bin; "n indep." = **independent games**, using the FIRST state of each game
that enters the (bin, bucket) cell (a stopping time, so calibration is unbiased); Wilson 95 % CI is on the independent count.

| bin | n states | n indep. | mean pred | obs rate | 95% CI | losses (expected) |
|---|---|---|---|---|---|---|
| [0.900,0.950) | 47,878 | 1,291 | 0.9100 | 0.9132 | 0.8966-0.9274 | 112 (116.2) |
| [0.950,0.970) | 22,779 | 1,225 | 0.9560 | 0.9657 | 0.9540-0.9745 | 42 (53.9) |
| [0.970,0.980) | 14,033 | 1,154 | 0.9737 | 0.9818 | 0.9723-0.9881 | 21 (30.4) |
| [0.980,0.990) | 18,142 | 1,172 | 0.9830 | 0.9881 | 0.9800-0.9929 | 14 (19.9) |
| [0.990,0.995) | 13,359 | 1,130 | 0.9917 | 0.9920 | 0.9849-0.9958 | 9 (9.3) |
| [0.995,0.999) | 19,757 | 1,150 | 0.9962 | 0.9965 | 0.9911-0.9986 | 4 (4.4) |
| [0.999,1.000) | 42,370 | 1,050 | 0.9993 | 1.0 | 0.9964-1.0000 | 0 (0.7) |

Same table for 2026-27 to date (untouched hold-out):

| bin | n states | n indep. | mean pred | obs rate | 95% CI | losses (expected) |
|---|---|---|---|---|---|---|
| [0.900,0.950) | 10,928 | 320 | 0.9092 | 0.9250 | 0.8908-0.9491 | 24 (29.0) |
| [0.950,0.970) | 5,317 | 300 | 0.9562 | 0.9633 | 0.9355-0.9794 | 11 (13.1) |
| [0.970,0.980) | 3,566 | 283 | 0.9737 | 0.9823 | 0.9593-0.9924 | 5 (7.4) |
| [0.980,0.990) | 4,268 | 297 | 0.9831 | 0.9899 | 0.9707-0.9966 | 3 (5.0) |
| [0.990,0.995) | 3,461 | 288 | 0.9917 | 1.0 | 0.9868-1.0000 | 0 (2.4) |
| [0.995,0.999) | 5,392 | 294 | 0.9961 | 1.0 | 0.9871-1.0000 | 0 (1.1) |
| [0.999,1.000) | 9,837 | 274 | 0.9993 | 1.0 | 0.9862-1.0000 | 0 (0.2) |

ESPN's own win probability on the same 2025-26 states (benchmark):

| bin | n states | n indep. | mean pred | obs rate | 95% CI | losses (expected) |
|---|---|---|---|---|---|---|
| [0.900,0.950) | 58,857 | 1,302 | 0.9091 | 0.8748 | 0.8557-0.8917 | 163 (118.3) |
| [0.950,0.970) | 27,881 | 1,258 | 0.9555 | 0.9324 | 0.9172-0.9450 | 85 (55.9) |
| [0.970,0.980) | 16,467 | 1,176 | 0.9733 | 0.9660 | 0.9540-0.9749 | 40 (31.4) |
| [0.980,0.990) | 21,013 | 1,212 | 0.9827 | 0.9785 | 0.9688-0.9853 | 26 (20.9) |
| [0.990,0.995) | 14,909 | 1,130 | 0.9914 | 0.9894 | 0.9815-0.9939 | 12 (9.7) |
| [0.995,0.999) | 22,271 | 1,136 | 0.9959 | 0.9947 | 0.9885-0.9976 | 6 (4.7) |
| [0.999,1.000) | 54,938 | 1,001 | 0.9990 | 0.9990 | 0.9944-0.9998 | 1 (1.0) |

By seconds-left bucket (2025-26; cells with >= 40 independent games shown; full table `wp_tail_by_secs_202526.csv`):

| bin | secs_left | n states | n indep. | mean pred | obs rate | 95% CI | losses (expected) |
|---|---|---|---|---|---|---|---|
| [0.900,0.950) | 0-30s | 1,078 | 230 | 0.9263 | 0.9348 | 0.8952-0.9601 | 15 (16.9) |
| [0.900,0.950) | 30-60s | 449 | 178 | 0.9248 | 0.9438 | 0.8997-0.9692 | 10 (13.4) |
| [0.900,0.950) | 60-120s | 794 | 259 | 0.9262 | 0.9382 | 0.9020-0.9616 | 16 (19.1) |
| [0.900,0.950) | 120-300s | 2,786 | 428 | 0.9224 | 0.9276 | 0.8990-0.9485 | 31 (33.2) |
| [0.900,0.950) | 300-720s | 9,074 | 631 | 0.9192 | 0.9128 | 0.8883-0.9324 | 55 (51.0) |
| [0.900,0.950) | 720-1440s | 18,020 | 675 | 0.9144 | 0.9200 | 0.8971-0.9382 | 54 (57.8) |
| [0.900,0.950) | 1440-2881s | 15,677 | 434 | 0.9056 | 0.9286 | 0.9004-0.9492 | 31 (41.0) |
| [0.950,0.970) | 0-30s | 693 | 219 | 0.9610 | 0.9635 | 0.9296-0.9814 | 8 (8.6) |
| [0.950,0.970) | 30-60s | 299 | 143 | 0.9605 | 0.9720 | 0.9303-0.9891 | 4 (5.6) |
| [0.950,0.970) | 60-120s | 511 | 200 | 0.9588 | 0.9750 | 0.9428-0.9893 | 5 (8.2) |
| [0.950,0.970) | 120-300s | 1,653 | 370 | 0.9596 | 0.9703 | 0.9476-0.9833 | 11 (15.0) |
| [0.950,0.970) | 300-720s | 4,982 | 526 | 0.9577 | 0.9601 | 0.9397-0.9737 | 21 (22.2) |
| [0.950,0.970) | 720-1440s | 8,974 | 486 | 0.9561 | 0.9712 | 0.9522-0.9828 | 14 (21.3) |
| [0.950,0.970) | 1440-2881s | 5,667 | 216 | 0.9533 | 0.9722 | 0.9407-0.9872 | 6 (10.1) |
| [0.970,0.980) | 0-30s | 550 | 208 | 0.9751 | 0.9712 | 0.9385-0.9867 | 6 (5.2) |
| [0.970,0.980) | 30-60s | 181 | 103 | 0.9757 | 0.9806 | 0.9319-0.9947 | 2 (2.5) |
| [0.970,0.980) | 60-120s | 361 | 178 | 0.9751 | 0.9831 | 0.9516-0.9943 | 3 (4.4) |
| [0.970,0.980) | 120-300s | 1,406 | 334 | 0.9749 | 0.9880 | 0.9696-0.9953 | 4 (8.4) |
| [0.970,0.980) | 300-720s | 3,507 | 485 | 0.9743 | 0.9753 | 0.9573-0.9858 | 12 (12.5) |
| [0.970,0.980) | 720-1440s | 5,397 | 409 | 0.9734 | 0.9878 | 0.9717-0.9948 | 5 (10.9) |
| [0.970,0.980) | 1440-2881s | 2,631 | 141 | 0.9718 | 0.9787 | 0.9393-0.9927 | 3 (4.0) |
| [0.980,0.990) | 0-30s | 855 | 249 | 0.9851 | 0.9839 | 0.9594-0.9937 | 4 (3.7) |
| [0.980,0.990) | 30-60s | 344 | 151 | 0.9849 | 0.9868 | 0.9530-0.9964 | 2 (2.3) |
| [0.980,0.990) | 60-120s | 590 | 199 | 0.9852 | 0.9899 | 0.9641-0.9972 | 2 (2.9) |
| [0.980,0.990) | 120-300s | 2,015 | 379 | 0.9845 | 0.9947 | 0.9810-0.9986 | 2 (5.9) |
| [0.980,0.990) | 300-720s | 5,306 | 470 | 0.9835 | 0.9872 | 0.9724-0.9941 | 6 (7.8) |
| [0.980,0.990) | 720-1440s | 7,082 | 358 | 0.9825 | 0.9916 | 0.9757-0.9971 | 3 (6.3) |
| [0.980,0.990) | 1440-2881s | 1,950 | 89 | 0.9816 | 1.0 | 0.9586-1.0000 | 0 (1.6) |
| [0.990,0.995) | 0-30s | 847 | 269 | 0.9925 | 0.9888 | 0.9677-0.9962 | 3 (2.0) |
| [0.990,0.995) | 30-60s | 358 | 148 | 0.9926 | 0.9865 | 0.9521-0.9963 | 2 (1.1) |
| [0.990,0.995) | 60-120s | 532 | 182 | 0.9925 | 1.0 | 0.9793-1.0000 | 0 (1.4) |
| [0.990,0.995) | 120-300s | 1,784 | 344 | 0.9923 | 0.9971 | 0.9837-0.9995 | 1 (2.7) |
| [0.990,0.995) | 300-720s | 4,622 | 437 | 0.9919 | 0.9931 | 0.9800-0.9977 | 3 (3.5) |
| [0.990,0.995) | 720-1440s | 4,501 | 252 | 0.9913 | 0.9960 | 0.9779-0.9993 | 1 (2.2) |
| [0.995,0.999) | 0-30s | 1,381 | 379 | 0.9971 | 0.9974 | 0.9852-0.9995 | 1 (1.1) |
| [0.995,0.999) | 30-60s | 724 | 193 | 0.9971 | 0.9948 | 0.9712-0.9991 | 1 (0.6) |
| [0.995,0.999) | 60-120s | 1,254 | 269 | 0.9970 | 1.0 | 0.9859-1.0000 | 0 (0.8) |
| [0.995,0.999) | 120-300s | 3,420 | 423 | 0.9967 | 1.0 | 0.9910-1.0000 | 0 (1.4) |
| [0.995,0.999) | 300-720s | 7,165 | 432 | 0.9963 | 0.9954 | 0.9833-0.9987 | 2 (1.6) |
| [0.995,0.999) | 720-1440s | 5,304 | 197 | 0.9957 | 1.0 | 0.9809-1.0000 | 0 (0.8) |
| [0.999,1.000) | 0-30s | 3,680 | 1,049 | 0.9998 | 1.0 | 0.9964-1.0000 | 0 (0.2) |
| [0.999,1.000) | 30-60s | 4,082 | 817 | 0.9999 | 1.0 | 0.9953-1.0000 | 0 (0.1) |
| [0.999,1.000) | 60-120s | 6,556 | 692 | 0.9998 | 1.0 | 0.9945-1.0000 | 0 (0.2) |
| [0.999,1.000) | 120-300s | 12,965 | 563 | 0.9996 | 1.0 | 0.9932-1.0000 | 0 (0.2) |
| [0.999,1.000) | 300-720s | 11,900 | 348 | 0.9993 | 1.0 | 0.9891-1.0000 | 0 (0.2) |
| [0.999,1.000) | 720-1440s | 3,087 | 91 | 0.9992 | 1.0 | 0.9595-1.0000 | 0 (0.1) |

Reading: obs >= pred in nearly every cell, i.e. the model is mildly conservative at 0.95-0.99 (0.97-0.98 bin: 21 losses observed vs 30.4 expected, Poisson one-sided p = 0.047; treat as indicative, the game-level counts are not fully independent), unbiased at >= 0.99.
Rare cells (e.g. >= 0.999 with 0 losses in 1,050 games) are consistent with calibration but cannot distinguish 0.999 from 0.9999. Very-late tiny-margin states are noisier:
empirically (training seasons, home +1 in the 4th quarter) the home team won 91 % of the 191 states / 85 games with <= 1 s left and 85 % of 149 states / 74 games with 1-2 s left; the model gives 0.83 at 1 s (p0 = 0.5, smooth model, few such states).

### Comeback table (descriptive, regulation only)
Games where, at the FIRST moment the leader had a lead >= X with <= T seconds of regulation left, the leader went on to **lose** (count / games; includes losing in OT).
Seasons 2019-20..2024-25:

| lead >= | <= 30s | <= 60s | <= 120s | <= 180s | <= 300s | <= 600s |
|---|---|---|---|---|---|---|
| 5 | 16/6200 | 57/6399 | 150/6681 | 252/6885 | 497/7180 | 966/7471 |
| 6 | 6/5804 | 21/5978 | 80/6266 | 147/6460 | 337/6802 | 812/7279 |
| 7 | 1/5389 | 9/5564 | 43/5848 | 102/6055 | 243/6393 | 657/6994 |
| 8 | 0/5013 | 6/5197 | 23/5480 | 58/5683 | 165/6003 | 512/6648 |
| 9 | 0/4558 | 3/4780 | 11/5044 | 36/5259 | 107/5573 | 387/6233 |
| 10 | 0/4160 | 0/4397 | 2/4668 | 19/4875 | 71/5180 | 284/5815 |
| 11 | 0/3801 | 0/4062 | 1/4327 | 9/4516 | 41/4806 | 209/5389 |
| 12 | 0/3429 | 0/3679 | 1/3963 | 4/4145 | 24/4455 | 149/5003 |
| 13 | 0/3101 | 0/3349 | 1/3635 | 3/3807 | 18/4115 | 112/4641 |
| 14 | 0/2808 | 0/3044 | 1/3342 | 3/3505 | 13/3787 | 83/4297 |
| 15 | 0/2538 | 0/2787 | 0/3068 | 1/3234 | 7/3484 | 59/3970 |
| 16 | 0/2271 | 0/2513 | 0/2785 | 1/2950 | 6/3193 | 41/3645 |
| 17 | 0/2032 | 0/2283 | 0/2528 | 1/2696 | 2/2899 | 25/3330 |
| 18 | 0/1863 | 0/2065 | 0/2306 | 0/2459 | 0/2658 | 15/3073 |
| 19 | 0/1676 | 0/1858 | 0/2085 | 0/2235 | 0/2431 | 9/2793 |
| 20 | 0/1519 | 0/1677 | 0/1895 | 0/2027 | 0/2213 | 6/2536 |

2025-26:

| lead >= | <= 30s | <= 60s | <= 120s | <= 180s | <= 300s | <= 600s |
|---|---|---|---|---|---|---|
| 5 | 2/1080 | 9/1110 | 20/1155 | 37/1190 | 79/1247 | 156/1293 |
| 6 | 1/1026 | 3/1046 | 12/1100 | 21/1137 | 63/1200 | 124/1267 |
| 7 | 0/966 | 2/992 | 5/1029 | 12/1069 | 44/1131 | 111/1226 |
| 8 | 0/903 | 1/926 | 3/959 | 9/994 | 28/1056 | 92/1177 |
| 9 | 0/846 | 0/872 | 0/897 | 3/936 | 14/994 | 66/1118 |
| 10 | 0/779 | 0/818 | 0/850 | 1/881 | 9/938 | 51/1057 |
| 11 | 0/722 | 0/764 | 0/798 | 0/826 | 3/883 | 36/994 |
| 12 | 0/658 | 0/701 | 0/738 | 0/763 | 2/813 | 24/919 |
| 13 | 0/606 | 0/641 | 0/681 | 0/712 | 2/754 | 20/851 |
| 14 | 0/550 | 0/591 | 0/630 | 0/659 | 0/701 | 17/790 |
| 15 | 0/515 | 0/557 | 0/593 | 0/619 | 0/659 | 9/737 |
| 16 | 0/474 | 0/512 | 0/556 | 0/583 | 0/622 | 6/696 |
| 17 | 0/423 | 0/461 | 0/502 | 0/530 | 0/563 | 3/637 |
| 18 | 0/385 | 0/423 | 0/460 | 0/487 | 0/522 | 3/586 |
| 19 | 0/352 | 0/384 | 0/417 | 0/442 | 0/475 | 3/545 |
| 20 | 0/313 | 0/346 | 0/386 | 0/409 | 0/438 | 3/510 |

(Full tables with CI in `comeback_*.csv`.)

## 7. Model (b): totals, margin (spreads), OT

API (`tm.py`): `p_total_over(cur_total, secs_left, margin, line, period=1, pre_total=None, p0=0.5, rec_pts=None, rec_secs=None, poss=None, ft_owed=None, home_pf=None, away_pf=None)` = P(final total > line);
`p_total_ge`, `p_margin_over(..., spread)` = P(final home margin > spread), `total_quantile`, `margin_quantile`, `p_ot(margin, secs_left, cur_total, period, ...)`.
Final total/margin include overtime. `pace_feats` = (`rec_pts`, `rec_secs`: points in the last <= 360 s) plus the implied season pace via `cur_total/elapsed`; `pre_total` is the pregame expected total (put
the market over/under here); defaults 226.

Structure: HistGradientBoosting regressor for the mean of *remaining* points / margin change (features: seconds left, OT flag, elapsed, current total, margin, |margin|, pre_total, p0,
observed pace, last-6-min pace, possession, free throws owed, period fouls), a second regressor for the absolute residual (scale), and the **empirical distribution of out-of-fold standardized
residuals**, tabulated by seconds-left bucket x closeness regime (|margin| <5/5-9/10-17/>=18; for margin also the sign) and interpolated in log-time, with exponential tails past the 0.03 %/99.97 % quantiles. OOF = 3 season-pair folds
over 2019-20..2024-25. Integer outcomes: `P(T > L) = P(T >= floor(L)+1)` (an integer line pushes). Clock 0 with a decided game returns 0/1.
OT: HGB classifier of P(reaches OT | regulation state); 2025-26 log-loss 0.185 (base rate 0.046).

Accuracy of the point forecast on 2025-26 states: total MAE 8.94 (bias -0.75; naive pace extrapolation MAE 15.04); last 5 min MAE 4.69 (naive 4.70, i.e. no skill vs pace in the last 5 minutes);
margin MAE 6.91, bias -0.06. 2026-27: total bias -0.84, margin bias -0.56
(final totals have run ~0.8 pts above the model for two seasons; scoring drift is not modelled).

**Calibration protocol:** for every 2025-26 state (all states with <= 12 min left, 34 % of the others) and for lines at `center + c*sigma`, c in {-2.5..2.5} step 0.5 (rounded to x.5), P(over) vs outcome. Favorite-side
tails, independent games as in section 6. Totals (`total_tail_202526.csv`):

| bin | n states | n indep. | mean pred | obs rate | 95% CI | losses (expected) |
|---|---|---|---|---|---|---|
| [0.500,0.750) | 966,651 | 1,312 | 0.6492 | 0.6341 | 0.6077-0.6598 | 480 (460.2) |
| [0.750,0.900) | 1,247,769 | 1,312 | 0.8804 | 0.8880 | 0.8697-0.9039 | 147 (157.0) |
| [0.900,0.950) | 633,863 | 1,312 | 0.9440 | 0.9497 | 0.9365-0.9603 | 66 (73.5) |
| [0.950,0.970) | 352,730 | 1,312 | 0.9676 | 0.9657 | 0.9544-0.9743 | 45 (42.5) |
| [0.970,0.980) | 241,766 | 1,312 | 0.9769 | 0.9809 | 0.9720-0.9871 | 25 (30.3) |
| [0.980,0.990) | 90,453 | 1,312 | 0.9804 | 0.9809 | 0.9720-0.9871 | 25 (25.7) |
| [0.990,0.995) | 25,983 | 783 | 0.9906 | 0.9872 | 0.9767-0.9930 | 10 (7.4) |
| [0.995,0.999) | 12,525 | 535 | 0.9959 | 0.9981 | 0.9895-0.9997 | 1 (2.2) |
| [0.999,1.000) | 2,149 | 386 | 0.9993 | 1.0 | 0.9901-1.0000 | 0 (0.3) |

Totals, 2026-27 to date:

| bin | n states | n indep. | mean pred | obs rate | 95% CI | losses (expected) |
|---|---|---|---|---|---|---|
| [0.500,0.750) | 247,464 | 329 | 0.6493 | 0.6049 | 0.5511-0.6562 | 130 (115.4) |
| [0.750,0.900) | 318,805 | 329 | 0.8806 | 0.8723 | 0.8319-0.9042 | 42 (39.3) |
| [0.900,0.950) | 163,131 | 329 | 0.9440 | 0.9422 | 0.9116-0.9627 | 19 (18.4) |
| [0.950,0.970) | 91,108 | 329 | 0.9675 | 0.9818 | 0.9608-0.9916 | 6 (10.7) |
| [0.970,0.980) | 60,829 | 329 | 0.9769 | 0.9696 | 0.9450-0.9834 | 10 (7.6) |
| [0.980,0.990) | 23,977 | 329 | 0.9804 | 0.9757 | 0.9528-0.9876 | 8 (6.5) |
| [0.990,0.995) | 7,020 | 210 | 0.9906 | 0.9952 | 0.9735-0.9992 | 1 (2.0) |
| [0.995,0.999) | 3,188 | 141 | 0.9959 | 0.9858 | 0.9498-0.9961 | 2 (0.6) |
| [0.999,1.000) | 569 | 93 | 0.9994 | 1.0 | 0.9603-1.0000 | 0 (0.1) |

Margin / spreads (`margin_tail_202526.csv`; the single-game top bin is noise):

| bin | n states | n indep. | mean pred | obs rate | 95% CI | losses (expected) |
|---|---|---|---|---|---|---|
| [0.500,0.750) | 1,006,187 | 1,312 | 0.6600 | 0.6494 | 0.6232-0.6747 | 460 (446.0) |
| [0.750,0.900) | 1,188,456 | 1,312 | 0.8796 | 0.8689 | 0.8496-0.8861 | 172 (157.9) |
| [0.900,0.950) | 619,045 | 1,312 | 0.9360 | 0.9261 | 0.9106-0.9390 | 97 (84.0) |
| [0.950,0.970) | 409,897 | 1,312 | 0.9679 | 0.9619 | 0.9501-0.9710 | 50 (42.1) |
| [0.970,0.980) | 267,414 | 1,312 | 0.9710 | 0.9779 | 0.9684-0.9846 | 29 (38.1) |
| [0.980,0.990) | 77,613 | 1,312 | 0.9806 | 0.9855 | 0.9775-0.9907 | 19 (25.4) |
| [0.990,0.995) | 4,384 | 628 | 0.9909 | 0.9936 | 0.9837-0.9975 | 4 (5.7) |
| [0.995,0.999) | 889 | 240 | 0.9956 | 0.9958 | 0.9768-0.9993 | 1 (1.1) |
| [0.999,1.000) | 4 | 1 | 0.9991 | 0.0 | 0.0000-0.7935 | 1 (0.0) |

Margin, 2026-27 to date:

| bin | n states | n indep. | mean pred | obs rate | 95% CI | losses (expected) |
|---|---|---|---|---|---|---|
| [0.500,0.750) | 257,356 | 329 | 0.6592 | 0.5957 | 0.5419-0.6474 | 133 (112.1) |
| [0.750,0.900) | 304,138 | 329 | 0.8791 | 0.8845 | 0.8454-0.9147 | 38 (39.8) |
| [0.900,0.950) | 158,653 | 329 | 0.9360 | 0.9331 | 0.9008-0.9554 | 22 (21.1) |
| [0.950,0.970) | 104,000 | 329 | 0.9679 | 0.9666 | 0.9411-0.9812 | 11 (10.5) |
| [0.970,0.980) | 70,024 | 329 | 0.9710 | 0.9726 | 0.9488-0.9855 | 9 (9.6) |
| [0.980,0.990) | 20,762 | 329 | 0.9806 | 0.9939 | 0.9781-0.9983 | 2 (6.4) |
| [0.990,0.995) | 983 | 140 | 0.9909 | 0.9929 | 0.9607-0.9987 | 1 (1.3) |
| [0.995,0.999) | 175 | 51 | 0.9956 | 1.0 | 0.9300-1.0000 | 0 (0.2) |

By seconds-left bucket (2025-26, favorite prob in 0.90-0.95/0.95-0.97/0.97-0.99/0.99+; cells >= 40 indep. games): `total_tail_by_secs_202526.csv`, `margin_tail_by_secs_202526.csv`.

Quantile coverage (fraction of finals <= model q-quantile; ideal = q; integer outcomes make the realized value slightly >= q), totals 2025-26:

| secs left | q=0.01 | q=0.05 | q=0.1 | q=0.25 | q=0.5 | q=0.75 | q=0.9 | q=0.95 | q=0.99 |
|---|---|---|---|---|---|---|---|---|---|
| [0, 30) | 0.0062 | 0.0401 | 0.0947 | 0.2605 | 0.5367 | 0.7865 | 0.9118 | 0.9590 | 0.9910 |
| [30, 60) | 0.0055 | 0.0443 | 0.0999 | 0.2784 | 0.5410 | 0.7929 | 0.9211 | 0.9614 | 0.9909 |
| [60, 120) | 0.0043 | 0.0441 | 0.0923 | 0.2542 | 0.5232 | 0.7762 | 0.9186 | 0.9620 | 0.9893 |
| [120, 300) | 0.0047 | 0.0407 | 0.0920 | 0.2480 | 0.5092 | 0.7772 | 0.9121 | 0.9519 | 0.9877 |
| [300, 720) | 0.0093 | 0.0492 | 0.0960 | 0.2516 | 0.5220 | 0.7715 | 0.9136 | 0.9593 | 0.9896 |
| [720, 1440) | 0.0131 | 0.0546 | 0.1080 | 0.2653 | 0.5406 | 0.7829 | 0.9125 | 0.9575 | 0.9912 |
| [1440, 2881) | 0.0088 | 0.0480 | 0.1013 | 0.2648 | 0.5372 | 0.7853 | 0.9212 | 0.9624 | 0.9922 |

Margin 2025-26:

| secs left | q=0.01 | q=0.05 | q=0.1 | q=0.25 | q=0.5 | q=0.75 | q=0.9 | q=0.95 | q=0.99 |
|---|---|---|---|---|---|---|---|---|---|
| [0, 30) | 0.0074 | 0.0343 | 0.0714 | 0.2064 | 0.4761 | 0.7640 | 0.9162 | 0.9659 | 0.9964 |
| [30, 60) | 0.0055 | 0.0351 | 0.0800 | 0.2266 | 0.4782 | 0.7574 | 0.9196 | 0.9619 | 0.9949 |
| [60, 120) | 0.0061 | 0.0382 | 0.0855 | 0.2251 | 0.4932 | 0.7457 | 0.9065 | 0.9586 | 0.9935 |
| [120, 300) | 0.0061 | 0.0410 | 0.0983 | 0.2437 | 0.4962 | 0.7542 | 0.9084 | 0.9576 | 0.9923 |
| [300, 720) | 0.0075 | 0.0434 | 0.0927 | 0.2479 | 0.5003 | 0.7475 | 0.9024 | 0.9526 | 0.9914 |
| [720, 1440) | 0.0091 | 0.0497 | 0.1021 | 0.2432 | 0.4982 | 0.7530 | 0.9040 | 0.9576 | 0.9915 |
| [1440, 2881) | 0.0103 | 0.0537 | 0.1093 | 0.2543 | 0.4953 | 0.7456 | 0.9056 | 0.9578 | 0.9943 |

Known weaknesses: the bulk 0.50-0.75 bin is mildly over-confident (totals 0.649 pred / 0.634 obs in 2025-26, 0.605 in 2026-27; margin similar) - consistent with the scoring-level drift; the >= 0.99 totals/margin
cells have few independent games (see tables), so tail claims there are weak; in the last 60 s, over-lines far above the expected total (intentional-foul sequences) are the place to be careful.

## 8. Model (c): player remaining pts / reb / ast

`player.p_player_ge(stat, cur, k, mins_played, secs_left, margin, rate_pm=None, exp_min=None, on_court=1, starter=0, pstart=None, ngames=30, others=None, p0_team=0.5, pre_total=None)` = P(final >= k);
`p_player_over(stat, cur, line, ...)` = P(final > line). `margin` is the player's own team lead; `secs_left` regulation seconds left (OT not separately modelled).

Per-play cumulative stream built from the play feed (points = score value of made shots/FTs credited to participant 1; assists = scoring non-FT plays whose text contains "assists" credited to
participant 2; rebounds = Offensive/Defensive Rebound plays with a player participant, team rebounds excluded; minutes = starters on court at tip +
substitution events (participant 1 enters, participant 2 leaves)).

**Reconciliation of the stream against the final box score (exact-match rate per player-game; season = end year, 2020 = 2019-20):**

| season | n_player_games | pts_exact | reb_exact | ast_exact | all3_exact | min_mae | min_within1 |
|---|---|---|---|---|---|---|---|
| 2020 | 23,898 | 0.9450 | 0.9904 | 0.9985 | 0.9351 | 0.483 | 0.9695 |
| 2021 | 24,731 | 0.9995 | 0.9927 | 0.9988 | 0.9911 | 0.269 | 0.9971 |
| 2022 | 27,778 | 0.9995 | 0.9913 | 0.9982 | 0.9890 | 0.265 | 0.9978 |
| 2023 | 27,431 | 0.9989 | 0.9950 | 0.9971 | 0.9915 | 0.269 | 0.9956 |
| 2024 | 27,996 | 0.9994 | 0.9933 | 0.9977 | 0.9906 | 0.262 | 0.9981 |
| 2025 | 28,061 | 0.9996 | 0.9930 | 0.9970 | 0.9898 | 0.266 | 0.9975 |
| 2026 | 28,389 | 0.9992 | 0.9925 | 0.9970 | 0.9890 | 0.263 | 0.9979 |
| 2027 | 7,259 | 0.9992 | 0.9906 | 0.9955 | 0.9854 | 0.267 | 0.9956 |
| ALL | 195,543 | 0.9927 | 0.9926 | 0.9977 | 0.9833 | 0.292 | 0.9939 |

Overall pts 99.27 %, reb 99.26 %, ast 99.77 % exact (>= 97 % each), all three at once 98.33 %. **Exception: 2019-20 points are only
94.5 % exact** (and all-three 93.5 %), below the 97 % bar - ESPN's participant attribution was worse that season. Minutes from substitution tracking: mean abs error 0.29 min vs box (box minutes are integers).
Training/eval snapshots use only player-games whose stream total for that stat equals the box total (so the "current" count is trustworthy), which removes ~0.7 % of player-games for pts/reb.

Model: snapshots every 120 game-seconds (3.9 M) for players with a box line who are on court, started, or have already played at that moment (so a bench player is not 'selected' by playing later).
Causal pregame priors per player (EWMA, decay 0.93/game, shrunk to league rates: per-minute rate, expected minutes, start probability, games played). Remaining stat ~ NegBin: mean from a Poisson
gradient-boosted model on `[cur, minutes so far, secs left, on court, starter, team margin, |margin|, prior rate, expected minutes, start prob., games, current rate, team p0, pre_total, other two stats]`,
dispersion by mean bucket, then isotonic calibration per (stat, seconds-left bucket) of P(final >= k) for standard lines, fitted on the held-out 2023-24/2024-25 seasons (mean model: 2019-20..2022-23).

Evaluation on 2025-26 (10.8 M (snapshot, line) rows, lines pts 5..40, reb 3..15, ast 3..13, only snapshots where the line is not yet reached): log-loss 0.1701
(pts 0.1847, reb 0.1900, ast 0.1297; positive rate 0.130).
Favorite-side tails; "n indep." = independent (player, game, line) first-entry clusters - NOTE the lines of one player-game and the players of one game are correlated, so these CIs are narrower than a game-level CI would be:

| bin | n states | n indep. | mean pred | obs rate | 95% CI | losses (expected) |
|---|---|---|---|---|---|---|
| [0.500,0.750) | 1,364,549 | 162,648 | 0.6488 | 0.6496 | 0.6473-0.6520 | 56984 (57121.2) |
| [0.750,0.900) | 1,218,217 | 224,150 | 0.8223 | 0.8197 | 0.8181-0.8213 | 40420 (39841.6) |
| [0.900,0.950) | 733,993 | 213,362 | 0.9242 | 0.9196 | 0.9185-0.9208 | 17146 (16181.8) |
| [0.950,0.970) | 480,609 | 190,536 | 0.9595 | 0.9570 | 0.9561-0.9579 | 8195 (7710.1) |
| [0.970,0.990) | 908,980 | 242,243 | 0.9790 | 0.9765 | 0.9759-0.9771 | 5683 (5085.8) |
| [0.990,0.999) | 1,588,358 | 301,304 | 0.9942 | 0.9926 | 0.9923-0.9929 | 2225 (1759.5) |
| [0.999,1.000) | 4,479,235 | 396,588 | 0.9996 | 0.9993 | 0.9992-0.9994 | 274 (162.8) |

2026-27 to date:

| bin | n states | n indep. | mean pred | obs rate | 95% CI | losses (expected) |
|---|---|---|---|---|---|---|
| [0.500,0.750) | 342,855 | 41,066 | 0.6490 | 0.6554 | 0.6507-0.6599 | 14153 (14412.2) |
| [0.750,0.900) | 307,113 | 56,803 | 0.8223 | 0.8234 | 0.8202-0.8265 | 10033 (10093.5) |
| [0.900,0.950) | 185,247 | 54,204 | 0.9241 | 0.9213 | 0.9190-0.9235 | 4266 (4113.8) |
| [0.950,0.970) | 121,833 | 48,573 | 0.9595 | 0.9588 | 0.9570-0.9606 | 2000 (1964.9) |
| [0.970,0.990) | 232,029 | 61,663 | 0.9790 | 0.9770 | 0.9758-0.9782 | 1417 (1297.1) |
| [0.990,0.999) | 405,216 | 77,245 | 0.9942 | 0.9930 | 0.9924-0.9936 | 539 (451.7) |
| [0.999,1.000) | 1,171,623 | 101,859 | 0.9996 | 0.9994 | 0.9992-0.9995 | 62 (42.1) |

Reading: calibrated up to ~0.97; from 0.90 up it is mildly overconfident (1.06x the predicted losses at 0.90-0.95) and in the extreme tails clearly so: at >= 0.99 the model loses ~1.3x (0.99-0.999) to ~1.7x (>= 0.999) as many as predicted (unmodelled
injury / ejection / sit-out events are the likely cause). Treat player probabilities above 0.99 as <= 0.99. Full per-bucket calibration: `player_calib_202526.csv`, `player_calib_overall_202526.csv`.

## 9. Verification on 3 random 2025-26 games (seed 20261209)

| espn_id | game | header final (away-home) | last-play final | equal | plays | wallclock monotone (non-decreasing) | backward steps | tip->end (min) |
|---|---|---|---|---|---|---|---|---|
| 401810399 | LAC@DET 2026-01-11 | 98-92 | 98-92 | True | 514 | False | 1 | 147 |
| 401869192 | PHX@OKC 2026-04-19 | 84-119 | 84-119 | True | 477 | False | 4 | 141 |
| 401809962 | MIL@CLE 2025-10-26 | 113-118 | 113-118 | True | 519 | False | 6 | 155 |

Plays' final scores equal the header finals in all 3. Game clock/elapsed and scores are monotone in all 3. **Wallclock is NOT strictly monotone in these games** (1, 4 and 6 backward steps of a few seconds - the 0.7-0.8 % phenomenon in section 2), so the check "wallclocks monotone" fails literally;
it holds after a running max.

## 10. Caveats / things to know before using this

1. The play-by-play final score differs from ESPN's header final in 59 games (0.64 %, `pbp_complete=False`), so the stream can disagree with official final stats; resolution-relevant numbers should come from the official box. ESPN's running score can also be stale for a few plays after a basket (3,736 games affected before repair).
2. Elo p0 is a weak prior; substitute the market's pregame price via `p0` (the in-game structure treats it as pregame drift, `m0 = 13 * Phi^-1(p0)` points over the game). The model was never fit with market priors, so its shrinkage of the prior toward the in-game state is calibrated to Elo-quality priors.
3. Win-prob model is calibrated per *play-state*, not per wall-clock second; dead-ball states with many plays at the same clock (free-throw sequences) are over-represented relative to clock time.
4. Possession is rule-derived (98.2 % next-action agreement) and unknown/tentative in ~2 %/21 % of states; tentative possession after misses is assigned to the defense.
5. ESPN wallclock lag vs real time is not identified by this data; 2026-27 wallclock is bursty (section 3).
6. Totals have a ~+0.8 pt (actual above model) bias in the two most recent seasons; margin has a small negative bias in 2026-27 (home margin lower than modelled).
7. Player model: OT not separately fit; players' foul trouble, injuries and coach-specific rest rules are not features (they drive the overconfident tails).
8. `player_models.pkl` / `tm_models.pkl` are scikit-learn pickles (sklearn 1.9); `wp_params.json` is portable. Refit with `fit_*.py` if the sklearn major version changes.
9. Not done / out of scope: per-play cumulative player stat stream persisted for all plays (only 120-s snapshots + final reconciliation are stored); Polymarket prices; latency measurement.
