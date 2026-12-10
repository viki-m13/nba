import sys, os, time
sys.path.insert(0, "/home/user/nba/src/wf")
import numpy as np, pandas as pd
import wfworld as WW
from strategy import make_cands, DEFAULT
from grid import GRID
t=time.time()
W = WW.load_all(); print("load", time.time()-t, flush=True)
for sp,w in W.items():
    print(sp, len(w.m), len(w.S), len(w.P), len(w.f), len(w.tape.ck), w.tape.ck.nbytes/1e6, "days", len(w.days))
tot=0
for name,cfg in list(GRID.items())[:16]:
    for sp,w in W.items():
        t=time.time(); c=make_cands(w,{**DEFAULT,**cfg,"market_fee":True,"pre_only":True}); tot+=len(c)
    print(name, tot, time.time()-t, flush=True)
import resource; print(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1e3,"MB")
