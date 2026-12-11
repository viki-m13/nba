"""STAGE C: fills (full depth + top-level), placebos, per-game / per-type tables, hand-checks.  Deterministic given stage A/B outputs."""
import sys, warnings, pickle; warnings.filterwarnings("ignore"); sys.path.insert(0, "/home/user/nba/src/nowcast")
import data, nowstate as N, nowtrade as NT, numpy as np, pandas as pd
RES = data.RES; rng = np.random.default_rng(7)
SIG, PL, DEC = pickle.load(open(f"{data.CACHE}/hold_signals.pkl", "rb"))
LAD = pickle.load(open(f"{data.CACHE}/hold_ladders.pkl", "rb"))
Ch, post, acc = pickle.load(open(f"{data.CACHE}/hold_cands.pkl", "rb"))
CH = list(SIG)
# ---- ladder validation vs tob
ok = tot = 0; diffs = []
for (tok, t), lv in LAD.items():
    ta = NT.top_at(tok, t); tot += 1
    if ta is None: continue
    if lv and abs(lv[0][0] - ta[0]) < 1e-9: ok += 1
    elif not lv: diffs.append(("empty", ta[0]))
print("ladder validation: best ask equals recorded tob ask in", ok, "of", tot, "queries")
pairs = {}
def feedwrong(F, r):
    S = F.S; pr = set(zip(S.home_score.astype(int), S.away_score.astype(int))); return (int(r.obs_H), int(r.obs_A)) not in pr
FEEDS = {s: N.Feed(s) for s in data.HOLD}
def addflags(f):
    if not len(f): return f
    f = f.copy(); f["feed_wrong"] = [feedwrong(FEEDS[r.game], r) for r in f.itertuples()] if True else False
    f["tot_err"] = (f.est_H + f.est_A) - (f.true_H + f.true_A); f["mar_err"] = (f.est_H - f.est_A) - (f.true_H - f.true_A)
    f["state_exact"] = (f.tot_err == 0) & (f.mar_err == 0)
    return f
def run(sig, off, depth=True):
    if not len(sig): return pd.DataFrame()
    f = NT.simulate_top(sig, off, LAD if depth else None); return addflags(f)
def summ(f):
    d = NT.summarize(f); return d
rows = []; FILLS = {}
for name in CH:
    for off in (10, 50, 200, 2050, 10050):
        for dep in (True, False):
            if not dep and off not in (50,): continue
            f = run(SIG[name], off, dep); FILLS[(name, off, dep)] = f
            rows.append(dict(variant=name, trigger_plus_ms=off - 50 if off > 200 else off, fill_ms_after=off, depth=("full" if dep else "top-level"), signals=len(SIG[name]), **summ(f)))
for k in ("sports", "oracle"):
    for off in (10, 50, 200):
        f = run(PL[k], off, True); FILLS[(k, off, True)] = f; rows.append(dict(variant=k, trigger_plus_ms=off, fill_ms_after=off, depth="full", signals=len(PL[k]), **summ(f)))
    f = run(PL[k], 50, False); FILLS[(k, 50, False)] = f; rows.append(dict(variant=k, trigger_plus_ms=50, fill_ms_after=50, depth="top-level", signals=len(PL[k]), **summ(f)))
# random placebos (top-level only: ladders were queried only for T+50 of random signals -> full depth too)
RAND = {}
for name in CH:
    s = PL[f"random_{name}"]; rr = []
    for dr, g in s.groupby("draw"):
        f = run(g, 50, True); rr.append(dict(draw=dr, **summ(f)))
        FILLS[(f"random_{name}", 50, True, dr)] = f
    R = pd.DataFrame(rr); RAND[name] = R
    rows.append(dict(variant=f"random_{name} (mean of {len(R)} draws)", trigger_plus_ms=50, fill_ms_after=50, depth="full", signals=len(s) / max(len(R), 1), fills=R.fills.mean(), usd=R.usd.mean(),
                     avg_px=R.avg_px.mean(), win=R.win.mean(), pnl=R.pnl.mean(), cps=R.cps.mean()))
T = pd.DataFrame(rows); T.to_csv(f"{RES}/hold_trade_summary.csv", index=False); print(T.round(3).to_string())
for name, R in RAND.items(): R.to_csv(f"{RES}/hold_random_draws_{name}.csv", index=False); print(name, "random cps mean %.2f sd %.2f min %.2f max %.2f; pnl mean %.1f sd %.1f" % (R.cps.mean(), R.cps.std(), R.cps.min(), R.cps.max(), R.pnl.mean(), R.pnl.std()))
# ---- per-game / per-type / pass-bar metrics for chosen configs @ 50 ms full depth, and for placebos
def pergame(f):
    g = f.groupby("game").agg(fills=("pnl", "size"), usd=("cost", "sum"), shares=("shares", "sum"), pnl=("pnl", "sum"), win=("win", "mean")).reindex(data.HOLD).fillna(0)
    g["cps"] = 100 * g.pnl / g.shares.replace(0, np.nan); return g
out = {}
for name in CH + ["sports", "oracle"]:
    f = FILLS[(name, 50, True)]
    if not len(f): continue
    f.to_csv(f"{RES}/hold_fills_{name}.csv", index=False)
    g = pergame(f); g.to_csv(f"{RES}/hold_pergame_{name}.csv"); out[name] = g
    gp = g.pnl.values; sh = f.shares.sum()
    best2 = np.sort(gp)[-2:].sum(); worst = gp.min()
    ex = f[~f.game.isin(g.pnl.sort_values().index[-2:])]
    # bootstrap over games (pooled cents/share)
    bs = []
    for _ in range(4000):
        pick = rng.choice(len(data.HOLD), len(data.HOLD)); gg = g.iloc[pick]; s_ = gg.shares.sum(); bs.append(100 * gg.pnl.sum() / s_ if s_ > 0 else 0.0)
    lo, hi = np.percentile(bs, [10, 90])
    fw = f[~f.feed_wrong]; ty = f.groupby("mtype").agg(fills=("pnl", "size"), pnl=("pnl", "sum"), shares=("shares", "sum"), win=("win", "mean")); ty["cps"] = 100 * ty.pnl / ty.shares
    print(f"\n== {name}: fills {len(f)} pnl {f.pnl.sum():.1f} cps {100*f.pnl.sum()/sh:.2f}; per-game pnl mean {gp.mean():.1f} sd {gp.std():.1f} sharpe-proxy {gp.mean()/(gp.std()+1e-9):.2f}; worst game {worst:.1f}; best-2 pnl {best2:.1f}; "
          f"without best2: pnl {ex.pnl.sum():.1f} cps {100*ex.pnl.sum()/max(ex.shares.sum(),1):.2f}; boot80 [{lo:.2f},{hi:.2f}]; feed_wrong fills {int(f.feed_wrong.sum())}; "
          f"excl feed_wrong: pnl {fw.pnl.sum():.1f} cps {100*fw.pnl.sum()/max(fw.shares.sum(),1):.2f}; state exact share {f.state_exact.mean():.2f}")
    print(g.round(2).to_string()); print(ty.round(2).to_string())
    ty.to_csv(f"{RES}/hold_pertype_{name}.csv")
pickle.dump({k: v for k, v in FILLS.items() if len(k) == 3}, open(f"{data.CACHE}/hold_fills.pkl", "wb"))
