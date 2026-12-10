"""Stage 1: simulate every grid config x world under every execution spec.  Usage: python3 run_sims.py <worker> <n_workers>"""
import sys, os, time
sys.path.insert(0, "/home/user/nba/src/exec")
import numpy as np, pandas as pd
import xengine as X
import wfworld as WW
from grid import GRID

K, NW = int(sys.argv[1]), int(sys.argv[2])
OUT = f"{X.EXEC_CACHE}/sims"; os.makedirs(OUT, exist_ok=True)
DS = [1, 2, 3, 5, 10, 15]
SPECS = {}   # tag -> (kind, kwargs)
SPECS["legacy_d15"] = ("first", dict(d=15, use_platform_delay=False, min_sh=0, round_sz=False), False)
for d in DS:
    for pl, ptag in ((True, "plat"), (False, "nopl")):
        SPECS[f"first_d{d}_{ptag}"] = ("first", dict(d=d, use_platform_delay=pl, min_sh=X.MIN_SHARES, round_sz=True), True)
        for mp, mtag in ((0.02, "ex02"), (0.0, "incl")):
            SPECS[f"sweep_d{d}_{ptag}_{mtag}"] = ("sweep", dict(d=d, use_platform_delay=pl, min_sh=X.MIN_SHARES, round_sz=True, min_px=mp), True)
SPECS["first_d1_plat_noflags"] = ("first", dict(d=1, use_platform_delay=True, min_sh=0, round_sz=False), False)
SPECS["first_d1_nopl_noflags"] = ("first", dict(d=1, use_platform_delay=False, min_sh=0, round_sz=False), False)

W = WW.load_all()
A = {sp: X.load_market_attrs(w) for sp, w in W.items()}
names = [n for i, n in enumerate(GRID) if i % NW == K]
res = {t: [] for t in SPECS}
for name in names:
    for sp, w in W.items():
        t0 = time.time()
        ctick = X.prep_cands(w, GRID[name], A[sp], tick_round=True)
        cnot = X.prep_cands(w, GRID[name], A[sp], tick_round=False)
        for tag, (kind, kw, use_tick) in SPECS.items():
            c = ctick if use_tick else cnot
            fl = (X.sim_first if kind == "first" else X.sim_sweep)(c, w.tape, **kw)
            fl = X.finish(fl.assign(cfg=name), w, sp)
            res[tag].append(fl[[c_ for c_ in X.FILL_COLS if c_ in fl.columns]])
        print(name, sp, round(time.time() - t0, 1), flush=True)
for tag, parts in res.items():
    pd.concat(parts, ignore_index=True).to_parquet(f"{OUT}/{tag}__w{K}.parquet")
print("done", K)
