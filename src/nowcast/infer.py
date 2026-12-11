"""Candidate features + hierarchical logistic nowcast model (score? / team / points)."""
import numpy as np, pandas as pd, data, feats, labels, match
from sklearn.linear_model import LogisticRegression
THETA = 0.5
DELAYS = (0.3, 1.0)   # decision delays after first threshold crossing (s)

def cand_table(slug, ser=None, theta=THETA):
    ser = ser or feats.game_series(slug); cand, S = feats.detect(ser, theta)
    tg = ser["tg"]; n = len(tg); rows = []
    cT, cM, bT, bM = ser["cT"], ser["cM"], ser["bT"], ser["bM"]
    rs = data.restart_ms()
    for k in cand:
        if any(r <= tg[k] < r + 60000 for r in rs) or tg[k] < feats.T0 + 30000: continue
        r = dict(game=slug, c=int(tg[k]), S=float(S[k]), sT=float(ser["sT"][k]) if np.isfinite(ser["sT"][k]) else np.nan, sM=float(ser["sM"][k]) if np.isfinite(ser["sM"][k]) else np.nan)
        for dl in (0.0,) + DELAYS + (2.0,):
            i = min(k + int(round(dl * 10)), n - 1)
            for f in ("pos", "neg", "nb"):
                for kd in "TM": r[f"{f}{kd}{dl}"] = float(ser[f + kd][i])
            r[f"dT{dl}"] = float(cT[i] - bT[k]); r[f"dM{dl}"] = float(cM[i] - bM[k])
        rows.append(r)
    return pd.DataFrame(rows)

def label_cands(C, EP):
    C = C.copy(); C["cls"] = "none"; C["play"] = -1; C["pw"] = np.nan
    for slug, d in C.groupby("game"):
        e = EP[(EP.game == slug) & (EP.wc > feats.T0 + 20000)].sort_values("wc").reset_index(drop=True)
        m = match.match(d.c.values, e.wc.values)
        for ci, pj in m.items():
            ix = d.index[ci]; r = e.loc[pj]
            C.loc[ix, "cls"] = ("H" if r.dh > 0 else "A") + str(int(r.dh + r.da)); C.loc[ix, "pw"] = r.wc; C.loc[ix, "play"] = pj
    return C

def X(C, dl):
    dM, dT = C[f"dM{dl}"].fillna(0).values, C[f"dT{dl}"].fillna(0).values
    d0M, d0T = C["dM0.0"].fillna(0).values, C["dT0.0"].fillna(0).values
    sM = np.log(C.sM.fillna(C.sM.median()).clip(1, 30).values)
    def br(kd, d):
        nb = np.maximum(C[f"nb{kd}{d}"].fillna(0).values, 1); return (C[f"pos{kd}{d}"].fillna(0).values - C[f"neg{kd}{d}"].fillna(0).values) / nb
    bT, bM = br("T", dl), br("M", dl)
    return np.c_[np.abs(dM), dT, np.abs(dM) * (dT > 0), np.abs(d0M), d0T, sM, np.maximum(dT, 0) * np.abs(dM), bT, np.abs(bM), bT * np.abs(bM), np.sign(dM) * bM]

class Nowcaster:
    def __init__(self, dl, C_reg=1.0):
        self.dl = dl; self.C = C_reg
    def fit(self, C):
        Xs = X(C, self.dl); y = (C.cls != "none").values
        self.mu = Xs.mean(0); self.sd = Xs.std(0) + 1e-9
        z = lambda a: (a - self.mu) / self.sd
        self.m_score = LogisticRegression(C=self.C, max_iter=500).fit(z(Xs), y)
        P = C[y]; XP = z(X(P, self.dl))
        home = (P.cls.str[0] == "H").values; dM = P[f"dM{self.dl}"].fillna(0).values
        self.m_team = LogisticRegression(C=self.C, max_iter=500).fit(np.c_[dM, dM * (X(P, self.dl)[:, 1])], home)
        pts = P.cls.str[1].astype(int).clip(1, 3).values
        self.m_pts = LogisticRegression(C=self.C, max_iter=500).fit(XP, pts)
        return self
    def predict(self, C):
        Xs = (X(C, self.dl) - self.mu) / self.sd
        ps = self.m_score.predict_proba(Xs)[:, 1]
        dM = C[f"dM{self.dl}"].fillna(0).values
        Xraw = X(C, self.dl)
        ph = self.m_team.predict_proba(np.c_[dM, dM * Xraw[:, 1]])[:, 1]
        pp = self.m_pts.predict_proba(Xs); pc = self.m_pts.classes_
        self.post = np.zeros((len(C), 7))   # none,H1,H2,H3,A1,A2,A3
        for i in range(len(C)):
            self.post[i, 0] = 1 - ps[i]
            for k, pt in enumerate(pc):
                self.post[i, int(pt)] = ps[i] * ph[i] * pp[i, k]; self.post[i, 3 + int(pt)] = ps[i] * (1 - ph[i]) * pp[i, k]
        out = []
        for i in range(len(C)):
            kp = int(np.argmax(pp[i])); pts = int(pc[kp]); team = "H" if ph[i] >= 0.5 else "A"
            conf = ps[i] * max(ph[i], 1 - ph[i]) * pp[i, kp]
            out.append((ps[i], team, pts, conf, max(ph[i], 1 - ph[i]), pp[i, kp]))
        return pd.DataFrame(out, columns=["p_score", "team", "pts", "conf", "p_team", "p_pts"], index=C.index)
