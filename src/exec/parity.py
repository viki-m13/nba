import sys, time
sys.path.insert(0, "/home/user/nba/src/exec")
import numpy as np, pandas as pd
import xengine as X
import wfworld as WW
from grid import GRID
W = WW.load_all()
G = pd.read_parquet(f"{WW.WFC}/grid_base.parquet")
A = {sp: X.load_market_attrs(w) for sp, w in W.items()}
print({sp: a.D.value_counts().to_dict() for sp, a in A.items()})
for name in ["L_NONML_p0.97_e0.01", "X_p0.99_e0.005", "L_ALL6_p0.95_e0.02"]:
    parts = []
    for sp, w in W.items():
        t = time.time()
        c = X.prep_cands(w, GRID[name], A[sp], tick_round=False)
        fl = X.sim_first(c, w.tape, 15, use_platform_delay=False)
        fl = X.finish(fl.assign(cfg=name), w, sp)
        parts.append(fl); print(name, sp, len(fl), round(time.time() - t, 1), flush=True)
    F = pd.concat(parts)
    g = G[G.cfg == name]
    k = ["world", "market_id", "side", "pi"]
    m = F.merge(g, on=k, how="outer", suffixes=("", "_g"), indicator=True)
    print(name, len(F), len(g), m._merge.value_counts().to_dict(), "max|dshares|", np.abs(m.shares - m.shares_g).max(), "px", np.abs(m.price - m.price_g).max())
