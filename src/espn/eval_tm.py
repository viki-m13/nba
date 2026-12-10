#!/usr/bin/env python3
"""Out-of-sample (2025-26) evaluation of totals / margin / OT models. No market prices used."""
import sys, json, numpy as np, pandas as pd
sys.path.insert(0, "/home/user/nba/src/espn")
import tm, evalutil as ev, fit_tm
R = "/home/user/nba/results/espn"
M = tm.load()
s = fit_tm.build_feats()
out = {}
for nm, sea in (("2025-26", 2026), ("2026-27_to_date", 2027)):
    d = s[s.season == sea].reset_index(drop=True)
    rng = np.random.default_rng(5)
    d = d[(d.t <= 720) | (rng.random(len(d)) < 0.34)].reset_index(drop=True)
    tag = nm.replace("-", "").replace("_", "")
    a = tm._args(d.cur_total.values, d.t.values, d.margin.values, d.period.values, d.pre_total.values, d.p0.values, d.rec_pts.values,
                 d.rec_secs.values, d.poss_home.values, d.ft_owed_home.values, d.home_pf.values, d.away_pf.values,
                 d.poss_pending.values, d.game_sec_elapsed.values)
    res = {}
    for kind, base, final in (("total", d.cur_total.values.astype(float), d.final_total.values), ("margin", d.margin.values.astype(float), d.final_margin.values)):
        mu, sg, qv, shp, ct, m = tm._dist(kind, M, a)
        center = base + mu
        rows = []
        for c in np.arange(-2.5, 2.51, 0.5):
            line = np.floor(center + c * sg) + 0.5
            if kind == "total":
                p = tm.p_total_over(d.cur_total.values, d.t.values, d.margin.values, line, period=d.period.values, pre_total=d.pre_total.values,
                                    p0=d.p0.values, rec_pts=d.rec_pts.values, rec_secs=d.rec_secs.values, poss=d.poss_home.values,
                                    ft_owed=d.ft_owed_home.values, home_pf=d.home_pf.values, away_pf=d.away_pf.values,
                                    poss_pending=d.poss_pending.values, elapsed=d.game_sec_elapsed.values)
            else:
                p = tm.p_margin_over(d.cur_total.values, d.t.values, d.margin.values, line, period=d.period.values, pre_total=d.pre_total.values,
                                     p0=d.p0.values, rec_pts=d.rec_pts.values, rec_secs=d.rec_secs.values, poss=d.poss_home.values,
                                     ft_owed=d.ft_owed_home.values, home_pf=d.home_pf.values, away_pf=d.away_pf.values,
                                     poss_pending=d.poss_pending.values, elapsed=d.game_sec_elapsed.values)
            rows.append(pd.DataFrame(dict(espn_id=d.espn_id.values, t=d.t.values, p=p, y=(final > line).astype(int), c=c, line=line)))
        L = pd.concat(rows, ignore_index=True).sort_values(["espn_id"], kind="stable")
        # tail_table expects time-ordered rows within game: sort by game then by t descending (time forward) then c
        L = L.sort_values(["espn_id", "t", "c"], ascending=[True, False, True], kind="stable")
        ev.tail_table(L, by_bucket=False, edges=[0.5, 0.75, 0.90, 0.95, 0.97, 0.98, 0.99, 0.995, 0.999, 1.0000001]).to_csv(f"{R}/{kind}_tail_{tag}.csv", index=False)
        ev.tail_table(L, by_bucket=True, edges=[0.90, 0.95, 0.97, 0.99, 1.0000001]).to_csv(f"{R}/{kind}_tail_by_secs_{tag}.csv", index=False)
        # decile calibration of P(over) by secs-left bucket
        L["pb"] = pd.cut(L.p, [0, .01, .05, .1, .2, .3, .4, .5, .6, .7, .8, .9, .95, .99, 1], include_lowest=True)
        L["tb"] = pd.cut(L.t, ev.T_EDGES, right=False)
        L.groupby(["tb", "pb"], observed=True).agg(n=("y", "size"), pred=("p", "mean"), obs=("y", "mean")).reset_index().to_csv(f"{R}/{kind}_calib_by_secs_{tag}.csv", index=False)
        # PIT quantile coverage
        qs = [0.01, 0.05, 0.1, 0.25, 0.5, 0.75, 0.9, 0.95, 0.99]
        cov = []
        tb = pd.cut(d.t, ev.T_EDGES, right=False)
        for q in qs:
            fn = tm.total_quantile if kind == "total" else tm.margin_quantile
            qq = fn(d.cur_total.values, d.t.values, d.margin.values, q, period=d.period.values, pre_total=d.pre_total.values, p0=d.p0.values,
                    rec_pts=d.rec_pts.values, rec_secs=d.rec_secs.values, poss=d.poss_home.values, ft_owed=d.ft_owed_home.values,
                    home_pf=d.home_pf.values, away_pf=d.away_pf.values, poss_pending=d.poss_pending.values, elapsed=d.game_sec_elapsed.values)
            below = final <= np.floor(qq + 1e-9) + 0.0  # integer outcomes: P(T<=floor(q)) ~ q (discrete => slightly >= q)
            tmp = pd.DataFrame(dict(tb=tb, b=below)); g = tmp.groupby("tb", observed=True).b.agg(["mean", "size"]).reset_index(); g["q"] = q
            cov.append(g)
        pd.concat(cov).to_csv(f"{R}/{kind}_pit_coverage_{tag}.csv", index=False)
        err = final - center
        naive = None
        if kind == "total":
            naive = base + d.cur_total.values / (d.game_sec_elapsed.values + 1.0) * np.where(d.ot, d.t, d.t)  # pace extrapolation
        res[kind] = dict(mae=float(np.mean(np.abs(err))), rmse=float(np.sqrt(np.mean(err ** 2))), bias=float(np.mean(err)),
                         mae_last5=float(np.mean(np.abs(err[d.t.values <= 300]))), mae_last1=float(np.mean(np.abs(err[d.t.values <= 60]))),
                         naive_pace_mae=float(np.mean(np.abs(final - naive))) if naive is not None else None,
                         naive_pace_mae_last5=float(np.mean(np.abs((final - naive)[d.t.values <= 300]))) if naive is not None else None)
    # OT
    reg = d[d.period <= 4]
    p = tm.p_ot(reg.margin.values, reg.t.values, cur_total=reg.cur_total.values, period=reg.period.values, pre_total=reg.pre_total.values, p0=reg.p0.values,
                rec_pts=reg.rec_pts.values, rec_secs=reg.rec_secs.values, poss=reg.poss_home.values, ft_owed=reg.ft_owed_home.values,
                home_pf=reg.home_pf.values, away_pf=reg.away_pf.values, poss_pending=reg.poss_pending.values, elapsed=reg.game_sec_elapsed.values)
    o = pd.DataFrame(dict(t=reg.t.values, p=p, y=(reg.n_periods.values > 4).astype(int)))
    o["tb"] = pd.cut(o.t, ev.T_EDGES, right=False); o["pb"] = pd.cut(o.p, [0, .01, .03, .06, .1, .2, .35, .5, .75, 1], include_lowest=True)
    o.groupby(["tb", "pb"], observed=True).agg(n=("y", "size"), pred=("p", "mean"), obs=("y", "mean")).reset_index().to_csv(f"{R}/ot_calib_{tag}.csv", index=False)
    res["ot_logloss"] = float(-np.mean(o.y * np.log(np.clip(o.p, 1e-6, 1)) + (1 - o.y) * np.log(np.clip(1 - o.p, 1e-6, 1)))); res["ot_base_rate"] = float(o.y.mean())
    out[nm] = res
json.dump(out, open(f"{R}/tm_eval_summary.json", "w"), indent=1)
print(json.dumps(out, indent=1))
