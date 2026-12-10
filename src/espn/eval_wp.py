#!/usr/bin/env python3
"""Out-of-sample win-prob evaluation on 2025-26 (season==2026) [+ 2026-27 as extra]. No market prices used."""
import sys, json, numpy as np, pandas as pd
sys.path.insert(0, "/home/user/nba/src/espn")
import wp, evalutil as ev
R = "/home/user/nba/results/espn"
s = pd.read_parquet("/home/user/nbadata/espn/corpus/states.parquet")
def ll(y, p):
    p = np.clip(p, 1e-9, 1 - 1e-9); return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))
out = {}
for nm, sea in (("2025-26", 2026), ("2026-27_to_date", 2027), ("2024-25_in_sample", 2025)):
    d = s[s.season == sea].copy()
    d["p"] = wp.win_prob(d.margin.values, d.t.values, d.period.values, d.p0.values, d.poss_home.values, d.ft_owed_home.values, d.poss_pending.values)
    base = wp.win_prob(d.margin.values, d.t.values, d.period.values, d.p0.values)  # no possession info
    e = d[d.espn_wp.notna()]
    out[nm] = dict(n_states=len(d), n_games=int(d.espn_id.nunique()), logloss=ll(d.y.values, d.p.values),
                   brier=float(np.mean((d.p - d.y) ** 2)), logloss_no_poss=ll(d.y.values, base),
                   espn_wp_logloss_same_rows=ll(e.y.values, e.espn_wp.values), ours_logloss_same_rows=ll(e.y.values, e.p.values),
                   espn_wp_brier_same_rows=float(np.mean((e.espn_wp - e.y) ** 2)), ours_brier_same_rows=float(np.mean((e.p - e.y) ** 2)))
    tl = d[d.t <= 300]; out[nm]["logloss_last5min"] = ll(tl.y.values, tl.p.values)
    out[nm]["espn_logloss_last5min"] = ll(tl[tl.espn_wp.notna()].y.values, tl.espn_wp.dropna().values)
    tag = nm.replace("-", "").replace("_", "")
    ev.tail_table(d, by_bucket=False).to_csv(f"{R}/wp_tail_{tag}.csv", index=False)
    ev.tail_table(d, by_bucket=True).to_csv(f"{R}/wp_tail_by_secs_{tag}.csv", index=False)
    # espn benchmark tail table
    e2 = e.copy(); e2["p"] = e2.espn_wp
    ev.tail_table(e2, by_bucket=False).to_csv(f"{R}/wp_tail_espnwp_{tag}.csv", index=False)
    # decile calibration overall
    d["bin"] = pd.cut(d.p, np.linspace(0, 1, 21), include_lowest=True)
    cal = d.groupby("bin", observed=True).agg(n=("y", "size"), pred=("p", "mean"), obs=("y", "mean")).reset_index()
    cal.to_csv(f"{R}/wp_calib20_{tag}.csv", index=False)
    if sea == 2026:
        # calibration by p0 tercile in the last 10 minutes (pregame-prior sensitivity)
        late = d[d.t <= 600].copy(); late["p0b"] = pd.qcut(late.p0, 4)
        late["pb"] = pd.cut(late.p, [0, .05, .2, .4, .6, .8, .95, 1.0], include_lowest=True)
        late.groupby(["p0b", "pb"], observed=True).agg(n=("y", "size"), pred=("p", "mean"), obs=("y", "mean")).reset_index().to_csv(f"{R}/wp_late_by_p0_{tag}.csv", index=False)
json.dump(out, open(f"{R}/wp_eval_summary.json", "w"), indent=1)
print(json.dumps(out, indent=1))
# comeback tables: descriptive, three windows (train seasons, 2025-26, all)
s["lead_home"] = s.margin > 0
for nm, mk in (("train_2019-20_to_2024-25", s.season <= 2025), ("2025-26", s.season == 2026), ("all_incl_2026-27", s.season >= 0)):
    ct = ev.comeback_table(s[mk]); ct.to_csv(f"{R}/comeback_{nm}.csv", index=False)
