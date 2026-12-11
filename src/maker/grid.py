import sys, time, itertools, numpy as np, pandas as pd
sys.path.insert(0, "/home/user/nba/src/maker")
from multiprocessing import Pool
import sim as S, run as R
GRID = {}
for m, pl, em in itertools.product([0.005, 0.01, 0.02], [0, 1], [40, 120]):
    GRID[f"m{m}_{'join' if pl == 0 else 'imp'}_E{em}"] = dict(MARGIN=m, PLACE=pl, EMAX=em)
def work(args):
    gi, jobs = args; out = []
    for name, kw, seed in jobs:
        P = S.default_params(**kw); F, st = R.run_game(gi, P, rand_seed=seed); F["cfg"] = name; F["seed"] = -1 if seed is None else seed
        out.append((F, name, gi, st))
    return out
def run_jobs(gis, jobs, procs=4):
    res = []
    with Pool(procs) as p:
        for o in p.imap_unordered(work, [(gi, jobs) for gi in gis]): res += o
    return pd.concat([r[0] for r in res], ignore_index=True), res
def summarize(F, gis, name_col="cfg"):
    rows = []
    for c, g in F.groupby(name_col):
        pg = g.groupby("game").pnl.sum().reindex(gis).fillna(0.0)
        rows.append(dict(cfg=c, n_fills=len(g), shares=g.sh.sum(), cost=(g.sh * g.price).sum(), pnl=g.pnl.sum(), c_per_sh=100 * g.pnl.sum() / max(g.sh.sum(), 1e-9),
                         worst_game=pg.min(), pnl_ex_best2=pg.sort_values().iloc[:-2].sum() if len(pg) > 2 else np.nan))
    return pd.DataFrame(rows).sort_values("pnl", ascending=False)
if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "dev":
        gis = list(range(6)); jobs = [(n, kw, None) for n, kw in GRID.items()]
        t0 = time.time(); F, _ = run_jobs(gis, jobs); print("time", time.time() - t0)
        F.to_parquet("/home/user/nbadata/maker/dev_grid_fills.parquet")
        pd.set_option("display.width", 200); print(summarize(F, gis).to_string())
