"""Simulate every grid config x variant on every world; save all fills (market-fee P&L; conservative fee is recomputed downstream)."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
import wfworld as WW
from strategy import run_config, make_cands, DEFAULT
import frozen as FZ
from grid import GRID, VARIANTS

W = WW.load_all()
CANDS = {}
for var, ov in VARIANTS.items():
    parts = []
    for name, cfg in GRID.items():
        for sp, w in W.items():
            full = {**DEFAULT, **cfg, "market_fee": True, "pre_only": True}
            if (name, sp) not in CANDS: CANDS[(name, sp)] = make_cands(w, full)
            fl = run_config(w, {**cfg, "market_fee": True, "pre_only": True, **ov}, cands=CANDS[(name, sp)])
            parts.append(fl.assign(cfg=name, world=sp))
        print(var, name, sum(len(p) for p in parts), flush=True)
    F = pd.concat(parts, ignore_index=True)
    F["month"] = F.day.astype(str).str[:7]
    keep = ["cfg", "world", "month", "day", "espn_id", "market_id", "side", "si", "pi", "sig_ts", "fill_ts", "end", "post_end", "price", "px", "psize", "shares", "limit", "p_side", "exact", "typ", "outcome", "fee_rate_used", "pnl_ps", "pnl", "cost"]
    F[[c for c in keep if c in F.columns]].to_parquet(f"{WW.WFC}/grid_{var}.parquet")
    print("saved", var, len(F), flush=True)
