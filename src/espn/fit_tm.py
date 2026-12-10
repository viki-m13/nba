#!/usr/bin/env python3
"""Fit totals / margin / OT models on seasons <= 2025 (2024-25) ONLY.  3-fold-by-season OOF residuals feed the empirical
standardized-residual quantile functions and the scale model.  Saves params/tm_models.pkl and corpus/tm_features.parquet."""
import sys, pickle, time, numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor as HGR, HistGradientBoostingClassifier as HGC
sys.path.insert(0, "/home/user/nba/src/espn")
import tm
ROOT = "/home/user/nbadata/espn/corpus"; TRAIN_MAX = 2025
FOLDS = [(2020, 2021), (2022, 2023), (2024, 2025)]
PROBS = np.array([0.0003, 0.001, 0.002, 0.005, 0.01, 0.02, 0.035, 0.05, 0.075, 0.1, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4, 0.45, 0.5,
                  0.55, 0.6, 0.65, 0.7, 0.75, 0.8, 0.85, 0.9, 0.925, 0.95, 0.965, 0.98, 0.99, 0.995, 0.998, 0.999, 0.9997])


def build_feats():
    s = pd.read_parquet(f"{ROOT}/states.parquet")
    s = s.sort_values(["espn_id", "seq"]).reset_index(drop=True)
    el = s.game_sec_elapsed.values.astype(float); ct = s.cur_total.values.astype(float)
    rec = np.zeros(len(s)); rs = np.zeros(len(s))
    for _, idx in s.groupby("espn_id", sort=False).indices.items():
        e = el[idx]; c = ct[idx]
        j = np.searchsorted(e, e - 360.0, side="left")
        j = np.clip(j - 1, 0, None)
        base = np.where(e - 360.0 <= 0, 0.0, c[j])
        rec[idx] = c - base; rs[idx] = np.minimum(e, 360.0)
    s["rec_pts"] = rec.astype(np.float32); s["rec_secs"] = rs.astype(np.float32)
    return s


def matrix(s):
    X, *_ = tm._featmat(s.cur_total.values, s.t.values, s.margin.values, s.period.values, s.pre_total.values, s.p0.values,
                        s.rec_pts.values, s.rec_secs.values, s.poss_home.values, s.ft_owed_home.values, s.home_pf.values,
                        s.away_pf.values, s.poss_pending.values, s.game_sec_elapsed.values)
    return X.astype(np.float32)


def sub_idx(s, rng):
    keep = (s.t.values <= 720) | (rng.random(len(s)) < 0.4)
    return keep


def reg(**kw):
    return HGR(max_iter=250, learning_rate=0.08, max_leaf_nodes=31, min_samples_leaf=300, l2_regularization=1.0, random_state=0, **kw)


def main():
    t0 = time.time()
    s = build_feats(); print("feats", len(s), time.time() - t0, flush=True)
    s = s[s.season <= TRAIN_MAX].reset_index(drop=True)
    assert s.season.max() <= 2025
    rng = np.random.default_rng(0)
    X = matrix(s); keep = sub_idx(s, rng)
    targ = {"total": (s.final_total - s.cur_total).values.astype(float), "margin": (s.final_margin - s.margin).values.astype(float)}
    M = {}; fold_of = np.zeros(len(s), int)
    for k, fs in enumerate(FOLDS): fold_of[s.season.isin(fs).values] = k
    oof_u = {}
    for kind, y in targ.items():
        mu = np.zeros(len(s)); sg = np.zeros(len(s))
        for k in range(len(FOLDS)):
            trm = (fold_of != k) & keep
            m = reg().fit(X[trm], y[trm]); mu[fold_of == k] = m.predict(X[fold_of == k])
        print(kind, "mean oof done", time.time() - t0, flush=True)
        res = np.abs(y - mu)
        for k in range(len(FOLDS)):
            trm = (fold_of != k) & keep
            m = reg().fit(X[trm], res[trm]); sg[fold_of == k] = np.maximum(m.predict(X[fold_of == k]), 0.3)
        print(kind, "scale oof done", time.time() - t0, flush=True)
        u = (y - mu) / sg; oof_u[kind] = u
        print(kind, "oof MAE", np.mean(np.abs(y - mu)), "oof RMSE", np.sqrt(np.mean((y - mu) ** 2)), flush=True)
        mean_final = reg().fit(X[keep], y[keep]); scale_final = reg().fit(X[keep], res[keep])
        M[kind] = dict(mean=mean_final, scale=scale_final)
    # quantile functions of OOF standardized residuals by (seconds-left bucket x closeness regime), regulation / OT
    edges = {0: [0, 15, 30, 60, 120, 240, 480, 900, 1500, 2200, 2881], 1: [0, 60, 150, 301]}
    Q = {"probs": PROBS.tolist(), "total": {0: {}, 1: {}}, "margin": {0: {}, 1: {}}}
    tt = s.t.values; ot = s.ot.values.astype(int); mg = s.margin.values.astype(float)
    for kind in ("total", "margin"):
        rg = tm._regime(kind, mg)
        for flag in (0, 1):
            for r in ["all"] + sorted(set(rg[ot == flag].tolist())):
                cen, qs = [], []
                for a_, b_ in zip(edges[flag][:-1], edges[flag][1:]):
                    sel = (ot == flag) & (tt >= a_) & (tt < b_)
                    if r != "all": sel &= (rg == r)
                    if sel.sum() < 3000: continue
                    cen.append(float(np.mean(tt[sel]))); qs.append(np.quantile(oof_u[kind][sel], PROBS).tolist())
                if cen: Q[kind][flag][r] = dict(centers=cen, q=qs)
            print(kind, "flag", flag, "regimes", {k: len(v["centers"]) for k, v in Q[kind][flag].items()}, flush=True)
    M["quant"] = Q
    # OT classifier: P(game reaches OT | regulation state)
    reg_rows = (s.period <= 4).values
    y_ot = (s.n_periods.values > 4).astype(int)
    kp = keep & reg_rows
    M["ot"] = HGC(max_iter=200, learning_rate=0.08, max_leaf_nodes=31, min_samples_leaf=300, l2_regularization=1.0, random_state=0).fit(X[kp], y_ot[kp])
    M["meta"] = dict(feats=tm.FEATS, train_max_season=TRAIN_MAX, folds=FOLDS, n_train_states=int(len(s)))
    pickle.dump(M, open("/home/user/nba/src/espn/params/tm_models.pkl", "wb"))
    print("saved", time.time() - t0)


if __name__ == "__main__":
    main()
