"""Strategy configs -> candidate signals -> fills -> P&L.  A config is a plain dict (hashable repr) so n_configs can be counted."""
import numpy as np, pandas as pd
from common import *
from engine import *

DEFAULT = dict(types=("moneyline", "spread", "total", "1h_moneyline", "1h_spread", "1h_total"), p_min=0.95, p_max=1.0, edge=0.01,
               exact_only=False, no_exact=False, t_max=None, t_min=None, period_min=None, d=15, cap=50.0, ttl=60, max_fills=1,
               fee=0.03, slip=0.0, scan_s=0, min_px=0.0, max_px=1.0, pre_only=False, market_fee=False)


class World:
    """Everything needed to evaluate a config on one split."""
    def __init__(self, markets, S, fills, panel):
        self.m = markets.reset_index(drop=True); self.S = S.reset_index(drop=True)
        self.P = panel[panel.p.notna()].reset_index(drop=True)
        self.tape = Tape(fills)
        self.f = fills
        self.end = self.S.groupby("espn_id").wc.max()
        gd = self.m.drop_duplicates("espn_event_id").set_index("espn_event_id").game_date
        self.gday = gd
        self.days = sorted(gd.unique())
        h1 = self.S[self.S.h1_done & (self.S.period == 2)].groupby("espn_id").wc.max()  # wc of 1H-end play
        self.h1end = h1
        self.si_wc = self.S.wc.values; self.si_t = self.S.t.values; self.si_per = self.S.period.values
        self.si_eid = self.S.espn_id.values
        self.mt = self.m.set_index("market_id").market_type


def make_cands(w, cfg):
    P = w.P
    P = P[P.typ.isin(cfg["types"])]
    if cfg["exact_only"]: P = P[P.exact]
    if cfg["no_exact"]: P = P[~P.exact]
    si = P.si.values
    if cfg["t_max"] is not None: P = P[w.si_t[si] <= cfg["t_max"]]; si = P.si.values
    if cfg["t_min"] is not None: P = P[w.si_t[si] >= cfg["t_min"]]; si = P.si.values
    if cfg["period_min"] is not None: P = P[w.si_per[si] >= cfg["period_min"]]
    pm, px = cfg["p_min"], cfg["p_max"]
    ys = P[(P.p >= pm) & (P.p <= px)].assign(side=1, p_side=lambda x: x.p)
    ns = P[((1 - P.p) >= pm) & ((1 - P.p) <= px)].assign(side=0, p_side=lambda x: 1 - x.p)
    c = pd.concat([ys, ns], ignore_index=True)
    c["limit"] = np.minimum(c.p_side - cfg["edge"], cfg["max_px"])
    c["wc"] = w.si_wc[c.si.values]; c["espn_id"] = w.si_eid[c.si.values]
    return c


import json, os
LOG = os.path.join(ROOT, "results", "strat", "configs_log.jsonl")
N_CONFIGS = {"n": 0}


def log_config(cfg, split, res):
    N_CONFIGS["n"] += 1
    with open(LOG, "a") as fh:
        fh.write(json.dumps(dict(split=split, cfg={k: (list(v) if isinstance(v, tuple) else v) for k, v in cfg.items()}, res=res), default=float) + "\n")


def run_config(w, cfg, cands=None):
    cfg = {**DEFAULT, **cfg}
    c = make_cands(w, cfg) if cands is None else cands
    fl = simulate(c, w.tape, None, d=cfg["d"], cap=cfg["cap"], ttl=cfg["ttl"], max_fills=cfg["max_fills"], slip=cfg["slip"], scan_s=cfg["scan_s"])
    fl = fl[fl.price >= cfg["min_px"]]
    fl = settle(fl, w.m, fee_rate=cfg["fee"], use_market_fee=cfg["market_fee"])
    fl["day"] = fl.espn_id.map(w.gday)
    fl["end"] = fl.espn_id.map(w.end)
    fl["post_end"] = fl.fill_ts >= fl.end
    fl["typ"] = fl.market_id.map(w.mt)
    if cfg["pre_only"]: fl = fl[~fl.post_end]
    return fl


def summarize(w, fl, label=""):
    r = daily_stats(fl, w.days)
    r["label"] = label
    return r
