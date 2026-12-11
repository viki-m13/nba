#!/usr/bin/env python3
"""Split prepped events into per-game arrays with local token index (2*k yes, 2*k+1 no for market k of the game)."""
import json, glob, numpy as np
D = "/home/user/nbadata/live"; O = "/home/user/nbadata/maker"
games = json.load(open(f"{D}/tonight.json")); toks = json.load(open(f"{D}/tokens.json")); TI = {t: i for i, t in enumerate(toks)}
g_of = np.full(len(toks), -1, np.int16); loc = np.full(len(toks), -1, np.int16)
for gi, g in enumerate(games):
    for k, m in enumerate(g["markets"]):
        g_of[TI[m["yes_token"]]] = gi; loc[TI[m["yes_token"]]] = 2 * k
        g_of[TI[m["no_token"]]] = gi; loc[TI[m["no_token"]]] = 2 * k + 1
fs = sorted(glob.glob(f"{O}/ev_*.npz")); E = {k: [] for k in ("t", "tok", "kind", "side", "px", "sz")}
for f in fs:
    z = np.load(f)
    for k in E: E[k].append(z[k])
E = {k: np.concatenate(v) for k, v in E.items()}
fs = sorted(glob.glob(f"{O}/tr_*.npz")); R = {k: [] for k in ("t", "tok", "side", "px", "sz", "srv", "txh")}
for f in fs:
    z = np.load(f)
    for k in R: R[k].append(z[k])
R = {k: np.concatenate(v) for k, v in R.items()}
print("events", len(E["t"]), "trades", len(R["t"]), "monotone", bool((np.diff(E["t"]) >= 0).all()))
ge = g_of[E["tok"]]; gt = g_of[R["tok"]]
for gi in range(len(games)):
    m = ge == gi; n = gt == gi
    np.savez(f"{O}/game_{gi}.npz", t=E["t"][m], j=loc[E["tok"][m]], kind=E["kind"][m], side=E["side"][m], px=E["px"][m], sz=E["sz"][m],
             tr_t=R["t"][n], tr_j=loc[R["tok"][n]], tr_side=R["side"][n], tr_px=R["px"][n], tr_sz=R["sz"][n], tr_srv=R["srv"][n], tr_txh=R["txh"][n])
    print(gi, games[gi]["slug"], int(m.sum()), int(n.sum()))
