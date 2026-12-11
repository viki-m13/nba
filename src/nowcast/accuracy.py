import numpy as np, pandas as pd, data, feats, nowstate as N, nowtrade as NT

def coverage_hours(slugs, EP):
    rs = data.restart_ms(); tot = 0.0
    for s in slugs:
        e = EP[(EP.game == s) & (EP.wc > feats.T0 + 30000)]
        if not len(e): continue
        tot += (e.wc.max() - e.wc.min()) / 3.6e6
    return tot

def play_universe(slugs, EP):
    rs = data.restart_ms(); e = EP[EP.game.isin(slugs) & (EP.wc > feats.T0 + 30000)].copy()
    e = e[~e.wc.apply(lambda w: any(r - 10000 <= w < r + 70000 for r in rs))]
    e["cls"] = np.where(e.dh > 0, "H", "A") + (e.dh + e.da).astype(str)
    e["pts"] = e.dh + e.da
    return e

def tables(C, post, delay, EP, slugs, tag):
    """C: labelled candidate table (cls), post: n x 7 posteriors aligned. Returns dict of DataFrames."""
    names = ["none", "H1", "H2", "H3", "A1", "A2", "A3"]
    C = C.reset_index(drop=True).copy()
    C["amax"] = post[:, 1:].argmax(1) + 1; C["conf"] = post[np.arange(len(C)), C.amax]; C["pred"] = [names[k] for k in C.amax]; C["pscore"] = 1 - post[:, 0]
    plays = play_universe(slugs, EP); hrs = coverage_hours(slugs, EP)
    # which plays were matched: recompute via label table (C.cls != none) -> need play ids: use pw (play wc) + game
    m = C[C.cls != "none"].copy()
    m["exact"] = (m.pred == m.cls); m["team_ok"] = (m.pred.str[0] == m.cls.str[0]); m["pts_ok"] = (m.pred.str[1] == m.cls.str[1])
    m["pts"] = m.cls.str[1].astype(int)
    plays["matched"] = plays.apply(lambda r: ((m.game == r.game) & (m.pw == r.wc)).any(), axis=1)
    det = plays.groupby("pts").matched.agg(["size", "sum"]).rename(columns={"size": "plays", "sum": "detected"}); det.loc["all"] = [len(plays), int(plays.matched.sum())]
    det["rate"] = det.detected / det.plays
    # matched candidates restricted to universe
    # by conf bucket
    bins = [0, .2, .3, .45, .6, 1.01]; C["bucket"] = pd.cut(C.conf, bins, right=False)
    b = C.groupby("bucket").apply(lambda d: pd.Series(dict(cands=len(d), true_events=int((d.cls != "none").sum()), exact_correct=int(((d.cls != "none") & (d.pred == d.cls)).sum()),
                                                           team_correct=int(((d.cls != "none") & (d.pred.str[0] == d.cls.str[0])).sum()), false_pos=int((d.cls == "none").sum())))).reset_index()
    b["precision_exact"] = b.exact_correct / b.cands; b["precision_event"] = b.true_events / b.cands
    out = dict(det=det.reset_index(), conf=b)
    lv = []
    for th in (0.0, 0.2, 0.3, 0.45, 0.6):
        s = C[C.conf >= th]; ok = ((s.cls != "none") & (s.pred == s.cls)).sum(); fp = (s.cls == "none").sum()
        lv.append(dict(conf_min=th, predicted=len(s), true_events=int((s.cls != "none").sum()), exact_correct=int(ok), precision_exact=ok / max(len(s), 1), recall_exact=ok / len(plays),
                       false_pos=int(fp), fp_per_hour=fp / hrs, team_acc_among_true=float((s[s.cls != 'none'].pred.str[0] == s[s.cls != 'none'].cls.str[0]).mean()),
                       pts_acc_among_true=float((s[s.cls != 'none'].pred.str[1] == s[s.cls != 'none'].cls.str[1]).mean())))
    out["levels"] = pd.DataFrame(lv); out["hours"] = hrs; out["n_plays"] = len(plays); out["n_cands"] = len(C)
    # lead times for matched candidates
    ld = []
    for s in slugs:
        F = N.Feed(s); O = F.O
        for r in m[m.game == s].itertuples():
            Tinf = r.c + delay * 1000
            hs, as_ = (None, None)
            pl = plays[(plays.game == s) & (plays.wc == r.pw)]
            if not len(pl): continue
            pl = pl.iloc[0]
            sp = O[(O.src == 1) & (O.H == pl.hs) & (O.A == pl.as_) & (O.recv >= pl.wc)]
            es = F.e[(F.e.ord == pl.ord)]
            ld.append(dict(game=s, conf=r.conf if hasattr(r, "conf") else np.nan, exact=bool(r.exact), c_minus_wc=(r.c - pl.wc) / 1000, lead_sports=(sp.recv.min() - Tinf) / 1000 if len(sp) else np.nan,
                           lead_espn=(es.recv.iloc[0] - Tinf) / 1000 if len(es) and not bool(pl.backfill) else np.nan))
    out["lead"] = pd.DataFrame(ld)
    return out, C
