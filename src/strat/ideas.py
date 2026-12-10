"""Every DEV idea/config grid.  Each evaluated config is appended to results/strat/configs_log.jsonl (n_configs)."""
import numpy as np, pandas as pd
from strategy import *
from compound import *
import frozen as FZ

TY = {'ml': ("moneyline",), 'spr': ("spread",), 'tot': ("moneyline", "spread", "total"), 'tot_only': ("total",),
      'h1': ("1h_moneyline", "1h_spread", "1h_total"), 'all': DEFAULT['types']}
PT = ("player_points", "player_rebounds", "player_assists")
KEYS = ('n', 'trades_per_day', 'pnl', 'c_per_share', 'win_rate', 'sharpe200', 't_game', 'worst_game', 'pnl_ex_top10', 'avg_px')


def _run(w, group, label, cfg, rows, split="DEV", extra=None):
    fl = run_config(w, cfg)
    r = daily_stats(fl, w.days)
    res = {k: r.get(k) for k in KEYS}
    log_config({**DEFAULT, **cfg}, split, {**res, "group": group, "label": label})
    row = dict(group=group, label=label, **res)
    if extra: row.update(extra(fl))
    rows.append(row)
    return fl


def grid_all(w):
    rows = []
    # G1 exact-settled states only
    for tn in ('ml', 'spr', 'tot_only', 'h1', 'all'):
        for e in (0.005, 0.01, 0.02):
            for pre in (True, False):
                _run(w, "G1_exact", f"exact {tn} e={e} pre={pre}", dict(types=TY[tn], p_min=0.99, edge=e, exact_only=True, pre_only=pre), rows)
    # G2 model lock grid
    for tn in TY:
        for pm in (0.9, 0.95, 0.98, 0.99):
            for e in (0.005, 0.01, 0.02, 0.04):
                for ex in ('all', 'noexact'):
                    _run(w, "G2_lock", f"{tn} p>={pm} e={e} {ex}", dict(types=TY[tn], p_min=pm, edge=e, pre_only=True, no_exact=(ex == 'noexact')), rows)
    # G3 mid-range model-vs-market (S1/S2/S4-style "trade the rung most out of line"), both sides, limit = p - edge
    for tn in ('ml', 'spr', 'tot_only'):
        for pm, px in ((0.5, 0.7), (0.7, 0.85), (0.85, 0.95)):
            for e in (0.03, 0.06, 0.10):
                _run(w, "G3_midrange", f"{tn} p in [{pm},{px}] e={e}", dict(types=TY[tn], p_min=pm, p_max=px, edge=e, pre_only=True, ttl=20), rows)
    # G4 focus grid (ttl 20)
    FOC = {'T': ("total",), 'TS': ("total", "spread"), 'TSH': FZ.NONML, 'ALL': DEFAULT['types'], 'SH': ("spread", "1h_moneyline", "1h_spread", "1h_total")}
    for tn, ty in FOC.items():
        for pm in (0.95, 0.97, 0.99):
            for e in (0.005, 0.01, 0.02, 0.03):
                _run(w, "G4_focus", f"{tn} p>={pm} e={e} ttl20", dict(types=ty, p_min=pm, edge=e, pre_only=True, ttl=20), rows)
    # G5 volume / growth grid: all types, lower thresholds, multi-fill
    def gr(fl):
        fa = add_capacity(fl, w.tape, FZ.SWEEP_WINDOW_S); o = {}
        for B0 in (100, 1000):
            g, tr, mdd = simulate_bankroll(fa, w.days, B0, 0.25, settle_delay=FZ.SETTLE_DELAY_S)
            o[f"geo_g_B{B0}_f.25"] = 100 * (np.exp(np.log(g.clip(lower=1e-9)).mean()) - 1); o[f"mdd_B{B0}_f.25"] = 100 * mdd
        return o
    for pm in (0.85, 0.9, 0.95):
        for e in (0.005, 0.01, 0.02, 0.04):
            for mf in (1, 3):
                _run(w, "G5_growth", f"all p>={pm} e={e} max_fills={mf}", dict(types=DEFAULT['types'], p_min=pm, edge=e, pre_only=True, ttl=20, max_fills=mf), rows, extra=gr)
    # G6 player props, exact "already over the line" only (no model for the not-yet-hit state)
    for e in (0.005, 0.01, 0.02, 0.04):
        for ttl in (20, 60):
            for pre in (True, False):
                _run(w, "G6_props_exact", f"props e={e} ttl={ttl} pre={pre}", dict(types=PT, p_min=0.99, edge=e, pre_only=pre, ttl=ttl), rows)
    # G7 latency / ttl stress on five families
    for nm, ty, pm, e in (("T", ("total",), 0.99, 0.01), ("T95", ("total",), 0.95, 0.02), ("S", ("spread",), 0.99, 0.01), ("TS", ("total", "spread", "moneyline"), 0.95, 0.02), ("ALL", DEFAULT['types'], 0.9, 0.02)):
        for d in (5, 15, 30, 60):
            for ttl in (5, 10, 20, 60):
                _run(w, "G7_latency", f"{nm} d={d} ttl={ttl}", dict(types=ty, p_min=pm, edge=e, pre_only=True, d=d, ttl=ttl), rows)
    # G8 late-game moneyline leads
    for pm in (0.9, 0.95, 0.98):
        for tmax in (120, 300):
            for e in (0.01, 0.02):
                _run(w, "G8_ml_late", f"ml p>={pm} t<={tmax} e={e}", dict(types=("moneyline",), p_min=pm, edge=e, t_max=tmax, pre_only=True, ttl=20), rows)
    return pd.DataFrame(rows)
