import numpy as np, pandas as pd
LAGC = 2.2  # s, nominal book reaction after ESPN wallclock

def match(cand_t, play_wc, lo=-3.0, hi=14.0):
    """candidate times (ms) vs play wallclocks (ms). Greedy nearest-to-nominal one-to-one.  returns dict cand_idx->play_idx"""
    pairs = []
    for i, c in enumerate(cand_t):
        for j, w in enumerate(play_wc):
            dt = (c - w) / 1000.0
            if lo <= dt <= hi: pairs.append((abs(dt - LAGC), i, j))
    pairs.sort(); ci, pj, m = set(), set(), {}
    for _, i, j in pairs:
        if i in ci or j in pj: continue
        ci.add(i); pj.add(j); m[i] = j
    return m
