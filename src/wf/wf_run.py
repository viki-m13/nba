"""Walk-forward selection + stats + compounding + hand-checks.  Writes results/wf/{wf_trades.csv,wf_monthly.csv,wf_results.json,wf_tables.md}.  Spec: results/wf/WF_SPEC.md"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
import wfworld as WW
from engine import daily_stats
from compound import add_capacity, simulate_bankroll
from grid import GRID, FROZEN_NAMES, VARIANTS
OUT = os.path.join(WW.ROOT, "results", "wf"); WFC = WW.WFC
SQ = np.sqrt(200)

# ---------------- data
G = {v: pd.read_parquet(f"{WFC}/grid_{v}.parquet") for v in VARIANTS}
for v, F in G.items():
    F["day"] = F.day.astype(str)
    fr_c = np.maximum(F.fee_rate_used.fillna(0.0).values, 0.03)
    F["pnl_mkt"] = F.pnl                                                    # market fee (NaN->0), as in frozen engine
    F["pnl_cons"] = F.shares * (F.outcome - F.px - fr_c * F.px * (1 - F.px))
    F["fr_cons"] = fr_c
meta_days = {}
for sp in ("DEV", "VAL", "HOLD"):
    m = pd.read_parquet(f"{WFC}/markets_hold.parquet") if sp == "HOLD" else pd.read_parquet(f"/home/user/nbadata/strat_cache/markets_{sp.lower()}.parquet")
    m = m[m.yes_final.notna()]
    meta_days[sp] = sorted(m.drop_duplicates("espn_event_id").game_date.astype(str).unique())
# DEV/VAL cached markets may include bad-sync games; use the days of the worlds instead (exactly w.days) -> rebuild from fills grid worlds below
import strategy as ST
from world import load_world
Wd = {"DEV": load_world("DEV"), "VAL": load_world("VAL"), "HOLD": WW.load_hold_world()}
ALL_DAYS = sorted({str(d) for w in Wd.values() for d in w.days})
MONTHS = sorted({d[:7] for d in ALL_DAYS})
TEST_MONTHS = MONTHS[1:]
TEST_DAYS = [d for d in ALL_DAYS if d[:7] >= TEST_MONTHS[0]]
print("months", MONTHS, "n days", len(ALL_DAYS), "test days", len(TEST_DAYS))


def sharpe_days(s, days):
    d = s.reindex(days, fill_value=0.0)
    sd = d.std(ddof=1)
    return d.mean() / sd * SQ if sd > 0 else np.nan


def select(v, fee, ex2c, M):
    """Return (chosen cfg or None, table of train stats)."""
    F = G[v]; col = "pnl_cons" if fee == "cons" else "pnl_mkt"
    tr = F[F.month < M]
    if ex2c: tr = tr[tr.price > 0.02]
    days = [d for d in ALL_DAYS if d[:7] < M]
    rows = []
    for name in GRID:
        x = tr[tr.cfg == name]
        n = len(x)
        s = x.groupby("day")[col].sum()
        sh = sharpe_days(s, days) if n else np.nan
        cps = 100 * x[col].sum() / x.shares.sum() if n else np.nan
        rows.append(dict(cfg=name, n_train=n, sharpe=sh, cps=cps))
    t = pd.DataFrame(rows)
    el = t[(t.n_train >= 50) & t.sharpe.notna()]
    if el.empty: return None, t
    # tie-break higher c/share, then grid order (stable)
    el = el.assign(_o=range(len(el))).sort_values(["sharpe", "cps", "_o"], ascending=[False, False, True])
    return el.iloc[0].cfg, t


SEL = {}   # (fee, ex2c) -> {month: (cfg, table)}
for fee in ("cons", "mkt"):
    for ex in (False, True):
        SEL[(fee, ex)] = {M: select("base", fee, ex, M) for M in TEST_MONTHS}


def pick(v, selmap, M_list=None):
    parts = []
    for M, (cfg, _) in selmap.items():
        if cfg is None: continue
        F = G[v]; parts.append(F[(F.cfg == cfg) & (F.month == M)])
    return pd.concat(parts, ignore_index=True) if parts else G[v].iloc[:0]


def fixed(v, name, start=TEST_MONTHS[0]):
    F = G[v]; return F[(F.cfg == name) & (F.month >= start)]


def stats(fl, col, days, label):
    t = fl.copy(); t["pnl"] = t[col]; t["px"] = t.px
    r = daily_stats(t, days)
    if not r.get("n"): return dict(label=label, n=0)
    d = t.groupby("day").pnl.sum().reindex(days, fill_value=0.0)
    eq = d.cumsum(); r["max_dd"] = float((eq - eq.cummax()).min())
    mo = t.groupby("month").pnl.sum(); r["worst_month"] = float(mo.min()); r["worst_month_name"] = mo.idxmin()
    r["final_pnl"] = float(eq.iloc[-1]); r["label"] = label
    return r


def sweep_cols(label_prefix, fee, fl_by_v, days=TEST_DAYS):
    col = "pnl_cons" if fee == "cons" else "pnl_mkt"
    return [stats(fl_by_v[k], col, days, f"{label_prefix} {k}") for k in fl_by_v]


R = {}   # all rows
rows = []
def add(label, fl, fee, days=TEST_DAYS):
    col = "pnl_cons" if fee == "cons" else "pnl_mkt"
    r = stats(fl, col, days, label); r["fee"] = fee; rows.append(r); return r

for fee in ("cons", "mkt"):
    sel = SEL[(fee, False)]; selx = SEL[(fee, True)]
    base = pick("base", sel)
    add("WF (start 2025-11)", base, fee)
    add("WF (start 2025-12)", base[base.month >= "2025-12"], fee, [d for d in TEST_DAYS if d[:7] >= "2025-12"])
    add("WF ex price<=0.02 (post-filter)", base[base.price > 0.02], fee)
    selx_f = pick("base", selx); add("WF ex<=0.02 (selection redone ex<=0.02)", selx_f[selx_f.price > 0.02], fee)
    for vv, nm in (("slip1", "WF +1c slip"), ("slip2", "WF +2c slip"), ("d30", "WF d=30s")):
        add(nm, pick(vv, sel), fee)
    for fn, g in FROZEN_NAMES.items():
        add(f"fixed {fn}", fixed("base", g), fee)
        add(f"fixed {fn} ex<=0.02", fixed("base", g).query("price > 0.02"), fee)
        if fn in ("C1_LOCK_NONML", "C3_EXACT"):
            add(f"fixed {fn} +1c slip", fixed("slip1", g), fee)
            add(f"fixed {fn} d=30s", fixed("d30", g), fee)
SUM = pd.DataFrame(rows)

# ---------------- monthly
mrows = []
def monthly(series, fl, col, fee):
    for M in TEST_MONTHS:
        days = [d for d in ALL_DAYS if d[:7] == M]
        x = fl[fl.month == M]
        cfg = ",".join(sorted(x.cfg.unique())) if len(x) else (SEL[(fee, False)].get(M, (None,))[0] if series.startswith("WF") else None)
        d = x.groupby("day")[col].sum().reindex(days, fill_value=0.0)
        sd = d.std(ddof=1)
        gp = x.groupby("espn_id")[col].sum()
        mrows.append(dict(series=series, fee=fee, month=M, cfg=cfg, n_days=len(days), trades=len(x), pnl=x[col].sum() if len(x) else 0.0,
                          cps=100 * x[col].sum() / x.shares.sum() if len(x) else np.nan, win=float((x[col] > 0).mean()) if len(x) else np.nan,
                          sharpe_month=d.mean() / sd * SQ if sd > 0 else np.nan, worst_game=gp.min() if len(gp) else np.nan))
for fee in ("cons", "mkt"):
    col = "pnl_cons" if fee == "cons" else "pnl_mkt"
    monthly("WF", pick("base", SEL[(fee, False)]), col, fee)
    monthly("WF_ex<=0.02", pick("base", SEL[(fee, False)]).query("price > 0.02"), col, fee)
    for fn, g in FROZEN_NAMES.items(): monthly(f"fixed_{fn}", fixed("base", g), col, fee)
MON = pd.DataFrame(mrows); MON.to_csv(f"{OUT}/wf_monthly.csv", index=False)

# selection log
selrows = []
for (fee, ex), d in SEL.items():
    for M, (cfg, t) in d.items():
        top = t[t.n_train >= 50].sort_values("sharpe", ascending=False).head(3)
        selrows.append(dict(fee=fee, ex2c=ex, month=M, chosen=cfg, **({} if cfg is None else t[t.cfg == cfg].iloc[0].drop("cfg").to_dict()),
                            n_eligible=int((t.n_train >= 50).sum()), runner_up=",".join(f"{r.cfg}({r.sharpe:.1f})" for r in top.iloc[1:3].itertuples())))
SELDF = pd.DataFrame(selrows)

# ---------------- trades csv (headline: cons selection, cons pnl)
head = pick("base", SEL[("cons", False)]).sort_values("fill_ts")
head.assign(pnl_headline=head.pnl_cons).drop(columns=["pnl"]).to_csv(f"{OUT}/wf_trades.csv", index=False)

# ---------------- compounding
def with_capacity(fl):
    parts = []
    for sp, w in Wd.items():
        x = fl[fl.world == sp]
        if len(x): parts.append(add_capacity(x.reset_index(drop=True), w.tape))
    return pd.concat(parts, ignore_index=True)

def compound(fl, fee, label):
    f = fl.copy(); f["fee_rate_used"] = f.fr_cons if fee == "cons" else f.fee_rate_used.fillna(0.0)
    f = f.sort_values("fill_ts").reset_index(drop=True)
    out = []; curves = {}
    for B0 in (100, 1000, 10000):
        gr, tr, mdd = simulate_bankroll(f, TEST_DAYS, B0, 0.25)
        gr = gr.reindex(TEST_DAYS).fillna(1.0)
        eq = B0 * gr.cumprod()
        out.append(dict(label=label, fee=fee, B0=B0, geo_growth_pct_day=100 * (np.exp(np.log(gr).mean()) - 1), final=float(eq.iloc[-1]), max_dd_pct=100 * mdd,
                        n_stakes=len(tr), book_bound_pct=100 * float(tr.book_bound.mean()) if len(tr) else np.nan, avg_stake=float(tr.stake.mean()) if len(tr) else np.nan,
                        mean_daily_growth_pct=100 * (gr.mean() - 1)))
        curves[B0] = eq
    return out, curves

COMP = []; CURVES = {}
need = {
 "WF headline": pick("base", SEL[("cons", False)]),
 "WF ex<=0.02": pick("base", SEL[("cons", False)]).query("price > 0.02"),
 "fixed C1": fixed("base", FROZEN_NAMES["C1_LOCK_NONML"]),
 "fixed C3": fixed("base", FROZEN_NAMES["C3_EXACT"]),
}
cap_base = with_capacity(pd.concat([need["WF headline"], need["fixed C1"], need["fixed C3"]]).drop_duplicates(["cfg", "world", "market_id", "side", "pi"]))
key = ["cfg", "world", "market_id", "side", "pi"]
for lab, fl in need.items():
    f2 = fl.merge(cap_base[key + ["avail_sh", "avail_px"]], on=key, how="left")
    o, c = compound(f2, "cons", lab); COMP += o; CURVES[lab + "|cons"] = c
fm = pick("base", SEL[("mkt", False)]); cm = with_capacity(fm)
o, c = compound(fm.merge(cm[key + ["avail_sh", "avail_px"]], on=key, how="left"), "mkt", "WF market-fee"); COMP += o; CURVES["WF market-fee|mkt"] = c
COMPDF = pd.DataFrame(COMP)

# ---------------- daily series for plots
def daily_cum(fl, col): return fl.groupby("day")[col].sum().reindex(TEST_DAYS, fill_value=0.0).cumsum()
PL = pd.DataFrame({
  "WF headline (cons. fee)": daily_cum(need["WF headline"], "pnl_cons"),
  "WF ex <=$0.02 prints": daily_cum(need["WF ex<=0.02"], "pnl_cons"),
  "fixed C1": daily_cum(need["fixed C1"], "pnl_cons"),
  "fixed C3": daily_cum(need["fixed C3"], "pnl_cons")})
PL.to_csv(f"{OUT}/wf_equity_series.csv")
pd.DataFrame({"WF headline": CURVES["WF headline|cons"][100], "WF ex<=0.02": CURVES["WF ex<=0.02|cons"][100]}).to_csv(f"{OUT}/wf_compound_series_100.csv")

# ---------------- hand-checks of 3 headline trades
rng = np.random.default_rng(7)
hc = []
hd = head.copy()
picks = []
for typ in ["total", "1h_spread", "spread"]:
    x = hd[(hd.typ == typ) & (hd.price > 0.5)]
    if len(x): picks.append(x.sample(1, random_state=int(rng.integers(1e6))).iloc[0])
for r in picks:
    w = Wd[r.world]; mk = w.m[w.m.market_id == r.market_id].iloc[0]; st = w.S.iloc[int(r.si)]
    tp = w.f[(w.f.market_id == r.market_id) & (w.f.ts >= r.fill_ts - 3) & (w.f.ts <= r.fill_ts + 3)][["ts", "yes_price", "size", "tby", "maker_id", "taker_id"]]
    nb = w.S[(w.S.espn_id == r.espn_id) & (w.S.seq.between(st.seq - 1, st.seq + 1))][["seq", "period", "clock_s", "home_score", "away_score", "wc", "type_text"]]
    # independent first-print check on raw fills
    ff = w.f[(w.f.market_id == r.market_id) & (w.f.ts >= r.sig_ts + 1) & (w.f.tby == bool(r.side == 1)) & (w.f.maker_id != w.f.taker_id)].sort_values("ts").head(1)
    rawpx = float(ff.yes_price.iloc[0] if r.side == 1 else 1 - ff.yes_price.iloc[0]) if len(ff) else np.nan
    hc.append(dict(row=dict(cfg=r.cfg, world=r.world, day=r.day, typ=r.typ, market_id=int(r.market_id), slug=str(mk.get("slug", "")), line=mk.line, yes_team=mk.yes_team,
                    away=mk.away, home=mk.home, side="YES" if r.side == 1 else "NO", p_model=round(float(r.p_side), 4), limit=round(float(r.limit), 4), sig_ts=int(r.sig_ts),
                    fill_ts=int(r.fill_ts), fill_px=float(r.px), print_size=float(r.psize), shares=round(float(r.shares), 2), yes_final=mk.yes_final,
                    pnl_cons=round(float(r.pnl_cons), 3), game_last_play_wc=int(r.end), pre_buzzer=bool(r.fill_ts < r.end)),
                   state_play=st[["seq", "period", "clock_s", "home_score", "away_score", "wc", "type_text"]].to_dict(),
                   indep_first_print_after_signal=dict(ts=int(ff.ts.iloc[0]) if len(ff) else None, px=rawpx, matches=bool(len(ff) and ff.ts.iloc[0] == r.fill_ts and abs(rawpx - r.price) < 1e-9)),
                   plays=nb.to_string(), tape=tp.to_string()))

json.dump(dict(summary=SUM.to_dict("records"), comp=COMPDF.to_dict("records"), sel=SELDF.to_dict("records"), hand=hc, test_days=len(TEST_DAYS), months=MONTHS), open(f"{OUT}/wf_results.json", "w"), default=str, indent=1)
SUM.to_csv(f"{OUT}/wf_summary.csv", index=False); COMPDF.to_csv(f"{OUT}/wf_compounding.csv", index=False); SELDF.to_csv(f"{OUT}/wf_selection.csv", index=False)
pd.set_option("display.width", 250, "display.max_columns", 50)
print(SELDF[(SELDF.ex2c == False)][["fee", "month", "chosen", "n_train", "sharpe", "cps", "n_eligible", "runner_up"]].to_string())
print(SUM[["label", "fee", "n", "trades_per_day", "c_per_share", "win_rate", "pnl", "pnl_per_day", "sharpe200", "t_game", "worst_game", "worst_month", "max_dd"]].round(3).to_string())
print(COMPDF.round(3).to_string())
