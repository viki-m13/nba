#!/usr/bin/env python3
"""Causal pregame features (p0, pre_margin, pre_total) for the rebuilt corpus WITHOUT refitting: the saved hyper-parameters in results/espn/pregame_params.json
(fit on seasons <= 2024-25) are applied to ratings rolled forward through every game since 2019-20 (scoreboard scores).  Same code path as src/espn/pregame.py.
Writes corpus/pregame.parquet and prints a reproduction check against the saved held-out evaluation (2025-26 logloss / total RMSE)."""
import sys, json
sys.path.insert(0, "/home/user/nba/src/espn")
import numpy as np, pandas as pd
from pregame import run_elo, ll
IDX = "/home/user/nbadata/espn/index"; ROOT = "/home/user/nbadata/espn/corpus"
P = json.load(open("/home/user/nba/results/espn/pregame_params.json"))
rows = [json.loads(l) for l in open(f"{IDX}/scoreboard.jsonl")]
g = pd.DataFrame(rows).drop_duplicates("espn_id", keep="last")
g = g[g.stype.isin([2, 3, 5]) & (g.status == "STATUS_FINAL") & g.h_id.astype(str).str.isdigit() & g.a_id.astype(str).str.isdigit()]
g = g[(g.h_id.astype(int) <= 30) & (g.a_id.astype(int) <= 30)].copy()
g["season"] = g.season_year.astype(int); g["date_utc"] = pd.to_datetime(g.date, utc=True)
g["h_score"] = pd.to_numeric(g.h_score, errors="coerce"); g["a_score"] = pd.to_numeric(g.a_score, errors="coerce")
g["home_win"] = (g.h_score > g.a_score).astype(float); g["neutral"] = g.neutral.fillna(False).astype(bool)
g = g.sort_values(["date_utc", "espn_id"]).reset_index(drop=True)
eh, ea = run_elo(g, P["K"], P["hca"], P["carry"])
d = eh - ea
g["p0"] = 1 / (1 + np.exp(-(P["logit_a"] + P["logit_b"] * d / 100.0)))
g["pre_margin"] = P["margin_coef"][0] + P["margin_coef"][1] * d / 100.0
tot = (g.h_score + g.a_score).values
alpha = 1 - 0.5 ** (1 / P["total_halflife"]); team = {}; lg_sum = 0.0; lg_n = 0; prev = None
pre_h = np.zeros(len(g)); pre_a = np.zeros(len(g))
for i in range(len(g)):
    if g.season.values[i] != prev:
        prev = g.season.values[i]
        for k in team: team[k] = 0.5 * team[k] + 0.5 * (lg_sum / lg_n if lg_n else 220.0)
    lg = lg_sum / lg_n if lg_n else 220.0
    pre_h[i] = team.get(g.h_id.values[i], lg); pre_a[i] = team.get(g.a_id.values[i], lg)
    if np.isfinite(tot[i]):
        for t in (g.h_id.values[i], g.a_id.values[i]): team[t] = team.get(t, lg) + alpha * (tot[i] - team.get(t, lg))
        lg_sum += tot[i]; lg_n += 1
raw = 0.5 * (pre_h + pre_a)
g["pre_total"] = P["total_coef"][0] + P["total_coef"][1] * raw
games = pd.read_parquet(f"{ROOT}/games.parquet", columns=["espn_id"])
out = g[g.espn_id.isin(games.espn_id)][["espn_id", "p0", "pre_margin", "pre_total"]]
out.to_parquet(f"{ROOT}/pregame.parquet", compression="zstd", index=False)
print("pregame rows", len(out), "of corpus games", len(games), "history games", len(g))
# reproduction check on 2025-26 (saved eval: logloss, total_rmse)
m = (g.season == 2026).values; y = g.home_win.values[m]; p = g.p0.values[m]
print("2025-26 n", m.sum(), "logloss %.4f (saved %.4f)" % (ll(y, p), P["eval"]["2025-26"]["logloss"]), "total_rmse %.3f (saved %.3f)" % (
    np.sqrt(np.nanmean((g.pre_total.values[m] - tot[m]) ** 2)), P["eval"]["2025-26"]["total_rmse"]), "n saved", P["eval"]["2025-26"]["n"])
