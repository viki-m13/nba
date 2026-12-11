"""Full-depth ask ladders (L2) at signal+{50,250,1000} ms for the 55 near-settled total signals of 2026-12-11. Paper/research only."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, "/home/user/nba/src/nowcast")
import data, depth
f = pd.read_csv("/home/user/nbadata/live/totals_fill_signals.csv", dtype={"tok": str})
Q = {}
for r in f.itertuples():
    Q.setdefault(r.tok, set()).update(int(r.T) + o for o in (50, 250, 1000))
Q = {k: np.array(sorted(v), dtype=np.int64) for k, v in Q.items()}
depth.reconstruct(Q, "/home/user/nbadata/live/totals_l2_ladders.pkl")
print("done")
