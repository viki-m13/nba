#!/usr/bin/env python3
"""Stage 2: walk-forward selection, statistics, pass bar, placebos, compounding, hand-checks, chart, CSVs -> results/totals/.  Run once after sims.py (SPEC section 8)."""
import sys, os, json, heapq
for p in ("src/exec", "src/strat", "src/wf", "src/espn", "src/totals"): sys.path.insert(0, "/home/user/nba/" + p)
import numpy as np, pandas as pd
import xengine as X
from engine import daily_stats
import sims as SM
T = "/home/user/nbadata/totals"; SD = f"{T}/sims"; R = "/home/user/nba/results/totals"
SQ = np.sqrt(200)
CFGS = list(SM.GRID); DELAYS = SM.DELAYS
DAYS = json.load(open(f"{SD}/days.json"))["days"]
ALL_DAYS = sorted(DAYS); MONTHS = sorted({d[:7] for d in ALL_DAYS}); TEST_MONTHS = [x for x in MONTHS if x >= "2025-11"]
TEST_DAYS = [d for d in ALL_DAYS if d[:7] >= "2025-11"]
FRESH_FROM = "2026-12-09"
HEAD_D, HEAD_SLIP = 22, 0.005


def costed(F, slip, fee="B", cap=50.0):
    F = F.copy(); px = np.minimum(F.price.values + slip, 0.999); sh = np.minimum(F.shares.values, cap / px)
    fm = F.fr_mkt.values
    fr = np.maximum(np.nan_to_num(fm, nan=0.0), 0.03) if fee == "B" else (np.full(len(F), 0.05) if fee == "C" else np.zeros(len(F)))
    f = np.round(fr * sh * px * (1 - px), 5)
    F["px"] = px; F["sh"] = sh; F["fr"] = fr; F["shares"] = sh
    F["pnl"] = sh * (F.outcome.values - px) - f; F["cost"] = sh * px
    return F


def sharpe_days(s, days):
    d = s.reindex(days, fill_value=0.0); sd = d.std(ddof=1)
    return d.mean() / sd * SQ if sd > 0 else np.nan


def select(F, M, min_train=50):
    tr = F[F.month < M]; days = [d for d in ALL_DAYS if d[:7] < M]; rows = []
    for name in CFGS:
        x = tr[tr.cfg == name]; n = len(x); s = x.groupby("day").pnl.sum()
        rows.append(dict(cfg=name, n_train=n, sharpe=sharpe_days(s, days) if n else np.nan, cps=100 * x.pnl.sum() / x.shares.sum() if n else np.nan))
    t = pd.DataFrame(rows); el = t[(t.n_train >= min_train) & t.sharpe.notna()]
    if el.empty: return None, t
    el = el.assign(_o=range(len(el))).sort_values(["sharpe", "cps", "_o"], ascending=[False, False, True])
    return el.iloc[0].cfg, t


def walk_forward(Fsel, Ftest=None):
    Ftest = Fsel if Ftest is None else Ftest; parts = []; chosen = {}; tabs = {}
    for M in TEST_MONTHS:
        cfg, t = select(Fsel, M); chosen[M] = cfg; tabs[M] = t
        if cfg is not None: parts.append(Ftest[(Ftest.cfg == cfg) & (Ftest.month == M)])
    return (pd.concat(parts, ignore_index=True) if parts else Ftest.iloc[:0]), chosen, tabs


def stats(t, days=None, label=""):
    days = TEST_DAYS if days is None else days
    if not len(t): return dict(label=label, n=0)
    r = daily_stats(t, days)
    d = t.groupby("day").pnl.sum().reindex(days, fill_value=0.0); eq = d.cumsum()
    r["max_dd"] = float((eq - eq.cummax()).min()); r["final_pnl"] = float(eq.iloc[-1]); r["label"] = label
    r["up_days_pct"] = float(100 * (d > 0).mean())
    g = t.groupby("espn_id").agg(p=("pnl", "sum"), s=("shares", "sum")); G = len(g); rr = g.p.sum() / g.s.sum()
    u = g.p - rr * g.s
    se = np.sqrt(G / max(G - 1, 1) * (u ** 2).sum()) / g.s.sum()
    r["t_cluster"] = float(rr / se) if se > 0 else np.nan
    r["tmin"] = float(np.nanmin([r.get("t_game", np.nan), r["t_cluster"]]))
    r["sharpe252"] = float(d.mean() / d.std(ddof=1) * np.sqrt(252)) if d.std(ddof=1) > 0 else np.nan
    return r


def simulate_bankroll(fl, days, B0, f, slip, settle_delay=600, min_sh=X.MIN_SHARES):
    fl = fl.sort_values("fill_ts").reset_index(drop=True)
    px = np.minimum(fl.av_px.values + slip, 0.999); sh_av = fl.av_sh.values; fr = fl.fr.values; fee = fr * px * (1 - px)
    cash = B0; heap = []; rows = []; days_sorted = sorted(days)
    ts = fl.fill_ts.values; end = fl.end.values; outc = fl.outcome.values; dayv = fl.day.values
    for i in range(len(fl)):
        while heap and heap[0][0] <= ts[i]: cash += heapq.heappop(heap)[1]
        open_cost = sum(h[2] for h in heap) if heap else 0.0
        eq = cash + open_cost; stake = min(f * eq, cash, sh_av[i] * px[i])
        if stake < 1.0 or px[i] <= 0 or stake / px[i] < min_sh: continue
        sh = stake / px[i]; cash -= stake
        heapq.heappush(heap, (end[i] + settle_delay, sh * outc[i], stake))
        rows.append((dayv[i], stake, sh * (outc[i] - px[i] - fee[i]), bool(sh_av[i] * px[i] <= min(f * eq, cash + stake) + 1e-9)))
        cash -= sh * fee[i]
    tr = pd.DataFrame(rows, columns=["day", "stake", "pnl", "book_bound"])
    if not len(tr): return pd.Series(1.0, index=days_sorted), tr, 0.0
    dp = tr.groupby("day").pnl.sum().reindex(days_sorted, fill_value=0.0); eq = B0 + dp.cumsum(); gr = eq / eq.shift(1).fillna(B0)
    return gr, tr, float(((eq - eq.cummax()) / eq.cummax()).min())


def compound(fl, slip=HEAD_SLIP, B0s=(100, 1000, 10000), f=0.25):
    out = []; curves = {}
    for B0 in B0s:
        gr, tr, mdd = simulate_bankroll(fl, TEST_DAYS, B0, f, slip); gr = gr.reindex(TEST_DAYS).fillna(1.0); eq = B0 * gr.cumprod()
        out.append(dict(B0=B0, geo_pct_day=100 * (np.exp(np.log(gr).mean()) - 1), final=float(eq.iloc[-1]), max_dd_pct=100 * mdd, n_stakes=len(tr),
                        avg_stake=float(tr.stake.mean()) if len(tr) else np.nan, book_bound_pct=100 * float(tr.book_bound.mean()) if len(tr) else np.nan,
                        up_days_pct=100 * float((gr > 1 + 1e-12).mean())))
        curves[B0] = eq
    return out, curves


if __name__ == "__main__":
    os.makedirs(R, exist_ok=True)
    RAW = {d: pd.read_parquet(f"{SD}/grid_d{d}.parquet") for d in DELAYS}
    for d in DELAYS: RAW[d]["day"] = RAW[d].day.astype(str)
    C = {(d, s): costed(RAW[d], s) for d in DELAYS for s in (0.0, 0.005, 0.01, 0.02)}
    res = {}; WF = {}; CH = {}; rows = []; frows = []; selrows = []
    for d in DELAYS:
        Fh = C[(d, HEAD_SLIP)]
        wf, chosen, tabs = walk_forward(Fh); WF[d] = wf; CH[d] = chosen
        for M, t in tabs.items():
            cfg = chosen[M]; selrows.append(dict(d=d, month=M, chosen=cfg, **({} if cfg is None else t[t.cfg == cfg].iloc[0].drop("cfg").to_dict()), n_eligible=int((t.n_train >= 50).sum())))
        for s in (0.0, 0.005, 0.01, 0.02):
            # same chosen configs (chosen at headline slip), re-costed at slip s
            parts = [C[(d, s)][(C[(d, s)].cfg == cfg) & (C[(d, s)].month == M)] for M, cfg in chosen.items() if cfg is not None]
            x = pd.concat(parts, ignore_index=True) if parts else C[(d, s)].iloc[:0]
            r = stats(x, label=f"WF d={d} slip={s}"); r.update(d=d, slip=s, kind="WF"); rows.append(r)
            for typ in ("total", "1h_total"):
                r2 = stats(x[x.typ == typ], label=f"WF d={d} slip={s} {typ}"); r2.update(d=d, slip=s, kind=f"WF_{typ}"); rows.append(r2)
            fx = C[(d, s)][(C[(d, s)].cfg == "T_p0.97_e0.01_s0") & (C[(d, s)].month >= "2025-11")]
            r3 = stats(fx, label=f"C1-totals d={d} slip={s}"); r3.update(d=d, slip=s, kind="C1"); rows.append(r3)
            for typ in ("total", "1h_total"):
                r4 = stats(fx[fx.typ == typ], label=f"C1-totals d={d} slip={s} {typ}"); r4.update(d=d, slip=s, kind=f"C1_{typ}"); rows.append(r4)
    S = pd.DataFrame(rows); S.to_csv(f"{R}/summary_all.csv", index=False)
    pd.DataFrame(selrows).to_csv(f"{R}/selection_log.csv", index=False)
    # ---- headline (d=22)
    wf22 = WF[HEAD_D]
    wf22.sort_values("fill_ts").to_csv(f"{R}/wf_trades_d22.csv", index=False)
    mrows = []
    for M in TEST_MONTHS:
        days = [x for x in ALL_DAYS if x[:7] == M]; x = wf22[wf22.month == M]
        fx = C[(HEAD_D, HEAD_SLIP)]; fx = fx[(fx.cfg == "T_p0.97_e0.01_s0") & (fx.month == M)]
        dd = x.groupby("day").pnl.sum().reindex(days, fill_value=0.0); sd = dd.std(ddof=1)
        mrows.append(dict(month=M, chosen=CH[HEAD_D][M], game_days=len(days), trades=len(x), cps=100 * x.pnl.sum() / x.shares.sum() if len(x) else np.nan,
                          win=float((x.pnl > 0).mean()) if len(x) else np.nan, pnl_at_cap=x.pnl.sum() if len(x) else 0.0, sharpe_month=dd.mean() / sd * SQ if sd and sd > 0 else np.nan,
                          c1_trades=len(fx), c1_cps=100 * fx.pnl.sum() / fx.shares.sum() if len(fx) else np.nan, c1_pnl=fx.pnl.sum() if len(fx) else 0.0))
    pd.DataFrame(mrows).to_csv(f"{R}/months_d22.csv", index=False)
    # ---- pass bar (d=22, slip .5c)
    h = S[(S.kind == "WF") & (S.d == HEAD_D) & (S.slip == HEAD_SLIP)].iloc[0]; h1 = S[(S.kind == "WF") & (S.d == HEAD_D) & (S.slip == 0.01)].iloc[0]
    pb = dict(cps=float(h.c_per_share), t_game=float(h.t_game), t_cluster=float(h.t_cluster), tmin=float(h.tmin), sharpe200=float(h.sharpe200), sharpe252=float(h.sharpe252),
              pnl_ex_top10=float(h.pnl_ex_top10), pnl_slip1=float(h1.pnl), cps_slip1=float(h1.c_per_share), n=int(h.n), games=int(h.games))
    pb["pass"] = dict(cps_ge_1=pb["cps"] >= 1.0, t_ge_2=pb["tmin"] >= 2.0, sharpe_ge_2=pb["sharpe200"] >= 2.0, ex_top10_pos=pb["pnl_ex_top10"] > 0, slip1_pos=pb["pnl_slip1"] > 0)
    pb["pass"]["ALL"] = all(pb["pass"].values())
    # ---- fresh slice
    fr = {}
    for nm, x in (("WF", wf22), ("C1", C[(HEAD_D, HEAD_SLIP)][(C[(HEAD_D, HEAD_SLIP)].cfg == "T_p0.97_e0.01_s0")])):
        y = x[x.day >= FRESH_FROM]; fd = [d for d in ALL_DAYS if d >= FRESH_FROM]
        fr[nm] = dict(days=fd, n=len(y), games=int(y.espn_id.nunique()), pnl=float(y.pnl.sum()), shares=float(y.shares.sum()), cps=float(100 * y.pnl.sum() / y.shares.sum()) if len(y) else None,
                      win=float((y.pnl > 0).mean()) if len(y) else None, avg_px=float((y.px * y.shares).sum() / y.shares.sum()) if len(y) else None)
    # ---- placebos (d=22): random side, +120 s shift
    w = SM.load_world(); A = SM.attrs(w); base = pd.read_parquet(f"{SD}/base_cands.parquet")
    chosen = CH[HEAD_D]; rng = np.random.default_rng(0); pl = {"random_side": [], "shift120": None}
    def mcands(flip=False):
        parts = []
        for M, cfg in chosen.items():
            if cfg is None: continue
            cf = SM.GRID[cfg]; x = SM.cfg_cands(base, cf["p_min"], cf["edge"], cf["N"])
            x = x[x.espn_id.map(w.gday).astype(str).str[:7] == M].assign(wc=lambda z: z.wc + cf["N"], cfg=cfg)
            parts.append(x)
        return pd.concat(parts, ignore_index=True)
    mc = mcands()
    for rep in range(40):
        x = mc.copy(); fl_ = rng.random(len(x)) < 0.5; x["side"] = np.where(fl_, 1 - x.side.values, x.side.values)
        fl = X.sim_first(x, w.tape, d=HEAD_D, use_platform_delay=True, ttl=20, cap=50.0, size_frac=0.5, min_sh=X.MIN_SHARES, round_sz=True)
        fl = X.finish(fl, w, "T")
        if len(fl):
            fc = costed(fl, HEAD_SLIP); pl["random_side"].append(dict(n=len(fc), pnl=float(fc.pnl.sum()), cps=float(100 * fc.pnl.sum() / fc.shares.sum())))
    fl = X.sim_first(mc.assign(wc=mc.wc + 120), w.tape, d=HEAD_D, use_platform_delay=True, ttl=20, cap=50.0, size_frac=0.5, min_sh=X.MIN_SHARES, round_sz=True)
    fl = X.finish(fl, w, "T"); fc = costed(fl, HEAD_SLIP)
    pl["shift120"] = dict(n=len(fc), pnl=float(fc.pnl.sum()) if len(fc) else 0.0, cps=float(100 * fc.pnl.sum() / fc.shares.sum()) if len(fc) else None, win=float((fc.pnl > 0).mean()) if len(fc) else None)
    rs = pd.DataFrame(pl["random_side"]); pl["random_side_summary"] = dict(reps=len(rs), n_mean=float(rs.n.mean()), pnl_mean=float(rs.pnl.mean()), pnl_sd=float(rs.pnl.std()), cps_mean=float(rs.cps.mean()),
                                                                          cps_p05=float(rs.cps.quantile(.05)), cps_p95=float(rs.cps.quantile(.95)))
    del pl["random_side"]
    # ---- compounding (d=22, slip .5c): WF and C1
    comp = []; curves = {}
    for nm, fl in (("WF", wf22), ("C1", C[(HEAD_D, HEAD_SLIP)][(C[(HEAD_D, HEAD_SLIP)].cfg == "T_p0.97_e0.01_s0") & (C[(HEAD_D, HEAD_SLIP)].month >= "2025-11")])):
        o, cv = compound(fl)
        for r in o: r["series"] = nm
        comp += o; curves[nm] = cv
    # sensitivity compounding by delay for WF
    cd = []
    for d in DELAYS:
        o, _ = compound(WF[d]); 
        for r in o: r["d"] = d
        cd += o
    pd.DataFrame(comp).to_csv(f"{R}/compounding_d22.csv", index=False); pd.DataFrame(cd).to_csv(f"{R}/compounding_by_delay_wf.csv", index=False)
    # ---- by-delay headline csv
    cols = ["kind", "d", "slip", "n", "games", "trades_per_day", "c_per_share", "win_rate", "pnl_per_day", "pnl", "sharpe200", "sharpe252", "t_game", "t_cluster", "pnl_ex_top10", "worst_game", "max_dd", "avg_px", "up_days_pct"]
    S[cols].round(4).to_csv(f"{R}/by_delay_summary.csv", index=False)
    # ---- equity series for chart
    dcum = wf22.groupby("day").pnl.sum().reindex(TEST_DAYS, fill_value=0.0).cumsum()
    pd.DataFrame({"cum_pnl_fixed50": dcum, "equity_100_compound": curves["WF"][100], "equity_1000_compound": curves["WF"][1000], "equity_10000_compound": curves["WF"][10000]}).to_csv(f"{R}/equity_d22.csv")
    json.dump(dict(passbar=pb, fresh=fr, placebo=pl, chosen={str(d): CH[d] for d in DELAYS}, test_days=len(TEST_DAYS), all_days=len(ALL_DAYS)), open(f"{R}/results.json", "w"), indent=1, default=str)
    pd.set_option("display.width", 250, "display.max_columns", 40)
    print(json.dumps(dict(passbar=pb, fresh=fr, placebo=pl), indent=1, default=str))
    print(S[S.slip == HEAD_SLIP][["kind", "d", "n", "trades_per_day", "c_per_share", "win_rate", "sharpe200", "t_game", "t_cluster", "pnl_per_day", "max_dd"]].round(3).to_string())
    print(pd.DataFrame(comp).round(2).to_string())
