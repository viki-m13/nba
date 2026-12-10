import sys, os, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
import load, sim, stats, budget

_cache = {}
def games(name, d0, d1, excl=False):
    k = (name, excl)
    if k not in _cache:
        mk, f = load.world(name, d0, d1)
        _cache[k] = (sim.build(mk, f, excl), mk)
    return _cache[k]

def day_list(G): return sorted({g.date for g in G})

def evaluate(cfg, G, seed=0):
    pk = sim.run(G, cfg, seed)
    return pk, stats.summarize(pk, day_list(G), [g.id for g in G]) if len(pk) else stats.summarize(pk, day_list(G), [g.id for g in G])
