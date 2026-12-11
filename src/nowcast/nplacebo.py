import numpy as np, pandas as pd, data, nowstate as N, nowtrade as NT, infer, feats
rng = np.random.default_rng(12345)

def _signals_from_none(F, Ts, extra_rows_fn, kind, label_c=None):
    """Ts: trigger times; extra_rows_fn(T)->(state row dict) ; returns signals using hypothesis 'none' only."""
    rows = []; meta = []
    for T in Ts:
        r = extra_rows_fn(T)
        if r is None: continue
        rows.append(r)
        ts_h, ts_a = NT.true_score(F, T - N.L_BOOK)
        meta.append(dict(i=len(meta), T=int(T), c=int(T), obs_src=-1, obs_H=r["home_score"], obs_A=r["away_score"], obs_e0=0, true_H=ts_h, true_A=ts_a,
                         est_H=r["home_score"], est_A=r["away_score"], per=r["period"], tleft=r["t"]))
    if not rows: return pd.DataFrame()
    R_, P = N.panel_for(F, rows)
    g = F.g; mids = [m["market_id"] for m in g["markets"]]; mi = {m: j for j, m in enumerate(mids)}
    A = np.full((len(rows), len(mids)), np.nan); A[P.si.values, [mi[x] for x in P.market_id.values]] = P.p.values
    decs = []
    for q, m in enumerate(meta): m["p"] = np.vstack([A[q]] + [np.full(len(mids), np.nan)] * 6); decs.append(m)
    post = np.zeros((len(decs), 7)); post[:, 0] = 1
    cfg = dict(mode="robust", th=0.0)      # robust over {none} only (posteriors of classes are 0)
    return NT.gen_signals(F.slug, decs, mids, post, cfg, kind=kind)

def sports_signals(F):
    O = F.O[F.O.src == 1]; Ts = (O.recv.values + 0).tolist()
    def fn(T):
        o = F.obs_at(T); x = F.espn_row_at(T)
        if o is None or x is None: return None
        k = np.searchsorted(F.recv, T, side="right") - 1; o = F.O.iloc[k]    # the message itself (exact feed state, as last night)
        if o.src != 1: return None
        return N.make_row(F, T, o, x, [], extrap=False)
    return _signals_from_none(F, Ts, fn, "sports")

def oracle_signals(F, EP):
    e = EP[(EP.game == F.slug) & (EP.wc > feats.T0 + 30000)]
    S = F.S; sw = S.wallclock_ms.values
    class _O: pass
    Ts = []; objs = {}
    for r in e.itertuples():
        T = int(r.wc + N.L_BOOK); j = np.searchsorted(S.ord.values, r.ord)
        j = int(np.searchsorted(S.ord.values, r.ord)); 
        if j >= len(S): continue
        s = S.iloc[j]; o = pd.Series(dict(e0=float(r.wc), per=int(s.period), clk=float(s.clock_s), H=int(s.home_score), A=int(s.away_score), h1=bool(s.h1_done), src=2, recv=T))
        objs[T] = (o, s); Ts.append(T)
    def fn(T):
        o, s = objs[T]; return N.make_row(F, T, o, s, [], extrap=False)
    return _signals_from_none(F, Ts, fn, "oracle")

def random_signals(F, decs_T, hist_events, ndraw=20, lo=30, hi=300):
    out = []
    for dr in range(ndraw):
        Ts = []
        for T in decs_T:
            sh = rng.uniform(lo, hi) * 1000 * rng.choice([-1, 1]); Ts.append(int(T + sh))
        def fn(T):
            o = F.obs_at(T); x = F.espn_row_at(T)
            if o is None or x is None: return None
            h = [e for e in hist_events if e[0] < T]
            return N.make_row(F, T, o, x, h)
        s = _signals_from_none(F, Ts, fn, "random")
        if len(s): s["draw"] = dr; out.append(s)
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame()
