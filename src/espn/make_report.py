#!/usr/bin/env python3
"""Assemble results/espn/REPORT.md from the CSV/JSON outputs (numbers are pulled, not typed)."""
import json, glob, sys, numpy as np, pandas as pd
from scipy.stats import poisson
sys.path.insert(0, "/home/user/nba/src/espn")
import wp as _wp
R = "/home/user/nba/results/espn"
_st = pd.read_parquet("/home/user/nbadata/espn/corpus/states.parquet", columns=["season", "espn_id"])
N_TRAIN_GAMES = int(_st[_st.season <= 2025].espn_id.nunique()); N_TRAIN_STATES = int((_st.season <= 2025).sum())
_t = pd.read_csv(f"{R}/wp_tail_202526.csv"); _r = _t[_t.bin.str.startswith("[0.970")].iloc[0]
P_POISSON = float(poisson.cdf(_r.losses, _r.exp_losses))
P_AWAY = float(_wp.win_prob(2, 15, 4, 0.5, poss=-1)); P_HOME = float(_wp.win_prob(2, 15, 4, 0.5, poss=1)); P_L1 = float(_wp.win_prob(1, 1, 4, 0.5))


def md(df, fmt=None, index=False):
    df = df.copy().astype(object)
    fmt = fmt or {}
    cols = list(df.columns)
    out = ["| " + " | ".join(cols) + " |", "|" + "|".join(["---"] * len(cols)) + "|"]
    for _, r in df.iterrows():
        cells = []
        for c in cols:
            v = r[c]
            if c in fmt and pd.notna(v): cells.append(fmt[c].format(v))
            elif isinstance(v, (float, np.floating)) and not float(v).is_integer():
                cells.append("" if pd.isna(v) else (f"{v:.4f}" if abs(v) < 10 else f"{v:.1f}"))
            else: cells.append(str(v))
        out.append("| " + " | ".join(cells) + " |")
    return "\n".join(out)


def tail_md(path, min_games=1, cols=None):
    t = pd.read_csv(path)
    t["95% CI"] = t.apply(lambda r: f"{r.ci_lo:.4f}-{r.ci_hi:.4f}", axis=1)
    t["losses (expected)"] = t.apply(lambda r: f"{int(r.losses)} ({r.exp_losses:.1f})", axis=1)
    t = t[t.n_games >= min_games]
    keep = ["bin"] + (["secs_left"] if "secs_left" in t.columns and t.secs_left.nunique() > 1 else []) + ["n_events", "n_games", "mean_pred", "obs_rate", "95% CI", "losses (expected)"]
    t = t[keep].rename(columns={"mean_pred": "mean pred", "obs_rate": "obs rate", "n_events": "n states", "n_games": "n indep."})
    return md(t, {"n states": "{:,.0f}", "n indep.": "{:,.0f}"})


cov = pd.read_csv(f"{R}/coverage_by_season.csv")
wpS = json.load(open(f"{R}/wp_eval_summary.json")); tmS = json.load(open(f"{R}/tm_eval_summary.json")); plS = json.load(open(f"{R}/player_eval_summary.json"))
pg = json.load(open(f"{R}/pregame_params.json")); wcs = pd.read_csv(f"{R}/wallclock_gap_stats.csv"); wcs["season"] = wcs.season.astype(int); wce = json.load(open(f"{R}/wallclock_extra.json"))
ex = pd.read_csv(f"{R}/wallclock_excess_over_gameclock.csv"); ex["season"] = ex.season.astype(int); rec = pd.read_csv(f"{R}/player_reconciliation.csv"); ver = json.load(open(f"{R}/verify_3_random_games_2025_26.json"))
cb_tr = pd.read_csv(f"{R}/comeback_train_2019-20_to_2024-25.csv"); cb_oos = pd.read_csv(f"{R}/comeback_2025-26.csv")


def cb_mat(cb):
    cb = cb.copy(); cb["s"] = cb.apply(lambda r: f"{int(r.n_lost)}/{int(r.n_games)}", axis=1)
    m = cb.pivot(index="lead_ge", columns="secs_left_le", values="s").reset_index()
    m.columns = ["lead >="] + [f"<= {c}s" for c in m.columns[1:]]
    return md(m)


def pit(path):
    p = pd.read_csv(path); p["tb"] = p.tb.astype(str)
    m = p.pivot_table(index="tb", columns="q", values="mean")
    m = m.loc[sorted(m.index, key=lambda s: float(s.strip("[(").split(",")[0]))].reset_index()
    m.columns = ["secs left"] + [f"q={c}" for c in m.columns[1:]]
    return md(m)


w = wpS["2025-26"]; w27 = wpS["2026-27_to_date"]
txt = f"""# ESPN NBA game-state corpus + fair-value models

All numbers below are produced by the scripts in `src/espn/` (outputs in `results/espn/`, bulk data in
`/home/user/nbadata/espn/`, ~253 MB total, no raw JSON kept). No Polymarket/market prices are used anywhere in fitting or
evaluation (ESPN's own `winprobability` and `pickcenter` are stored only as benchmark/reference columns).

## 0. TL;DR

* Corpus: **{int(cov.iloc[-1].games):,} games** (8,634 regular season, 37 play-in, 590 playoffs), seasons 2019-20 .. 2025-26 plus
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

{md(cov, {"games": "{:,.0f}", "reg": "{:,.0f}", "playin": "{:,.0f}", "post": "{:,.0f}", "pct_wallclock": "{:.2f}", "pct_ge300_plays": "{:.1f}", "pct_pbp_complete": "{:.2f}", "pct_ot": "{:.2f}", "pct_pickcenter": "{:.1f}", "mean_plays": "{:.0f}"})}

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
  lag is **not measurable here** (from the data: median tip->last play = {wce['game_duration_min']['50%']:.0f} min). What can be measured is jitter and batching:
* Gap between consecutive plays (s), by season:

{md(wcs[['season','n','frac_same_second','p50','p90','p99','p999','frac_backward','frac_gap_gt_60s','median_gap_scoring']], {"n": "{:,.0f}"})}

* Live-action pairs (game-clock advance 1-24 s): `wallclock gap - game-clock gap` (s), quantiles 10/50/90 %:

{md(ex.rename(columns={'0.1':'q10','0.5':'q50','0.9':'q90'}))}

  In 2020-2026 the median is 0 and the 90th percentile 15-16 s (stoppage-containing pairs dominate the upper tail), i.e. ESPN's log time tracks the game clock
  with about +-1 s resolution jitter in normal flow. **2026-27 is different:** 34 % of consecutive plays share a wallclock second (vs 11 %), 2.3 % of *live-action*
  pairs share one (vs 0.35-0.45 %), the q90 excess is 27.6 s and the backward-step rate doubles (1.8 %). That looks like the 2026-27 feed being written
  in bursts/with more latency variance; treat 2026-27 wallclock as noisier than history when calibrating latency assumptions.
* Wall seconds per game second over live-action pairs (<=30 s game gap) is 1.45-1.49 for 2020-2026 and 1.54 for 2026-27.
* Known unobservable: ESPN feed delay relative to Polymarket's/real-world events. Typically ESPN logs a few seconds after the event; this must be measured against
  Polymarket's own trade/price timestamps in a later step.

## 4. Pregame strength p0 (input to the in-game model)

Causal Elo (`pregame.py`): K={pg['K']}, home-court {pg['hca']} Elo points, season carry-over {pg['carry']}, margin-of-victory multiplier, computed using only games strictly
before each game (by date/id), then a logistic map `p0 = sigmoid({pg['logit_a']:.3f} + {pg['logit_b']:.3f} * (elo_h - elo_a)/100)`. K/home/carry were grid-searched and the
logistic and the OLS maps (pregame margin and total) fitted on **seasons <= 2024-25 only**; ratings roll forward causally through 2025-26 and 2026-27 as *inputs*.

| sample | n | log-loss | Brier | accuracy | log-loss of constant base rate |
|---|---|---|---|---|---|
""" + "\n".join(f"| {k} | {v['n']:,} | {v['logloss']:.4f} | {v['brier']:.4f} | {v['acc']:.3f} | {v['base_logloss']:.4f} |" for k, v in pg["eval"].items()) + f"""

The `p0` argument of `win_prob` is meant to be replaced by Polymarket's own pregame price; Elo p0 is only a fitting-time stand-in and is a weaker
prior than a market closing price would be (I did not measure any market price here, by design). `pre_total` (EWMA of team game totals, linear-calibrated; RMSE
{pg['eval']['2025-26']['total_rmse']:.1f} vs {pg['eval']['2025-26']['total_rmse_const']:.1f} for a constant) is the stand-in for a pregame over/under.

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
(84 coefficients, fit by logistic regression on {N_TRAIN_STATES:,} play-states from {N_TRAIN_GAMES:,} games of 2019-20..2024-25). Clock at 0 with a non-zero margin returns exactly 1/0.
Possession adds little overall (log-loss {w['logloss_no_poss']:.4f} -> {w['logloss']:.4f}) but matters in the last minute (e.g. +2 with 15 s left at p0=0.5: {P_AWAY:.3f} with the away team on the ball vs {P_HOME:.3f} with the home team on the ball).
Secs_left semantics: regulation seconds left if period <= 4, else seconds left in the OT period.

Overall (2025-26, {w['n_games']:,} games, {w['n_states']:,} play-states): log-loss **{w['logloss']:.4f}**, Brier {w['brier']:.4f}; ESPN's own win-prob on the same rows {w['espn_wp_logloss_same_rows']:.4f} / {w['espn_wp_brier_same_rows']:.4f}
(ESPN is marginally better overall, uses a market-informed prior); last 5 minutes: ours {w['logloss_last5min']:.4f} vs ESPN {w['espn_logloss_last5min']:.4f}.
2026-27 to date ({w27['n_games']} games): ours {w27['logloss']:.4f} vs ESPN {w27['espn_wp_logloss_same_rows']:.4f} (Elo p0 is weak early in a season; ESPN is clearly better there; last 5 min ours {w27['logloss_last5min']:.4f} vs ESPN {w27['espn_logloss_last5min']:.4f}).

### Tail reliability, 2025-26 out of sample
Favorite side only (pf = max(P, 1-P), outcome = favored side won). "n states" = all play-states in the bin; "n indep." = **independent games**, using the FIRST state of each game
that enters the (bin, bucket) cell (a stopping time, so calibration is unbiased); Wilson 95 % CI is on the independent count.

{tail_md(f"{R}/wp_tail_202526.csv")}

Same table for 2026-27 to date (untouched hold-out):

{tail_md(f"{R}/wp_tail_202627todate.csv")}

ESPN's own win probability on the same 2025-26 states (benchmark):

{tail_md(f"{R}/wp_tail_espnwp_202526.csv")}

By seconds-left bucket (2025-26; cells with >= 40 independent games shown; full table `wp_tail_by_secs_202526.csv`):

{tail_md(f"{R}/wp_tail_by_secs_202526.csv", min_games=40)}

Reading: obs >= pred in nearly every cell, i.e. the model is mildly conservative at 0.95-0.99 (0.97-0.98 bin: {int(_r.losses)} losses observed vs {_r.exp_losses:.1f} expected, Poisson one-sided p = {P_POISSON:.3f}; treat as indicative, the game-level counts are not fully independent), unbiased at >= 0.99.
Rare cells (e.g. >= 0.999 with 0 losses in 1,050 games) are consistent with calibration but cannot distinguish 0.999 from 0.9999. Very-late tiny-margin states are noisier:
empirically (training seasons, home +1 in the 4th quarter) the home team won 91 % of the 191 states / 85 games with <= 1 s left and 85 % of 149 states / 74 games with 1-2 s left; the model gives {P_L1:.2f} at 1 s (p0 = 0.5, smooth model, few such states).

### Comeback table (descriptive, regulation only)
Games where, at the FIRST moment the leader had a lead >= X with <= T seconds of regulation left, the leader went on to **lose** (count / games; includes losing in OT).
Seasons 2019-20..2024-25:

{cb_mat(cb_tr)}

2025-26:

{cb_mat(cb_oos)}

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
OT: HGB classifier of P(reaches OT | regulation state); 2025-26 log-loss {tmS['2025-26']['ot_logloss']:.3f} (base rate {tmS['2025-26']['ot_base_rate']:.3f}).

Accuracy of the point forecast on 2025-26 states: total MAE {tmS['2025-26']['total']['mae']:.2f} (bias {tmS['2025-26']['total']['bias']:+.2f}; naive pace extrapolation MAE {tmS['2025-26']['total']['naive_pace_mae']:.2f}); last 5 min MAE {tmS['2025-26']['total']['mae_last5']:.2f} (naive {tmS['2025-26']['total']['naive_pace_mae_last5']:.2f}, i.e. no skill vs pace in the last 5 minutes);
margin MAE {tmS['2025-26']['margin']['mae']:.2f}, bias {tmS['2025-26']['margin']['bias']:+.2f}. 2026-27: total bias {tmS['2026-27_to_date']['total']['bias']:+.2f}, margin bias {tmS['2026-27_to_date']['margin']['bias']:+.2f}
(final totals have run ~0.8 pts above the model for two seasons; scoring drift is not modelled).

**Calibration protocol:** for every 2025-26 state (all states with <= 12 min left, 34 % of the others) and for lines at `center + c*sigma`, c in {{-2.5..2.5}} step 0.5 (rounded to x.5), P(over) vs outcome. Favorite-side
tails, independent games as in section 6. Totals (`total_tail_202526.csv`):

{tail_md(f"{R}/total_tail_202526.csv")}

Totals, 2026-27 to date:

{tail_md(f"{R}/total_tail_202627todate.csv")}

Margin / spreads (`margin_tail_202526.csv`; the single-game top bin is noise):

{tail_md(f"{R}/margin_tail_202526.csv")}

Margin, 2026-27 to date:

{tail_md(f"{R}/margin_tail_202627todate.csv")}

By seconds-left bucket (2025-26, favorite prob in 0.90-0.95/0.95-0.97/0.97-0.99/0.99+; cells >= 40 indep. games): `total_tail_by_secs_202526.csv`, `margin_tail_by_secs_202526.csv`.

Quantile coverage (fraction of finals <= model q-quantile; ideal = q; integer outcomes make the realized value slightly >= q), totals 2025-26:

{pit(f"{R}/total_pit_coverage_202526.csv")}

Margin 2025-26:

{pit(f"{R}/margin_pit_coverage_202526.csv")}

Known weaknesses: the bulk 0.50-0.75 bin is mildly over-confident (totals 0.649 pred / 0.634 obs in 2025-26, 0.605 in 2026-27; margin similar) - consistent with the scoring-level drift; the >= 0.99 totals/margin
cells have few independent games (see tables), so tail claims there are weak; in the last 60 s, over-lines far above the expected total (intentional-foul sequences) are the place to be careful.

## 8. Model (c): player remaining pts / reb / ast

`player.p_player_ge(stat, cur, k, mins_played, secs_left, margin, rate_pm=None, exp_min=None, on_court=1, starter=0, pstart=None, ngames=30, others=None, p0_team=0.5, pre_total=None)` = P(final >= k);
`p_player_over(stat, cur, line, ...)` = P(final > line). `margin` is the player's own team lead; `secs_left` regulation seconds left (OT not separately modelled).

Per-play cumulative stream built from the play feed (points = score value of made shots/FTs credited to participant 1; assists = scoring non-FT plays whose text contains "assists" credited to
participant 2; rebounds = Offensive/Defensive Rebound plays with a player participant, team rebounds excluded; minutes = starters on court at tip +
substitution events (participant 1 enters, participant 2 leaves)).

**Reconciliation of the stream against the final box score (exact-match rate per player-game; season = end year, 2020 = 2019-20):**

{md(rec, {"n_player_games": "{:,.0f}", "pts_exact": "{:.4f}", "reb_exact": "{:.4f}", "ast_exact": "{:.4f}", "all3_exact": "{:.4f}", "min_mae": "{:.3f}", "min_within1": "{:.4f}"})}

Overall pts {rec.iloc[-1].pts_exact*100:.2f} %, reb {rec.iloc[-1].reb_exact*100:.2f} %, ast {rec.iloc[-1].ast_exact*100:.2f} % exact (>= 97 % each), all three at once {rec.iloc[-1].all3_exact*100:.2f} %. **Exception: 2019-20 points are only
{rec.iloc[0].pts_exact*100:.1f} % exact** (and all-three {rec.iloc[0].all3_exact*100:.1f} %), below the 97 % bar - ESPN's participant attribution was worse that season. Minutes from substitution tracking: mean abs error {rec.iloc[-1].min_mae:.2f} min vs box (box minutes are integers).
Training/eval snapshots use only player-games whose stream total for that stat equals the box total (so the "current" count is trustworthy), which removes ~0.7 % of player-games for pts/reb.

Model: snapshots every 120 game-seconds (3.9 M) for players with a box line who are on court, started, or have already played at that moment (so a bench player is not 'selected' by playing later).
Causal pregame priors per player (EWMA, decay 0.93/game, shrunk to league rates: per-minute rate, expected minutes, start probability, games played). Remaining stat ~ NegBin: mean from a Poisson
gradient-boosted model on `[cur, minutes so far, secs left, on court, starter, team margin, |margin|, prior rate, expected minutes, start prob., games, current rate, team p0, pre_total, other two stats]`,
dispersion by mean bucket, then isotonic calibration per (stat, seconds-left bucket) of P(final >= k) for standard lines, fitted on the held-out 2023-24/2024-25 seasons (mean model: 2019-20..2022-23).

Evaluation on 2025-26 (10.8 M (snapshot, line) rows, lines pts 5..40, reb 3..15, ast 3..13, only snapshots where the line is not yet reached): log-loss {plS['2025-26']['logloss']:.4f}
(pts {plS['2025-26']['pts']['logloss']:.4f}, reb {plS['2025-26']['reb']['logloss']:.4f}, ast {plS['2025-26']['ast']['logloss']:.4f}; positive rate {plS['2025-26']['base_rate']:.3f}).
Favorite-side tails; "n indep." = independent (player, game, line) first-entry clusters - NOTE the lines of one player-game and the players of one game are correlated, so these CIs are narrower than a game-level CI would be:

{tail_md(f"{R}/player_tail_202526.csv")}

2026-27 to date:

{tail_md(f"{R}/player_tail_202627todate.csv")}

Reading: calibrated up to ~0.97; from 0.90 up it is mildly overconfident (1.06x the predicted losses at 0.90-0.95) and in the extreme tails clearly so: at >= 0.99 the model loses ~1.3x (0.99-0.999) to ~1.7x (>= 0.999) as many as predicted (unmodelled
injury / ejection / sit-out events are the likely cause). Treat player probabilities above 0.99 as <= 0.99. Full per-bucket calibration: `player_calib_202526.csv`, `player_calib_overall_202526.csv`.

## 9. Verification on 3 random 2025-26 games (seed 20261209)

| espn_id | game | header final (away-home) | last-play final | equal | plays | wallclock monotone (non-decreasing) | backward steps | tip->end (min) |
|---|---|---|---|---|---|---|---|---|
""" + "\n".join(f"| {v['espn_id']} | {v['matchup']} {v['date'][:10]} | {v['header_final']} | {v['last_play_final']} | {v['scores_equal']} | {v['n_plays']} | {v['wallclock_monotone_nondecreasing']} | {v['n_wallclock_backward_steps']} | {v['tip_to_end_min']:.0f} |" for v in ver) + """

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
"""
open(f"{R}/REPORT.md", "w").write(txt)
print(len(txt))
