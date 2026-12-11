import sys, numpy as np, pandas as pd, time
sys.path.insert(0, "/home/user/nba/src/maker")
import grid as G
PRIM = dict(MARGIN=0.005, PLACE=1, EMAX=120); SEC = dict(MARGIN=0.01, PLACE=1, EMAX=120)
CFGS = {"A": PRIM, "B": SEC}
jobs = []
for c, kw in CFGS.items():
    jobs += [(f"{c}|L50", dict(kw), None), (f"{c}|L50_cap100", dict(kw, CAPF=1.0), None), (f"{c}|L10", dict(kw, L=10), None), (f"{c}|L200", dict(kw, L=200), None),
             (f"{c}|D2s", dict(kw, DELAY=2000), None), (f"{c}|D10s", dict(kw, DELAY=10000), None), (f"{c}|noanc", dict(kw, NOANC=1), None)]
    for s in range(5): jobs.append((f"{c}|rand{s}", dict(kw), s))
t0 = time.time()
F, res = G.run_jobs(list(range(13)), jobs)
F.to_parquet("/home/user/nbadata/maker/final_fills.parquet"); print("done", time.time() - t0, len(F))
