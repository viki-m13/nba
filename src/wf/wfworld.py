"""Build/load the three Worlds (DEV, VAL, HOLD) with the frozen loaders from src/strat (imported, unchanged).  HOLD caches go to /home/user/nbadata/wf_cache."""
import sys, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "src", "strat"))
import numpy as np, pandas as pd
from common import *
from states import build_states, build_panel, bad_sync_games
from strategy import World
import frozen as FZ
from world import load_world

WFC = "/home/user/nbadata/wf_cache"; os.makedirs(WFC, exist_ok=True)


def load_hold_world():
    mp, fp, sp, pp = [f"{WFC}/{n}_hold.parquet" for n in ("markets", "fills", "states", "panel")]
    if not os.path.exists(pp):
        pdir = f"{POLY}/fills"
        months = sorted(d.split("=")[1] for d in os.listdir(pdir) if d.startswith("ym=") and d.split("=")[1] >= "2026-03")
        types = sorted({t for c in FZ.CONFIGS.values() for t in c["types"]})
        m = pd.read_parquet(f"{POLY}/markets.parquet", columns=MCOLS, filters=[("split", "==", "HOLD")])
        m = m[m.market_type.isin(types) & (m.n_fills > 0)].copy(); m["market_id"] = m.market_id.astype("int64")
        f = load_fills(m.market_id, months=months)
        S = build_states(m.espn_event_id.unique(), seasons=(2026, 2027))
        bad = bad_sync_games(m, S)
        m = m[~m.espn_event_id.isin(bad)]
        n_unres = int(m.yes_final.isna().sum()); m = m[m.yes_final.notna()].reset_index(drop=True)
        P = build_panel(m, S.reset_index(drop=True))
        f = f[f.market_id.isin(m.market_id)]
        m.to_parquet(mp); f.to_parquet(fp); S.to_parquet(sp); P.to_parquet(pp)
        pd.Series(dict(n_bad=len(bad), n_unres=n_unres)).to_json(f"{WFC}/hold_meta.json")
    m = pd.read_parquet(mp); f = pd.read_parquet(fp); S = pd.read_parquet(sp); P = pd.read_parquet(pp)
    w = World(m, S, f, P)
    w.info = dict(split="HOLD", n_markets=len(m), n_games=m.espn_event_id.nunique(), n_days=len(w.days), n_fills=len(f))
    return w


def load_all():
    return {"DEV": load_world("DEV"), "VAL": load_world("VAL"), "HOLD": load_hold_world()}
