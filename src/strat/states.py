"""Per-play game states for DEV/VAL games + model probability panel (pure game-state models, fit only on <=2024-25)."""
import os, numpy as np, pandas as pd
from common import *
import wp, tm

FOUL_T = {"Personal Foul", "Shooting Foul", "Loose Ball Foul", "Personal Take Foul", "Transition Take Foul",
          "Flagrant Foul Type 1", "Flagrant Foul Type 2", "Away from Play Foul", "Clear Path Foul", "Inbound Foul"}


def build_states(espn_ids, seasons=(2026,)):
    """One row per ESPN play (state AFTER the play), incl. the final play(s).  wc = running-max wallclock (monotone)."""
    ids = [str(x) for x in espn_ids]
    p = load_plays(ids, seasons)
    g = load_games().set_index("espn_id")
    pg = pd.read_parquet(f"{ESPN}/pregame.parquet").set_index("espn_id")
    p = p.sort_values(["espn_id", "seq"]).reset_index(drop=True)
    p["h_id"] = p.espn_id.map(g.h_id); p["a_id"] = p.espn_id.map(g.a_id)
    isf = p.type_text.isin(FOUL_T)
    hf = (isf & (p.team_id == p.h_id)).astype(np.int8); af = (isf & (p.team_id == p.a_id)).astype(np.int8)
    key = [p.espn_id, p.period]
    p["home_pf"] = hf.groupby(key).cumsum().astype(np.int8); p["away_pf"] = af.groupby(key).cumsum().astype(np.int8)
    p["t"] = p.secs_left_game
    p["cur_total"] = p.home_score + p.away_score
    p["wc"] = p.groupby("espn_id").wallclock_ts.cummax()
    p["p0"] = p.espn_id.map(pg.p0); p["pre_total"] = p.espn_id.map(pg.pre_total)
    p["n_periods"] = p.espn_id.map(g.n_periods)
    p["is_last"] = p.groupby("espn_id").cumcount(ascending=False) == 0
    # rec_pts (last 360 s) exactly as fit_tm.build_feats
    el = p.game_sec_elapsed.values.astype(float); ct = p.cur_total.values.astype(float)
    rec = np.zeros(len(p)); rs = np.zeros(len(p))
    for _, idx in p.groupby("espn_id", sort=False).indices.items():
        e = el[idx]; c = ct[idx]
        j = np.clip(np.searchsorted(e, e - 360.0, side="left") - 1, 0, None)
        base = np.where(e - 360.0 <= 0, 0.0, c[j]); rec[idx] = c - base; rs[idx] = np.minimum(e, 360.0)
    p["rec_pts"] = rec; p["rec_secs"] = rs
    # 1H end state: last play of period 2
    h1 = p[p.period == 2].groupby("espn_id").tail(1).set_index("espn_id")
    p["h1_margin"] = p.espn_id.map(h1.margin); p["h1_total"] = p.espn_id.map(h1.cur_total)
    p["h1_done"] = (p.period >= 3) | ((p.period == 2) & (p.groupby(["espn_id", "period"]).cumcount(ascending=False) == 0))
    p["ft_owed"] = p.ft_owed_home
    return p.reset_index(drop=True)


def tm_dist(S, kind, M=None):
    M = M or tm.load()
    a = tm._args(S.cur_total.values, S.t.values, S.margin.values, S.period.values, S.pre_total.values, S.p0.values, S.rec_pts.values,
                 S.rec_secs.values, S.poss_home.values, S.ft_owed.values, S.home_pf.values, S.away_pf.values, S.poss_pending.values,
                 S.game_sec_elapsed.values)
    return tm._dist(kind, M, a)


def p_over_from_dist(dist, rows, lines, kind, probs, chunk=500000):
    """P(final total > line) / P(final home margin > line) for state rows `rows` (array of state indices) and `lines`.
    Chunked to bound memory (the quantile matrix is gathered per row)."""
    mu, sg, qv, shp, ct, m = dist
    base = ct if kind == "total" else m
    rows = np.asarray(rows); L = np.asarray(lines, float) * np.ones(len(rows))
    out = np.empty(len(rows))
    for a in range(0, len(rows), chunk):
        r = rows[a:a + chunk]
        thr = np.floor(L[a:a + chunk]) + 0.5 - base[r]
        u = (thr - mu[r]) / sg[r]
        out[a:a + chunk] = 1 - tm._cdf(qv[r], probs, u)
    return out


def bad_sync_games(markets, S, tol_h=1.5):
    """ESPN wallclock tip vs market game_start_ts mismatch -> unsafe alignment; exclude those games."""
    tip = S.groupby("espn_id").wc.min()
    gs = markets.drop_duplicates("espn_event_id").set_index("espn_event_id").game_start_ts
    dt = (tip.reindex(gs.index) - gs) / 3600.0
    return set(dt.index[(dt - 0.19).abs() > tol_h])


def build_panel(markets, S, kinds=("moneyline", "spread", "total", "1h_moneyline", "1h_spread", "1h_total")):
    """Long panel of model P(YES) per (market, play-state).  Columns: market_id, si, p, exact."""
    M = tm.load()
    probs = M["quant"]["probs"]
    S = S.reset_index(drop=True)
    gidx = S.groupby("espn_id").indices
    dist_tot = tm_dist(S, "total", M); dist_mar = tm_dist(S, "margin", M)
    p_home = wp.win_prob(S.margin.values, S.t.values, S.period.values, S.p0.values, S.poss_home.values, S.ft_owed.values, S.poss_pending.values)
    out = []
    mk = markets[markets.market_type.isin(kinds)]
    for typ, X in mk.groupby("market_type"):
        rows = []
        for r in X.itertuples():
            ix = gidx.get(r.espn_event_id)
            if ix is None: continue
            rows.append((r.market_id, ix, r))
        if not rows: continue
        mid = np.concatenate([np.full(len(ix), mi) for mi, ix, _ in rows]); si = np.concatenate([ix for _, ix, _ in rows])
        line = np.concatenate([np.full(len(ix), r.line) for _, ix, r in rows])
        home_yes = np.concatenate([np.full(len(ix), r.yes_team == r.home) for _, ix, r in rows]) if typ != "total" and typ != "1h_total" else None
        p = np.full(len(si), np.nan); exact = np.zeros(len(si), bool)
        cur = S.cur_total.values[si]; mg = S.margin.values[si]; last = S.is_last.values[si]
        if typ == "moneyline":
            p = np.where(home_yes, p_home[si], 1 - p_home[si])
            fin = last
            res = np.where(home_yes, (mg > 0), (mg < 0)).astype(float)
            p = np.where(fin, res, p); exact = fin
        elif typ == "total":
            po = p_over_from_dist(dist_tot, si, line, "total", probs)
            ex_over = cur > line
            p = np.where(ex_over, 1.0, po); exact = ex_over.copy()
            p = np.where(last, (cur > line).astype(float), p); exact |= last
        elif typ == "spread":
            po = p_over_from_dist(dist_mar, si, np.where(home_yes, -line, line), "margin", probs)  # P(home margin > thr)
            p = np.where(home_yes, po, 1 - po)
            fin = last
            res = np.where(home_yes, mg + line > 0, -mg + line > 0).astype(float)
            p = np.where(fin, res, p); exact = fin.copy()
        elif typ == "1h_total":
            d = S.h1_done.values[si]; h1t = S.h1_total.values[si]
            ex_over = (cur > line) & (S.period.values[si] <= 2)
            p = np.where(d, (h1t > line).astype(float), np.where(ex_over, 1.0, np.nan)); exact = ex_over | d
        elif typ == "1h_spread":
            d = S.h1_done.values[si]; h1m = S.h1_margin.values[si]
            res = np.where(home_yes, h1m + line > 0, -h1m + line > 0).astype(float)
            p = np.where(d, res, np.nan); exact = d.copy()
        elif typ == "1h_moneyline":
            d = S.h1_done.values[si]; h1m = S.h1_margin.values[si]
            res = np.where(h1m == 0, 0.5, np.where(home_yes, (h1m > 0), (h1m < 0)).astype(float))
            p = np.where(d, res, np.nan); exact = d.copy()
        out.append(pd.DataFrame(dict(market_id=mid, si=si, p=p, exact=exact, typ=typ)))
    return pd.concat(out, ignore_index=True)
