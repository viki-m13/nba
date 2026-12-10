#!/usr/bin/env python3
"""Out-of-sample (2025-26) evaluation of the player remaining-stat model."""
import sys, json, numpy as np, pandas as pd
sys.path.insert(0, "/home/user/nba/src/espn")
import player, fit_player, evalutil as ev
R = "/home/user/nba/results/espn"
sn = fit_player.build()
LINES = {"pts": [5, 10, 15, 20, 25, 30, 35, 40], "reb": [3, 5, 7, 9, 11, 13, 15], "ast": [3, 5, 7, 9, 11, 13]}
out = {}
for nm, sea in (("2025-26", 2026), ("2026-27_to_date", 2027)):
    d0 = sn[sn.season == sea]
    tag = nm.replace("-", "").replace("_", "")
    allrows = []
    for stat in player.STATS:
        d = d0[(d0["s_" + stat] == d0["b_" + stat]).values]            # stream reconciles with box (see report)
        others = [s for s in player.STATS if s != stat]
        for k in LINES[stat]:
            x = d[d[stat] < k]
            if not len(x): continue
            p = player.p_player_ge(stat, x[stat].values, k, x.mins.values, x.secs_left.values, x.tmargin.values,
                                   rate_pm=x["rate_" + stat].values, exp_min=x.exp_min.values, on_court=x.on_court.values,
                                   starter=x.starter.values, pstart=x.pstart.values, ngames=x.ngames.values,
                                   others=(x[others[0]].values, x[others[1]].values), p0_team=x.p0_team.values, pre_total=x.pre_total.values)
            allrows.append(pd.DataFrame(dict(stat=stat, k=k, key=x.espn_id.astype(str).values + "_" + x.athlete_id.astype(str).values + "_" + stat + str(k),
                                             espn_id=x.espn_id.values, elapsed=x.elapsed.values, t=x.secs_left.values, p=p,
                                             y=(x["b_" + stat].values >= k).astype(int), cur=x[stat].values, mins=x.mins.values)))
    L = pd.concat(allrows, ignore_index=True).sort_values(["key", "elapsed"], kind="stable")
    ll = lambda y, p: float(-np.mean(y * np.log(np.clip(p, 1e-9, 1)) + (1 - y) * np.log(np.clip(1 - p, 1e-9, 1))))
    res = {"rows": len(L), "logloss": ll(L.y.values, L.p.values), "brier": float(np.mean((L.p - L.y) ** 2)), "base_rate": float(L.y.mean())}
    for stat in player.STATS:
        a = L[L.stat == stat]; res[stat] = dict(rows=len(a), logloss=ll(a.y.values, a.p.values), brier=float(np.mean((a.p - a.y) ** 2)))
    out[nm] = res
    L["pb"] = pd.cut(L.p, [0, .01, .03, .05, .1, .2, .3, .4, .5, .6, .7, .8, .9, .95, .97, .99, 1.0], include_lowest=True)
    L["tb"] = pd.cut(L.t, [0, 300, 720, 1440, 2160, 2881], right=False)
    L.groupby(["stat", "tb", "pb"], observed=True).agg(n=("y", "size"), pred=("p", "mean"), obs=("y", "mean")).reset_index().to_csv(f"{R}/player_calib_{tag}.csv", index=False)
    L.groupby(["stat", "pb"], observed=True).agg(n=("y", "size"), pred=("p", "mean"), obs=("y", "mean")).reset_index().to_csv(f"{R}/player_calib_overall_{tag}.csv", index=False)
    # extreme tails: favorite side, independent (player,game,line) clusters
    ev.tail_table(L, gcol="key", by_bucket=False, edges=[0.5, 0.75, 0.9, 0.95, 0.97, 0.99, 0.999, 1.0000001]).to_csv(f"{R}/player_tail_{tag}.csv", index=False)
    # lopsided low-prob side too: P(over) in (0, 0.05]  (long-shot calibration)
json.dump(out, open(f"{R}/player_eval_summary.json", "w"), indent=1)
print(json.dumps(out, indent=1))
