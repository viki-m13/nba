#!/usr/bin/env python3
"""Causal pregame features: Elo-based home win prob p0 and pregame expected total.

Everything for game g uses only games strictly before g (by date_utc, espn_id).
Hyper-parameters (K, home-court points, season carry-over, logistic calibration of p0, linear map for the
pregame total) are fit ONLY on seasons <= TRAIN_MAX_SEASON (2025 == 2024-25).  Ratings are then rolled
forward causally through later seasons as *inputs* (no parameter refit).
Writes corpus/pregame.parquet and results/espn/pregame_params.json.
"""
import json, itertools
import numpy as np, pandas as pd

ROOT = "/home/user/nbadata/espn/corpus"
TRAIN_MAX_SEASON = 2025


def run_elo(g, K, hca, carry, mov_mult=True, collect=True):
    r = {}; lg_mean = 1500.0
    out_h = np.zeros(len(g)); out_a = np.zeros(len(g))
    prev_season = None
    H = g.h_id.values; A = g.a_id.values; S = g.season.values
    hs = g.h_score.values; as_ = g.a_score.values; neu = g.neutral.fillna(False).values
    for i in range(len(g)):
        if S[i] != prev_season:
            for k in r: r[k] = carry * r[k] + (1 - carry) * lg_mean
            prev_season = S[i]
        rh = r.get(H[i], lg_mean); ra = r.get(A[i], lg_mean)
        out_h[i] = rh; out_a[i] = ra
        if not np.isfinite(hs[i]): continue
        h_adv = 0.0 if neu[i] else hca
        d = rh + h_adv - ra
        e = 1 / (1 + 10 ** (-d / 400))
        res = 1.0 if hs[i] > as_[i] else 0.0
        mov = abs(hs[i] - as_[i])
        m = 1.0
        if mov_mult:
            dw = d if res == 1 else -d
            m = ((mov + 3) ** 0.8) / (7.5 + 0.006 * dw)
        delta = K * m * (res - e)
        r[H[i]] = rh + delta; r[A[i]] = ra - delta
    return out_h, out_a


def ll(y, p):
    p = np.clip(p, 1e-6, 1 - 1e-6); return -np.mean(y * np.log(p) + (1 - y) * np.log(1 - p))


def main():
    g = pd.read_parquet(f"{ROOT}/games.parquet").sort_values(["date_utc", "espn_id"]).reset_index(drop=True)
    g["neutral"] = g.neutral.fillna(False)
    tr = (g.season <= TRAIN_MAX_SEASON).values
    # skip the first ~10 games of the 2019-20 season while evaluating the grid (cold start)
    warm = (g.season > 2020) | (g.date_utc > g.date_utc.min() + pd.Timedelta(days=45))
    y = g.home_win.values
    best = None
    for K, hca, carry in itertools.product([12, 16, 20, 25, 30], [20, 35, 50, 70], [0.25, 0.35, 0.5, 0.6]):
        eh, ea = run_elo(g, K, hca, carry)
        p = 1 / (1 + 10 ** (-(eh + hca - ea) / 400))
        m = tr & warm.values
        s = ll(y[m], p[m])
        if best is None or s < best[0]: best = (s, K, hca, carry)
    s, K, hca, carry = best
    print("best elo", best)
    eh, ea = run_elo(g, K, hca, carry)
    d = (eh - ea)
    g["elo_h"] = eh; g["elo_a"] = ea
    # logistic calibration of (d + hca) -> home win, fit on train seasons only
    from sklearn.linear_model import LogisticRegression
    m = tr & warm.values
    X = (d[m] / 100.0).reshape(-1, 1)
    lr = LogisticRegression(C=1e6).fit(X, y[m].astype(int))
    a, b = float(lr.intercept_[0]), float(lr.coef_[0][0])
    g["p0"] = 1 / (1 + np.exp(-(a + b * d / 100.0)))
    # pregame expected margin (points): via OLS of final margin on d, train only
    mar = (g.h_score - g.a_score).values
    ok = m & np.isfinite(mar)
    A_ = np.c_[np.ones(ok.sum()), d[ok] / 100.0]
    coef = np.linalg.lstsq(A_, mar[ok], rcond=None)[0]
    g["pre_margin"] = coef[0] + coef[1] * d / 100.0
    # pregame total: EWMA of team game totals (causal)
    tot = (g.h_score + g.a_score).values
    HL = 15; alpha = 1 - 0.5 ** (1 / HL)
    team = {}; lg_sum = 0.0; lg_n = 0; prev_season = None
    pre_h = np.zeros(len(g)); pre_a = np.zeros(len(g)); lgm = np.zeros(len(g))
    for i in range(len(g)):
        if g.season.values[i] != prev_season:
            prev_season = g.season.values[i]
            for k in team: team[k] = 0.5 * team[k] + 0.5 * (lg_sum / lg_n if lg_n else 220.0)
        lg = lg_sum / lg_n if lg_n else 220.0
        lgm[i] = lg
        pre_h[i] = team.get(g.h_id.values[i], lg); pre_a[i] = team.get(g.a_id.values[i], lg)
        if np.isfinite(tot[i]):
            for t in (g.h_id.values[i], g.a_id.values[i]):
                team[t] = team.get(t, lg) + alpha * (tot[i] - team.get(t, lg))
            lg_sum += tot[i]; lg_n += 1
    raw = 0.5 * (pre_h + pre_a)
    ok = tr & warm.values & np.isfinite(tot)
    A_ = np.c_[np.ones(ok.sum()), raw[ok]]
    ct = np.linalg.lstsq(A_, tot[ok], rcond=None)[0]
    g["pre_total"] = ct[0] + ct[1] * raw
    g["pre_total_raw"] = raw
    # evaluation of p0 on held-out season(s)
    rep = {}
    for nm, mk in (("train<=2025", tr & warm.values), ("2025-26", (g.season == 2026).values), ("2026-27", (g.season == 2027).values)):
        yy = y[mk]; pp = g.p0.values[mk]
        rep[nm] = dict(n=int(mk.sum()), logloss=float(ll(yy, pp)), brier=float(np.mean((pp - yy) ** 2)),
                       base_logloss=float(ll(yy, np.full_like(pp, yy.mean()))),
                       acc=float(np.mean((pp > .5) == (yy > .5))),
                       total_rmse=float(np.sqrt(np.nanmean((g.pre_total.values[mk] - tot[mk]) ** 2))),
                       total_rmse_const=float(np.sqrt(np.nanmean((tot[mk] - np.nanmean(tot[tr])) ** 2))),
                       margin_rmse=float(np.sqrt(np.nanmean((g.pre_margin.values[mk] - mar[mk]) ** 2))))
    params = dict(K=K, hca=hca, carry=carry, logit_a=a, logit_b=b, margin_coef=list(map(float, coef)),
                  total_coef=list(map(float, ct)), total_halflife=HL, train_max_season=TRAIN_MAX_SEASON, eval=rep)
    print(json.dumps(params, indent=1))
    json.dump(params, open("/home/user/nba/results/espn/pregame_params.json", "w"), indent=1)
    g[["espn_id", "elo_h", "elo_a", "p0", "pre_margin", "pre_total", "pre_total_raw"]].to_parquet(
        f"{ROOT}/pregame.parquet", compression="zstd", index=False)


if __name__ == "__main__":
    main()
