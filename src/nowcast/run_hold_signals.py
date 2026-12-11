"""STAGE A of the single HOLD run: frozen classifier (fit on the 6 DEV games) -> HOLD candidates, accuracy tables, signals for the 2 chosen configs + placebos."""
import sys, warnings, pickle; warnings.filterwarnings("ignore"); sys.path.insert(0, "/home/user/nba/src/nowcast")
import data, infer, labels, accuracy as A, nowstate as N, nowtrade as NT, nplacebo as PB, numpy as np, pandas as pd
CHOSEN = ["d1.0_pt30", "d1.0_rb35"]
EP = labels.espn_plays()
Cd = pd.read_pickle(f"{data.CACHE}/dev_cands.pkl")
models = {dl: infer.Nowcaster(dl).fit(Cd) for dl in infer.DELAYS}
Ch = pd.concat([infer.cand_table(s) for s in data.HOLD], ignore_index=True); Ch = infer.label_cands(Ch, EP)
post = {}
for dl in infer.DELAYS:
    models[dl].predict(Ch); post[dl] = models[dl].post.copy()
acc = {}
for dl in infer.DELAYS:
    o, Cx = A.tables(Ch, post[dl], dl, EP, data.HOLD, "hold"); acc[dl] = o
    for k in ("det", "conf", "levels", "lead"): o[k].to_csv(f"{data.RES}/hold_acc_{k}_d{dl}.csv", index=False)
pickle.dump((Ch, post, acc), open(f"{data.CACHE}/hold_cands.pkl", "wb"))
SIG = {k: [] for k in CHOSEN}; PL = {"sports": [], "oracle": [], **{f"random_{k}": [] for k in CHOSEN}}; DEC = []
for slug in data.HOLD:
    F = N.Feed(slug); dl = 1.0
    d = Ch[Ch.game == slug]; ix = d.index.values
    out = NT.build_decisions(slug, d, post[dl][ix], dl, F)
    if out:
        decs, mids = out
        for m in decs: DEC.append(dict(game=slug, delay=dl, **{k: v for k, v in m.items() if k != "p"}))
        for name in CHOSEN:
            cfg = NT.CFGS[name]; s = NT.gen_signals(slug, decs, mids, post[dl][ix], cfg)
            if len(s): SIG[name].append(s)
            hist = []
            for r, p in zip(d.itertuples(), post[dl][ix]):
                k = int(np.argmax(p[1:])) + 1
                if p[k] >= NT.HIST_CONF: hist.append((int(r.c), NT.CLASSES[k][0], NT.CLASSES[k][1]))
            trig = []
            for m in decs:
                p = post[dl][ix][m["i"]]
                ok = (p[1:].max() >= cfg["th"]) if cfg["mode"] == "point" else ((1 - p[0]) >= cfg["th"])
                if ok: trig.append(m["T"])
            s = PB.random_signals(F, trig, hist, ndraw=20)
            if len(s): PL[f"random_{name}"].append(s)
    PL["sports"].append(PB.sports_signals(F)); PL["oracle"].append(PB.oracle_signals(F, EP))
    print(slug, {k: sum(len(x) for x in v) for k, v in SIG.items()}, flush=True)
SIG = {k: pd.concat(v, ignore_index=True) if v else pd.DataFrame() for k, v in SIG.items()}
PL = {k: pd.concat(v, ignore_index=True) if v else pd.DataFrame() for k, v in PL.items()}
pickle.dump((SIG, PL, pd.DataFrame(DEC)), open(f"{data.CACHE}/hold_signals.pkl", "wb"))
print({k: len(v) for k, v in SIG.items()}, {k: len(v) for k, v in PL.items()})
