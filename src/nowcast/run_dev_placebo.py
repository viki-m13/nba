import sys, warnings, pickle; warnings.filterwarnings("ignore"); sys.path.insert(0, "/home/user/nba/src/nowcast")
import data, infer, labels, nowstate as N, nowtrade as NT, nplacebo as PB, numpy as np, pandas as pd
EP = labels.espn_plays(); C = pd.read_pickle(f"{data.CACHE}/dev_cands.pkl"); post = pickle.load(open(f"{data.CACHE}/dev_post.pkl", "rb"))
SIG, DEC = pickle.load(open(f"{data.CACHE}/dev_signals.pkl", "rb"))
res = []; allf = {}
SP, OR, RD = [], [], []
for slug in data.DEV:
    F = N.Feed(slug); SP.append(PB.sports_signals(F)); OR.append(PB.oracle_signals(F, EP))
    d = C[C.game == slug]; dl = 1.0; ix = d.index.values; ps = post[dl][ix]
    hist = []
    for r, p in zip(d.itertuples(), ps):
        k = int(np.argmax(p[1:])) + 1
        if p[k] >= NT.HIST_CONF: hist.append((int(r.c), NT.CLASSES[k][0], NT.CLASSES[k][1]))
    RD.append(PB.random_signals(F, (d.c.values + 1000).tolist(), hist, ndraw=10))
    print(slug, flush=True)
SP, OR, RD = [pd.concat(x, ignore_index=True) for x in (SP, OR, RD)]
for name, s in (("sports_WS", SP), ("oracle", OR)):
    f = NT.simulate_top(s, 50); allf[name] = f; res.append(dict(variant=name, signals=len(s), **NT.summarize(f)))
rr = []
for dr, s in RD.groupby("draw"):
    f = NT.simulate_top(s, 50); rr.append(NT.summarize(f))
R = pd.DataFrame(rr); res.append(dict(variant="random(mean of 10 draws)", signals=len(RD) / 10, fills=R.fills.mean(), usd=R.usd.mean(), avg_px=R.avg_px.mean(), win=R.win.mean(), pnl=R.pnl.mean(), cps=R.cps.mean()))
for name in ("d1.0_pt30", "d1.0_rb35"):
    s = SIG[name]
    for off in (50, 2050, 10050):
        f = NT.simulate_top(s, off); res.append(dict(variant=f"{name} +{off-50}ms", signals=len(s), **NT.summarize(f)))
print(pd.DataFrame(res).round(3).to_string())
