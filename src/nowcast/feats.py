"""Centers/deviations per game on the 100 ms grid (cached) and candidate-event detection."""
import numpy as np, pandas as pd, pickle, os, data, ladder as L
T0 = 1796953387522; T1 = 1796967400000

def game_series(slug, tob=None):
    p = f"{data.CACHE}/ser2_{slug}.pkl"
    if os.path.exists(p): return pickle.load(open(p, "rb"))
    tob = tob or data.load_tob(); g = data.GBY[slug]
    tg, R, P = L.grid_for(g, tob, T0, T1); P = L.ffill_limit(P, 300)
    out = dict(tg=tg)
    for kind in "TM":
        sel = [i for i, r in enumerate(R) if r["kind"] == kind and r["half"] == 0]
        c, s, n = L.probit_center(P[sel], [R[i]["thr"] for i in sel])
        out["c" + kind] = c.astype(np.float32); out["s" + kind] = s.astype(np.float32); out["n" + kind] = n.astype(np.int16)
    for kind in "TM":
        sel = [i for i, r in enumerate(R) if r["kind"] == kind and r["half"] == 0]
        Q = P[sel]; Qs = np.full_like(Q, np.nan); Qs[:, 40:] = Q[:, :-40]
        D = Q - Qs; inb = (Q > 0.05) & (Q < 0.95) & ~np.isnan(D)
        out["pos" + kind] = ((D >= 0.01) & inb).sum(0).astype(np.int16); out["neg" + kind] = ((D <= -0.01) & inb).sum(0).astype(np.int16); out["nb" + kind] = inb.sum(0).astype(np.int16)
    for k in ("cT", "cM"):
        s = pd.Series(out[k].astype(np.float64))
        base = s.rolling(50, min_periods=20).median().shift(30)
        out["b" + k[1]] = base.values.astype(np.float32); out["d" + k[1]] = (s - base).values.astype(np.float32)
    pickle.dump(out, open(p, "wb"), protocol=4); return out

def detect(ser, theta, wT=1.5, refr_ms=4000):
    d_M = np.nan_to_num(ser["dM"], nan=0.0); d_T = np.nan_to_num(ser["dT"], nan=0.0)
    S = np.maximum(np.abs(d_M), wT * np.abs(d_T))
    idx = np.where(S >= theta)[0]; out = []; last = -10**9; armed = True
    # hysteresis: after a trigger need S < theta/2 for a stretch before re-arming, and refractory time
    j = 0; tg = ser["tg"]
    below = S < theta * 0.5
    cand = []
    i = 0; n = len(S)
    while i < len(idx):
        k = idx[i]
        cand.append(k)
        # skip until re-arm
        t_re = tg[k] + refr_ms
        nxt = k + 1
        while nxt < n and (tg[nxt] < t_re or not below[nxt]) and nxt - k < 400: nxt += 1
        i = np.searchsorted(idx, nxt)
    return np.array(cand, int), S
