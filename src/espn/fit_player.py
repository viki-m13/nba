#!/usr/bin/env python3
"""Player remaining-stat model (pts / reb / ast).  Fit on seasons <= 2025 (2024-25) ONLY.

1. causal pregame player features (EWMA per-minute rates, expected minutes, starter prob) from prior box scores only;
2. snapshot table (every 120 game-seconds, from the play stream) joined with those features and the box final;
3. HistGradientBoosting Poisson mean for the REMAINING stat, negative-binomial dispersion per mean-bucket estimated on
   out-of-sample (2023-24 + 2024-25) residuals; final mean model refit on all seasons <= 2024-25.
Saves params/player_models.pkl; writes corpus/player_feats.parquet (pregame features for every player-game incl. later seasons)."""
import sys, pickle, time, numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor as HGR
sys.path.insert(0, "/home/user/nba/src/espn")
ROOT = "/home/user/nbadata/espn/corpus"; TRAIN_MAX = 2025
STATS = ["pts", "reb", "ast"]
LAM = 0.93; A_MIN = 120.0; R0 = {"pts": 0.46, "reb": 0.18, "ast": 0.11}
LINES = {"pts": [5, 10, 15, 20, 25, 30, 35, 40], "reb": [3, 5, 7, 9, 11, 13, 15], "ast": [3, 5, 7, 9, 11, 13]}
CAL_EDGES = [0, 300, 720, 1440, 2160, 2881]
FEATS = ["cur", "mins", "secs_left", "on_court", "starter", "tmargin", "absm", "rate_pm", "exp_min", "pstart", "ngames", "cur_pm",
         "p0_team", "pre_total", "cur_other1", "cur_other2"]


def pregame_feats():
    g = pd.read_parquet(f"{ROOT}/games.parquet")[["espn_id", "date_utc"]]
    b = pd.read_parquet(f"{ROOT}/player_box.parquet")
    b = b[(b.minutes.fillna(0) > 0) & ~b.dnp.fillna(False)].merge(g, on="espn_id").sort_values(["date_utc", "espn_id"])
    st = {}  # athlete -> dict
    rows = []
    for r in b.itertuples():
        d = st.get(r.athlete_id)
        if d is None: d = dict(M=0.0, W=0.0, Sm=0.0, st=0.0, n=0, **{k: 0.0 for k in STATS}); st[r.athlete_id] = d
        rec = dict(espn_id=r.espn_id, athlete_id=r.athlete_id, exp_min=(d["Sm"] + 1.5 * 16.0) / (d["W"] + 1.5),
                   pstart=(d["st"] + 0.3 * 0.3) / (d["W"] + 0.3), ngames=d["n"])
        for k in STATS: rec["rate_" + k] = (d[k] + A_MIN * R0[k]) / (d["M"] + A_MIN)
        rows.append(rec)
        d["M"] = LAM * d["M"] + r.minutes; d["W"] = LAM * d["W"] + 1.0; d["Sm"] = LAM * d["Sm"] + r.minutes
        d["st"] = LAM * d["st"] + float(r.starter); d["n"] += 1
        for k in STATS: d[k] = LAM * d[k] + (getattr(r, k) or 0)
    f = pd.DataFrame(rows)
    f.to_parquet(f"{ROOT}/player_feats.parquet", compression="zstd", index=False)
    return f


def build():
    t0 = time.time()
    f = pregame_feats(); print("pregame feats", len(f), time.time() - t0, flush=True)
    sn = pd.read_parquet(f"{ROOT}/player_snaps.parquet")
    g = pd.read_parquet(f"{ROOT}/games.parquet")[["espn_id", "h_id", "season_type"]]
    pg = pd.read_parquet(f"{ROOT}/pregame.parquet")[["espn_id", "p0", "pre_total"]]
    sn = sn.merge(f, on=["espn_id", "athlete_id"]).merge(g, on="espn_id").merge(pg, on="espn_id")
    ishome = (sn.team_id == sn.h_id).values
    sn["tmargin"] = np.where(ishome, sn.margin_home, -sn.margin_home).astype(np.float32)
    sn["p0_team"] = np.where(ishome, sn.p0, 1 - sn.p0).astype(np.float32)
    sn["absm"] = sn.tmargin.abs()
    sn["cur_pm"] = (sn.pts / (sn.mins + 1.0)).astype(np.float32)  # placeholder, overwritten per stat
    sn["on_court"] = sn.on_court.astype(np.float32); sn["starter"] = sn.starter.astype(np.float32)
    return sn


def featmat(d, stat):
    cur = d[stat].values.astype(np.float32)
    others = [s for s in STATS if s != stat]
    X = np.stack([cur, d.mins.values, d.secs_left.values, d.on_court.values, d.starter.values, d.tmargin.values, d.absm.values,
                  d["rate_" + stat].values, d.exp_min.values, d.pstart.values, np.minimum(d.ngames.values, 100),
                  cur / (d.mins.values + 1.0), d.p0_team.values, d.pre_total.values,
                  d[others[0]].values, d[others[1]].values], 1).astype(np.float32)
    return X


def main():
    t0 = time.time()
    sn = build(); print("snaps", len(sn), time.time() - t0, flush=True)
    M = {"meta": dict(feats=FEATS, train_max_season=TRAIN_MAX, lam=LAM, a_min=A_MIN, r0=R0)}
    rng = np.random.default_rng(1)
    for stat in STATS:
        ok = (sn["s_" + stat] == sn["b_" + stat]).values & sn["b_" + stat].notna().values  # stream reconciles with box
        d = sn[ok & (sn.season <= TRAIN_MAX).values]
        y = (d["b_" + stat] - d[stat]).values.astype(float)
        assert (y >= 0).all()
        X = featmat(d, stat)
        sample = rng.random(len(d)) < 0.6
        early = d.season.values <= 2023
        def mk():
            return HGR(loss="poisson", max_iter=250, learning_rate=0.07, max_leaf_nodes=31, min_samples_leaf=300,
                       l2_regularization=1.0, random_state=0)
        m0 = mk().fit(X[early & sample], y[early & sample])      # FINAL mean model: seasons <= 2022-23 only
        late = ~early                                             # 2023-24, 2024-25: held out -> dispersion + calibration
        mu = np.maximum(m0.predict(X[late]), 1e-3); yl = y[late]
        edges = np.array([0, .25, .5, 1, 2, 3, 4.5, 6, 8, 11, 15, 20, 1e9]); alphas = []; cen = []
        for a_, b_ in zip(edges[:-1], edges[1:]):
            sel = (mu >= a_) & (mu < b_)
            if sel.sum() < 500: continue
            num = np.mean((yl[sel] - mu[sel]) ** 2 - mu[sel]); den = np.mean(mu[sel] ** 2)
            alphas.append(max(num / den, 1e-4)); cen.append(float(np.mean(mu[sel])))
        print(stat, "n", len(d), "alphas", np.round(alphas, 3), flush=True)
        # isotonic calibration of P(final >= k) for typical market lines, per seconds-left bucket, on the held-out seasons
        from scipy.stats import nbinom
        from sklearn.isotonic import IsotonicRegression
        dl = d[late]; curl = dl[stat].values.astype(float); fin = dl["b_" + stat].values.astype(float); sl = dl.secs_left.values
        al = np.interp(mu, cen, alphas); nn = 1.0 / al; pp = nn / (nn + mu)
        P_, Y_, B_ = [], [], []
        for k in LINES[stat]:
            sel = (curl < k) & (rng.random(len(curl)) < 0.5)
            need = (k - curl[sel]).astype(int)
            P_.append(1 - nbinom.cdf(need - 1, nn[sel], pp[sel])); Y_.append((fin[sel] >= k).astype(float)); B_.append(sl[sel])
        P_ = np.concatenate(P_); Y_ = np.concatenate(Y_); B_ = np.concatenate(B_)
        bi = np.digitize(B_, CAL_EDGES[1:-1]); cal = []
        for j in range(len(CAL_EDGES) - 1):
            s_ = bi == j
            iso = IsotonicRegression(y_min=1e-5, y_max=1 - 1e-5, out_of_bounds="clip").fit(P_[s_], Y_[s_])
            cal.append((iso.X_thresholds_.tolist(), iso.y_thresholds_.tolist()))
        M[stat] = dict(model=m0, alpha_centers=cen, alphas=alphas, calib=cal, calib_edges=CAL_EDGES)
        print(stat, "done", time.time() - t0, flush=True)
    pickle.dump(M, open("/home/user/nba/src/espn/params/player_models.pkl", "wb"))
    print("saved")


if __name__ == "__main__":
    main()
