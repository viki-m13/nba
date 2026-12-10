"""Capacity-aware compounding of middle packages (SPEC sec 5): package scale lambda=min(f*equity/(sh1*$1), cash/(sh1*$1), min_leg 0.5*size/sh)."""
import numpy as np, pandas as pd
from sim import fee

def compound(pk, days, B0=100.0, f=0.25, yfin=None):
    """pk: packages with legs (list of dicts), t0, settle, game, date.  yfin: dict market_id -> yes_final."""
    pk = pk.sort_values("t0").reset_index(drop=True)
    ev = []
    for i, r in pk.iterrows():
        ev.append((int(r.t0), 0, i)); ev.append((int(r.settle), 2, i))
        for j, l in enumerate(r.legs):
            if j > 0: ev.append((int(l["ts"]), 1, (i, j)))
    ev.sort(key=lambda x: (x[0], x[1]))
    cash = B0; lam = {}; res = {}; basis = {}; held = {}; skipped = 0; pnl_pk = {}
    eq_pts = []
    def equity():
        return cash + sum(res[k] + basis[k] for k in res)
    for (t, kind, ref) in ev:
        if kind == 0:
            i = ref; r = pk.loc[i]; need1 = r.sh1 * 1.0
            eq = equity(); lm = min(f * eq / need1, cash / need1, r.capr)
            if lm * r.sh1 < 5.0 or lm <= 0: lam[i] = 0.0; skipped += 1; continue
            lam[i] = lm; res[i] = lm * need1; cash -= res[i]; basis[i] = 0.0; held[i] = {}; pnl_pk[i] = 0.0
            l = r.legs[0]; c = lm * l["sh"] * l["px"] + lm * l["sh"] * fee(l["px"], l["fr"])
            res[i] -= c; basis[i] += lm * l["sh"] * l["px"]; pnl_pk[i] -= lm * l["sh"] * fee(l["px"], l["fr"])
            held[i][(l["mid"], l["side"])] = held[i].get((l["mid"], l["side"]), 0.0) + lm * l["sh"]
        elif kind == 1:
            i, j = ref
            if lam.get(i, 0.0) == 0.0: continue
            l = pk.loc[i].legs[j]; lm = lam[i]; fe = lm * l["sh"] * fee(l["px"], l["fr"]); pnl_pk[i] -= fe
            if l["k"] == "B":
                c = lm * l["sh"] * l["px"] + fe; res[i] -= c; basis[i] += lm * l["sh"] * l["px"]
                held[i][(l["mid"], l["side"])] = held[i].get((l["mid"], l["side"]), 0.0) + lm * l["sh"]
            else:
                pr = lm * l["sh"] * l["px"] - fe; cash += pr; basis[i] = max(0.0, basis[i] - lm * l["sh"] * l["px"])
                held[i][(l["mid"], l["side"])] = held[i].get((l["mid"], l["side"]), 0.0) - lm * l["sh"]
        else:
            i = ref
            if lam.get(i, 0.0) == 0.0 or i not in res: continue
            pay = 0.0
            for (m, s), h in held[i].items():
                y = yfin[m]; out = y if s == 1 else 1 - y; pay += h * out
            cash += pay + res[i]; del res[i]; del basis[i]
        eq_pts.append((t, cash + sum(res[k] + basis[k] for k in res)))
    ts = np.array([e[0] for e in eq_pts]); eq = np.array([e[1] for e in eq_pts])
    out = {}
    for d in days:
        end = int(pd.Timestamp(d).timestamp()) + 36 * 3600   # 12:00 UTC next day
        k = np.searchsorted(ts, end, "right") - 1
        out[d] = eq[k] if k >= 0 else B0
    s = pd.Series(out); s = s.reindex(days).ffill().fillna(B0)
    return s, skipped
