"""Delay sensitivity without selection noise: fixed frozen configs C1/C2/C3 across d (first-print, platform delay on/off, +0.5c, fee A, min-size, ex<=0.02 post)."""
import sys; sys.path.insert(0, "/home/user/nba/src/exec")
import numpy as np, pandas as pd
import xwf as XW
CFG = {"C1_LOCK_NONML": "L_NONML_p0.97_e0.01", "C2_LOCK_ALL": "L_ALL6_p0.95_e0.02", "C3_EXACT": "X_p0.99_e0.005"}
rows = []
for ptag in ("plat", "nopl"):
    for d in (1, 2, 3, 5, 10, 15):
        F = XW.costed(XW.load(f"first_d{d}_{ptag}"), "A", 0.005)
        F = F[F.price > 0.02]
        for nm, cfg in CFG.items():
            t = F[(F.cfg == cfg) & (F.month >= XW.TEST_MONTHS[0])]
            r = XW.stats(t); r.update(config=nm, d=d, pdelay=ptag)
            co, _ = XW.compound(t, slip=0.005, B0s=(100,))
            r["c100_geo"] = co[0]["geo_pct_day"]; r["c100_final"] = co[0]["final"]; r["c100_dd"] = co[0]["max_dd_pct"]
            rows.append(r)
pd.DataFrame(rows).to_csv("/home/user/nba/results/exec/exec_fixed.csv", index=False)
x = pd.DataFrame(rows)
pd.set_option("display.width", 250)
print(x[["config", "pdelay", "d", "n", "trades_per_day", "c_per_share", "sharpe200", "pnl_per_day", "c100_geo", "c100_final", "c100_dd"]].round(2).to_string())
