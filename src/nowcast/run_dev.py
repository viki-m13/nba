import sys, warnings, pickle; warnings.filterwarnings("ignore"); sys.path.insert(0, "/home/user/nba/src/nowcast")
import data, infer, labels, nowstate as N, nowtrade as NT, numpy as np, pandas as pd
EP = labels.espn_plays()
C = pd.concat([infer.cand_table(s) for s in data.DEV], ignore_index=True); C = infer.label_cands(C, EP)
C.to_pickle(f"{data.CACHE}/dev_cands.pkl")
post = {}
for dl in infer.DELAYS:
    post[dl] = np.zeros((len(C), 7))
    for g in data.DEV:
        tr = C[C.game != g]; te = C[C.game == g]; nc = infer.Nowcaster(dl).fit(tr); nc.predict(te); post[dl][te.index.values] = nc.post
pickle.dump(post, open(f"{data.CACHE}/dev_post.pkl", "wb"))
SIG = {k: [] for k in NT.CFGS}; DEC = []
for slug in data.DEV:
    F = N.Feed(slug)
    for dl in infer.DELAYS:
        d = C[C.game == slug]; ix = d.index.values
        out = NT.build_decisions(slug, d, post[dl][ix], dl, F)
        if not out: continue
        decs, mids = out
        for m in decs: DEC.append(dict(game=slug, delay=dl, **{k: v for k, v in m.items() if k != "p"}))
        for name, cfg in NT.CFGS.items():
            if cfg["delay"] != dl: continue
            s = NT.gen_signals(slug, decs, mids, post[dl][ix], cfg)
            if len(s): SIG[name].append(s)
    print(slug, {k: sum(len(x) for x in v) for k, v in SIG.items()}, flush=True)
SIG = {k: (pd.concat(v, ignore_index=True) if v else pd.DataFrame()) for k, v in SIG.items()}
pickle.dump((SIG, pd.DataFrame(DEC)), open(f"{data.CACHE}/dev_signals.pkl", "wb"))
rows = []
for name, s in SIG.items():
    for off in (50,):
        f = NT.simulate_top(s, off) if len(s) else pd.DataFrame()
        rows.append(dict(cfg=name, off=off, signals=len(s), **NT.summarize(f)))
        if len(f): f.to_csv(f"{data.RES}/dev_fills_{name}.csv", index=False)
R = pd.DataFrame(rows); print(R.round(3).to_string()); R.to_csv(f"{data.RES}/dev_configs.csv", index=False)
