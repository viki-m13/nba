"""Stage 3: all tables for EXEC_REPORT.md.  Writes results/exec/{exec_main.csv, exec_sens.csv, exec_months.csv, headline_*.csv/json}."""
import sys, os, json, time
sys.path.insert(0, "/home/user/nba/src/exec")
import numpy as np, pandas as pd
import xwf as XW
import xengine as X
OUT = "/home/user/nba/results/exec"; os.makedirs(OUT, exist_ok=True)
DS = [1, 2, 3, 5, 10, 15]; SLIPS = [0.0, 0.005, 0.01, 0.02]
mk = pd.read_parquet("/home/user/nbadata/poly/markets.parquet", columns=["market_id", "closed_ts"]).set_index("market_id").closed_ts


def run(tag, fee="A", slip=0.0, odd="post", redo=False, min_sh=X.MIN_SHARES, settle_close=False, comp=True, label="", fixed=None, B0s=(100, 1000, 10000)):
    """odd: 'post' = drop fills at price<=0.02 from the traded set (selection unchanged, = NBA_EQUITY_FINAL convention); 'redo' = also drop from training;
    'incl' = keep all."""
    F = XW.load(tag)
    Fc = XW.costed(F, fee, slip)
    ex = Fc[Fc.price > 0.02]
    if fixed:
        sel = Fc; test = (ex if odd != "incl" else Fc)
        t = test[(test.cfg == fixed) & (test.month >= XW.TEST_MONTHS[0])]; chosen = {m: fixed for m in XW.TEST_MONTHS}
    elif odd == "incl":
        t, chosen = XW.walk_forward(Fc)
    elif odd == "redo":
        t, chosen = XW.walk_forward(ex)
    else:
        t, chosen = XW.walk_forward(Fc, ex)
    r = XW.stats(t, label=label)
    r.update(tag=tag, fee=fee, slip=slip, odd=odd)
    curves = {}
    if comp and len(t):
        t = t.copy()
        if settle_close: t["end"] = t.market_id.map(mk).values - 600     # settle_delay (600) is added inside -> settle at market close
        co, curves = XW.compound(t, slip=slip, B0s=B0s, min_sh=min_sh)
        for c in co:
            for k, v in c.items():
                if k != "B0": r[f"c{c['B0']}_{k}"] = v
        r.update({f"capbind_{k}": v for k, v in XW.capacity_bankroll(t, slip=slip).items()})
    return r, t, chosen, curves


rows = []; t0 = time.time()
# ---------------- main grid
for ptag, pname in (("plat", "platform delay D (3/1/0 s per market)"), ("nopl", "no platform delay")):
    for model in ("first", "sweep"):
        for d in DS:
            tag = f"first_d{d}_{ptag}" if model == "first" else f"sweep_d{d}_{ptag}_ex02"
            for s in SLIPS:
                r, *_ = run(tag, "A", s, "post" if model == "first" else "incl", comp=True, label=f"{model} d={d} {ptag} +{s*100:g}c")
                r.update(model=model, d=d, pdelay=ptag); rows.append(r)
        print(ptag, model, round(time.time() - t0), flush=True)
MAIN = pd.DataFrame(rows); MAIN.to_csv(f"{OUT}/exec_main.csv", index=False)

# ---------------- sensitivities around the headline (first-print, d=1 + D, +0.5c, fee A)
H = dict(tag="first_d1_plat", fee="A", slip=0.005, odd="post")
sens = []
def add(name, **kw):
    a = {**H, **kw}
    r, t, ch, cu = run(label=name, **a)
    r["name"] = name; sens.append(r); return r, t, ch, cu
hr, ht, hch, hcu = add("HEADLINE: first-print, d=1+D, +0.5c, fee A, min-size, ex<=0.02 (post)")
add("same, incl. fills <= $0.02", odd="incl")
add("same, selection redone ex<=0.02", odd="redo")
add("same, slip 0", slip=0.0)
add("same, fee B = max(market,3%) [WF convention]", fee="B")
add("same, fee C = flat 5% (current sports schedule)", fee="C")
add("same, no fee", fee="N")
add("same, min-size/2dp/tick rounding OFF", tag="first_d1_plat_noflags")
add("same, capital locked until market close (not 600 s)", settle_close=True)
add("same, d=1 but NO platform delay", tag="first_d1_nopl")
add("same, d=1 NO platform delay, fee C (today's regime)", tag="first_d1_nopl", fee="C")
add("same, d=3 + D (block-time lag ~2 s)", tag="first_d3_plat")
for nm, cfg in (("fixed C1_LOCK_NONML", "L_NONML_p0.97_e0.01"), ("fixed C2_LOCK_ALL", "L_ALL6_p0.95_e0.02"), ("fixed C3_EXACT", "X_p0.99_e0.005")):
    add(nm + " (headline costs)", fixed=cfg)
# replica of the walk-forward headline (d=15, no D, fee B, slip 0, no flags) - validation of the machinery
r, *_ = run("legacy_d15", "B", 0.0, "incl", min_sh=0, label="REPLICA of WF_REPORT headline (d=15, fee B, no flags, incl odd)")
r["name"] = r["label"]; sens.append(r)
r, *_ = run("legacy_d15", "B", 0.0, "post", min_sh=0, label="REPLICA of NBA_EQUITY_FINAL (d=15, fee B, ex<=0.02 post)")
r["name"] = r["label"]; sens.append(r)
SENS = pd.DataFrame(sens); SENS.to_csv(f"{OUT}/exec_sens.csv", index=False)

# ---------------- headline artefacts
hcu[100].rename("equity").to_csv(f"{OUT}/headline_equity_100.csv")
ht.sort_values("fill_ts").to_csv(f"{OUT}/headline_trades.csv", index=False)
json.dump(dict(chosen=hch, headline=hr, test_days=XW.TEST_DAYS), open(f"{OUT}/headline.json", "w"), default=float, indent=1)
# by-month table for the headline
mt = []
for M in XW.TEST_MONTHS:
    x = ht[ht.month == M]
    days = [d for d in XW.ALL_DAYS if d[:7] == M]
    mt.append(dict(month=M, cfg=hch[M], D=",".join(str(int(v)) for v in sorted(x.D.unique())) if len(x) else "", fee_mode=",".join(f"{v:.2f}" for v in sorted(x.fr.unique())) if len(x) else "",
                   n_days=len(days), trades=len(x), c_per_share=100 * x.pnl.sum() / x.shares.sum() if len(x) else np.nan, win=(x.pnl > 0).mean() if len(x) else np.nan, pnl_at_cap=x.pnl.sum()))
pd.DataFrame(mt).to_csv(f"{OUT}/exec_months.csv", index=False)
print("done", round(time.time() - t0))
