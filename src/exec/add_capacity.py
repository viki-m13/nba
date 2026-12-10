"""Stage 1.5: merge worker parts, add book capacity (10 s sweep, 50% of prints <= limit; = src/strat/compound.add_capacity) to first-print fills, save days."""
import sys, os, glob, json
sys.path.insert(0, "/home/user/nba/src/exec")
import numpy as np, pandas as pd
import xengine as X
import wfworld as WW
W = WW.load_all()
json.dump({sp: [str(d) for d in w.days] for sp, w in W.items()}, open(f"{X.EXEC_CACHE}/days.json", "w"))
S = f"{X.EXEC_CACHE}/sims"
tags = sorted({os.path.basename(p).split("__")[0] for p in glob.glob(f"{S}/*__w*.parquet")})
os.makedirs(f"{X.EXEC_CACHE}/merged", exist_ok=True)
for tag in tags:
    F = pd.concat([pd.read_parquet(p) for p in sorted(glob.glob(f"{S}/{tag}__w*.parquet"))], ignore_index=True)
    if tag.startswith("first") or tag.startswith("legacy"):
        parts = []
        for sp, w in W.items():
            x = F[F.world == sp].reset_index(drop=True)
            if len(x): parts.append(X.capacity_first(x, w.tape, 10))
        F = pd.concat(parts, ignore_index=True)
    F.to_parquet(f"{X.EXEC_CACHE}/merged/{tag}.parquet")
    print(tag, len(F), flush=True)
