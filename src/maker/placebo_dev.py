import sys, numpy as np, pandas as pd
sys.path.insert(0, "/home/user/nba/src/maker")
import grid as G
gis = list(range(6)); jobs = []
for n, kw in G.GRID.items():
    jobs += [(n + "|L50", dict(kw), None), (n + "|D2s", dict(kw, DELAY=2000), None), (n + "|D10s", dict(kw, DELAY=10000), None), (n + "|noanc", dict(kw, NOANC=1), None)]
F, _ = G.run_jobs(gis, jobs)
F.to_parquet("/home/user/nbadata/maker/dev_placebo_fills.parquet")
pd.set_option("display.width", 250)
S = G.summarize(F, gis); S["base"] = S.cfg.str.split("|").str[0]; S["var"] = S.cfg.str.split("|").str[1]
print(S.pivot(index="base", columns="var", values="pnl").round(1)); print(S.pivot(index="base", columns="var", values="c_per_sh").round(2)); print(S.pivot(index="base", columns="var", values="shares").round(0))
