"""Build a World for a split.  DEV/VAL only here; the HOLD runner has its own guarded loader (run_hold.py)."""
import os, numpy as np, pandas as pd
from common import *
from states import build_states, build_panel, bad_sync_games
from props import build_prop_panel
from strategy import World


def load_world(split, with_props=False, rebuild=False):
    assert split in ALLOWED
    mp = f"{CACHE}/markets_{split.lower()}.parquet"
    if rebuild or not os.path.exists(mp):
        m = load_markets((split,))
        m.to_parquet(mp)
        f = load_fills(m.market_id); f.to_parquet(f"{CACHE}/fills_{split.lower()}.parquet")
        S = build_states(m.espn_event_id.unique()); S.to_parquet(f"{CACHE}/states_{split.lower()}.parquet")
    m = pd.read_parquet(mp); f = pd.read_parquet(f"{CACHE}/fills_{split.lower()}.parquet"); S = pd.read_parquet(f"{CACHE}/states_{split.lower()}.parquet")
    assert set(m.split.unique()) == {split}
    bad = bad_sync_games(m, S)
    m = m[~m.espn_event_id.isin(bad)]
    m_all = m
    m = m[m.yes_final.notna()].reset_index(drop=True)          # exclude unresolved markets
    pp = f"{CACHE}/panel_{split.lower()}_v2.parquet"
    if rebuild or not os.path.exists(pp):
        build_panel(m, S.reset_index(drop=True)).to_parquet(pp)
    P = pd.read_parquet(pp)
    if with_props:
        qp = f"{CACHE}/panel_props_{split.lower()}_v2.parquet"
        if rebuild or not os.path.exists(qp):
            build_prop_panel(m, S.reset_index(drop=True)).to_parquet(qp)
        P = pd.concat([P, pd.read_parquet(qp)], ignore_index=True)
    f = f[f.market_id.isin(m.market_id)]
    w = World(m, S, f, P)
    w.info = dict(split=split, n_markets=len(m), n_games=m.espn_event_id.nunique(), n_days=len(w.days), n_bad_sync_games=len(bad),
                  n_unresolved=int(len(m_all) - len(m)), n_fills=len(f))
    return w
