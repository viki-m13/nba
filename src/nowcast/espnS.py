import sys, pickle, os, json, numpy as np
sys.path.insert(0, "/home/user/nba/src/live")
import data
def get_S(slug):
    p = f"{data.CACHE}/S_{slug}.pkl"
    if os.path.exists(p): return pickle.load(open(p, "rb"))
    import espn_live as E
    g = data.GBY[slug]; j, *_ = E.fetch_summary(g["espn_id"]); S = E.build_S(j, g)
    pickle.dump(S, open(p, "wb")); return S
