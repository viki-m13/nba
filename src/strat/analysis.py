"""Shared analysis blocks used by run_dev.py / run_val.py / run_hold.py (same code path for every split)."""
import numpy as np, pandas as pd
from strategy import *
from placebo import *
from compound import *
import frozen as FZ


def md(df, floatfmt=3):
    if df is None or len(df) == 0: return "(empty)\n"
    d = df.copy()
    cols = list(d.columns)
    out = ["| " + " | ".join(str(c) for c in cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for _, r in d.iterrows():
        vals = []
        for c in cols:
            v = r[c]
            if isinstance(v, (float, np.floating)):
                vals.append("" if np.isnan(v) else f"{v:.{floatfmt}f}")
            else: vals.append(str(v))
        out.append("| " + " | ".join(vals) + " |")
    return "\n".join(out) + "\n"


def core_metrics(w, fl):
    r = daily_stats(fl, w.days)
    return r


def stress_table(w, cfg, use_market_fee=False):
    base = {**DEFAULT, **cfg}
    rows = []
    def go(label, **kw):
        c = {**cfg, **kw}
        fl = run_config(w, c)
        r = daily_stats(fl, w.days); r["label"] = label; rows.append(r)
    go("base d=15")
    for d in (5, 30, 60): go(f"d={d}", d=d)
    go("fee flat 0.05", fee=0.05, market_fee=False)
    go("fee flat 0.03", fee=0.03, market_fee=False)
    go("slip +1c", slip=0.01); go("slip +2c", slip=0.02)
    go("cap $10", cap=10.0); go("cap $200", cap=200.0)
    go("ttl 10", ttl=10); go("ttl 60", ttl=60)
    go("max_fills 3", max_fills=3)
    go("incl. post-buzzer fills", pre_only=False)
    t = pd.DataFrame(rows)
    return t[["label", "n", "trades_per_day", "pnl", "pnl_per_day", "c_per_share", "win_rate", "sharpe200", "t_game", "worst_game", "pnl_ex_top10"]]


def type_table(fl):
    g = fl.groupby("typ").agg(n=("pnl", "size"), games=("espn_id", "nunique"), shares=("shares", "sum"), pnl=("pnl", "sum"), win=("outcome", "mean"),
                              avg_px=("px", "mean")).reset_index()
    g["c_per_share"] = 100 * g.pnl / g.shares
    return g[["typ", "n", "games", "pnl", "c_per_share", "win", "avg_px"]]


def month_table(fl):
    x = fl.assign(month=fl.day.astype(str).str[:7])
    g = x.groupby("month").agg(n=("pnl", "size"), shares=("shares", "sum"), pnl=("pnl", "sum"), win=("outcome", "mean")).reset_index()
    g["c_per_share"] = 100 * g.pnl / g.shares
    return g[["month", "n", "pnl", "c_per_share", "win"]]


def post_table(w, cfg):
    """fills before vs after the ESPN final-play wallclock (and signals)"""
    c = {**cfg, "pre_only": False}
    fl = run_config(w, c)
    pre = fl[~fl.post_end]; post = fl[fl.post_end]
    rows = []
    for nm, x in (("fills before game end", pre), ("fills at/after game end (post-buzzer)", post), ("all", fl)):
        if len(x):
            rows.append(dict(set=nm, n=len(x), pnl=x.pnl.sum(), c_per_share=100 * x.pnl.sum() / x.shares.sum(), win=(x.pnl > 0).mean(),
                             avg_px=(x.px * x.shares).sum() / x.shares.sum()))
        else: rows.append(dict(set=nm, n=0))
    return pd.DataFrame(rows)


def signal_timing(w, cfg):
    """how many candidate signals fire after the final ESPN play (post-buzzer) vs before; and fills after the market's last print"""
    cc = make_cands(w, {**DEFAULT, **cfg})
    sig = cc.wc.values + cfg.get("d", 15)
    endv = cc.espn_id.map(w.end).values
    return dict(n_signals=len(cc), n_sig_before_end=int((sig < endv).sum()), n_sig_after_end=int((sig >= endv).sum()))


def placebo_table(w, cfg):
    cc = make_cands(w, {**DEFAULT, **cfg})
    fl = run_config(w, cfg); r0 = daily_stats(fl, w.days)
    rows = [dict(strategy="model strategy", n=r0["n"], c_per_share=r0["c_per_share"], sharpe200=r0["sharpe200"], note="")]
    pr = placebo_random_side(w, cfg, cc, reps=30)
    rows.append(dict(strategy="placebo: random side, same signals/limits (30 draws, mean)", n=pr.n.mean(), c_per_share=pr.c_per_share.mean(),
                     sharpe200=np.nan, note=f"sd {pr.c_per_share.std():.2f}c"))
    for pf in sorted({cfg.get("p_min", 0.95), 0.85}):
        pfl = placebo_favourite(w, cfg, cc, p_floor=pf)
        if len(pfl):
            rr = daily_stats(pfl, w.days)
            rows.append(dict(strategy=f"placebo: buy market favourite (last print >= {pf}) at same times, any price<=0.999", n=rr["n"], c_per_share=rr["c_per_share"],
                             sharpe200=rr["sharpe200"], note=f"win {rr['win_rate']:.3f}, avg_px {rr['avg_px']:.3f}"))
    # price-matched comparison: our fills vs favourite-placebo fills by fill price bucket
    pfl = placebo_favourite(w, cfg, cc, p_floor=0.85)
    bins = [0, 0.85, 0.9, 0.95, 0.97, 0.985, 1.0]
    def b(x):
        x = x.assign(pb=pd.cut(x.px, bins))
        g = x.groupby("pb", observed=True).agg(n=("pnl", "size"), shares=("shares", "sum"), pnl=("pnl", "sum"), win=("outcome", "mean")).reset_index()
        g["c_per_share"] = 100 * g.pnl / g.shares; return g
    bm = b(fl).merge(b(pfl), on="pb", how="outer", suffixes=("_model", "_fav")).sort_values("pb")
    bm["pb"] = bm.pb.astype(str)
    return pd.DataFrame(rows), bm[["pb", "n_model", "c_per_share_model", "win_model", "n_fav", "c_per_share_fav", "win_fav"]]


def compounding_table(w, cfg, f_grid=(0.05, 0.1, 0.15, 0.25, 0.33, 0.5), B0s=(100, 1000, 10000), use_market_fee=False, fee=0.03):  # fee used when no per-fill fee column
    fl = run_config(w, cfg)
    fa = add_capacity(fl, w.tape, FZ.SWEEP_WINDOW_S)
    rows = []
    for B0 in B0s:
        for f in f_grid:
            g, tr, mdd = simulate_bankroll(fa, w.days, B0, f, fee_rate=fee, settle_delay=FZ.SETTLE_DELAY_S)
            lg = np.log(g.clip(lower=1e-9)).mean()
            capbound = float(tr.book_bound.mean()) if len(tr) else np.nan
            rows.append(dict(B0=B0, f=f, geo_growth_pct_per_day=100 * (np.exp(lg) - 1), arith_growth_pct_per_day=100 * (g - 1).mean(), max_dd_pct=100 * mdd,
                             final_equity=B0 * g.prod(), n_trades=len(tr), mean_stake=tr.stake.mean() if len(tr) else np.nan,
                             frac_capacity_bound=capbound))
    return pd.DataFrame(rows), fa


def capacity_curve(w, cfg, fa, f, B0s=(100, 300, 1000, 3000, 10000, 30000, 100000)):
    rows = []
    for B0 in B0s:
        g, tr, mdd = simulate_bankroll(fa, w.days, B0, f, settle_delay=FZ.SETTLE_DELAY_S)
        lg = np.log(g.clip(lower=1e-9)).mean()
        av = (fa.avail_sh * fa.avail_px)
        rows.append(dict(B0=B0, geo_growth_pct_per_day=100 * (np.exp(lg) - 1), pnl_per_day=(g.prod() * B0 - B0) / len(w.days), mean_stake=tr.stake.mean(),
                         frac_stake_limited_by_book=float(tr.book_bound.mean()) if len(tr) else np.nan))
    return pd.DataFrame(rows)


def choose_f(w, cfg, f_grid=(0.05, 0.1, 0.15, 0.25)):
    """DEV rule: largest f (capped at 0.25 so one full-stake loss cannot cost > 25% of equity) whose DEV max drawdown is >= -25% at B0=$1000 and >= -35% at B0=$100."""
    fl = run_config(w, cfg); fa = add_capacity(fl, w.tape, FZ.SWEEP_WINDOW_S)
    best = f_grid[0]
    for f in f_grid:
        ok = True
        for B0, lim in ((1000, -0.25), (100, -0.35)):
            g, tr, mdd = simulate_bankroll(fa, w.days, B0, f, settle_delay=FZ.SETTLE_DELAY_S)
            if mdd < lim: ok = False
        if ok: best = f
    return best


def hand_checks(w, cfg, n_per=3, seed=1):
    fl = run_config(w, cfg)
    out = []
    rng = np.random.default_rng(seed)
    for typ, x in fl.groupby("typ"):
        if len(x) == 0: continue
        pick = x.sample(min(n_per, len(x)), random_state=int(seed))
        for _, r in pick.iterrows():
            mk = w.m[w.m.market_id == r.market_id].iloc[0]
            st = w.S.iloc[int(r.si)]
            tp = w.f[(w.f.market_id == r.market_id) & (w.f.ts >= r.fill_ts - 3) & (w.f.ts <= r.fill_ts + 3)][["ts", "yes_price", "size", "tby"]]
            nb = w.S[(w.S.espn_id == r.espn_id) & (w.S.seq.between(st.seq - 1, st.seq + 1))][["seq", "period", "clock_s", "home_score", "away_score", "wc", "type_text"]]
            out.append(dict(typ=typ, market_id=int(r.market_id), slug=str(mk.get("slug", "")), line=mk.line, yes_team=mk.yes_team, side="YES" if r.side == 1 else "NO",
                            p_model=r.p_side, limit=r.limit, sig_ts=int(r.sig_ts), fill_ts=int(r.fill_ts), fill_px=r.px, print_size=r.psize, shares=r.shares,
                            yes_final=mk.yes_final, pnl=r.pnl, play=nb, tape=tp))
    return out
