#!/usr/bin/env python3
"""Build decision-time panels: one row per (market, decision time) with market price, model prob(s), outcome, game features.
Never reads outcomes into any statistic here; evaluation scripts choose the period.  Output /home/user/nbadata/predict/panel_<type>.parquet"""
import glob, os, sys
import numpy as np, pandas as pd
from scipy.stats import norm
import common as C
from pricing import decision_prices
import props_model as PM
R = C.R; T = '/home/user/nbadata/totals'
SC = C.SC; SIGM, SIGT = SC['sig_margin'], SC['sig_total']
g = pd.read_parquet(f'{R}/gt.parquet'); gm, gt_ = C.sched_adj(g); av = pd.read_parquet(f'{R}/avail.parquet')[['espn_id', 'd_out']]; av['espn_id'] = av.espn_id.astype(str)
g['espn_id'] = g.espn_id.astype(str); g = g.merge(av, on='espn_id', how='left')
import json as _j; AB = _j.load(open(f'{R}/avail_coef.json'))['beta']
g['mu_m'] = gm + AB * g.d_out.fillna(0).values; g['mu_t'] = gt_
G = g.set_index('event_slug')


def load_trades(grp):
    return C.load_trades(grp)


def attach(m):
    m = m[m.event_slug.isin(G.index)].copy()
    cols = ['period', 'espn_id', 'home', 'away', 'mu_m', 'mu_t', 'pc_spread', 'pc_ou', 'dk_p_home', 'home_win', 'margin', 'total', 'h_id', 'a_id', 'pre_margin', 'exp_total']
    return m.join(G[cols].rename(columns={'home': 'g_home', 'away': 'g_away'}), on='event_slug')


def model_probs(m):
    """returns q_model, q_dk for YES of each market (NaN where not applicable)"""
    q = np.full(len(m), np.nan); qd = np.full(len(m), np.nan)
    t = m.mtype.values; L = m.line.values
    yes_home = (m.yes_team.values == m.g_home.values)
    # moneyline: YES = away
    k = t == 'moneyline'
    q[k] = 1 - norm.cdf(m.mu_m.values[k] / SIGM)
    with np.errstate(all='ignore'):
        dkm = -m.pc_spread.values
        qd[k] = 1 - m.dk_p_home.values[k]
        for nm in ('spreads', 'first_half_spreads'):
            k = t == nm; sc = 1.0 if nm == 'spreads' else 0.5   # 1H: margin scale ~0.5 mean, 0.72 sd (crude)
            sd = SIGM if nm == 'spreads' else SIGM * 0.72
            mu = m.mu_m.values * sc; md = dkm * sc
            q[k] = np.where(yes_home[k], norm.cdf((mu[k] + L[k]) / sd), norm.cdf((L[k] - mu[k]) / sd))
            qd[k] = np.where(yes_home[k], norm.cdf((md[k] + L[k]) / sd), norm.cdf((L[k] - md[k]) / sd))
        k = t == 'total'
        q[k] = 1 - norm.cdf((L[k] - m.mu_t.values[k]) / SIGT); qd[k] = 1 - norm.cdf((L[k] - m.pc_ou.values[k]) / SIGT)
    return q, qd


def build(kind):
    if kind == 'total':
        m = pd.read_parquet(f'{T}/markets.parquet'); m = m[m.market_type == 'total'].rename(columns={'market_type': 'mtype'})
        m['yes_team'] = None; m['fee_rate_mkt'] = m.fee_rate; tr = pd.read_parquet(f'{T}/fills.parquet')
    else:
        m = pd.read_parquet(f'{R}/markets_ml.parquet'); m['fee_rate_mkt'] = m.fee_rate
        mt = dict(moneyline=['moneyline'], spreads=['spreads'], ml1h=['first_half_moneyline'], props=['points', 'rebounds', 'assists'])[kind]
        m = m[m.mtype.isin(mt)]; tr = load_trades({'moneyline': 'moneyline', 'spreads': 'spreads', 'ml1h': 'ml1h', 'props': 'props'}[kind])
    m = m[m.yes_final.isin([0.0, 1.0]) & (m.game_date <= '2026-12-17')]
    m = attach(m)
    tr = tr[tr.market_id.isin(m.market_id)]
    px = decision_prices(tr, m[['market_id', 'game_start_ts']])
    m = m.merge(px, on='market_id')
    if kind == 'props':
        b, idx, byname = PM.load_box(); qs = np.full(len(m), np.nan); mu_p = np.full(len(m), np.nan); nn = np.zeros(len(m)); sc = dict(points=1.0, rebounds=1.04, assists=1.0)
        cache = {}
        for i, r in enumerate(m.itertuples()):
            nm = PM.norm(r.player); ids = byname.get(nm)
            if not ids: continue
            # choose athlete whose latest team (before game) is in this game
            best = None
            for a in ids:
                d = idx[a]; f = PM.player_feat(d, r.D if False else r.game_start_ts, r.mtype)
                if f and f['team_id'] in (r.h_id, r.a_id): best = f; break
            if not best: continue
            # environment: game total vs league, blowout, b2b
            env = 1.0 + 0.5 * (r.mu_t - 225.0) / 225.0
            blow = 1.0 - 0.004 * max(0.0, abs(r.mu_m) - 8.0) * (best['start_frac'] if best['start_frac'] == best['start_frac'] else 0.5)
            b2b = 0.97 if best['rest_days'] < 1.6 else 1.0
            mu = best['mu0'] * env * blow * b2b * sc[r.mtype]
            mu_p[i] = mu; nn[i] = best['n']
            qs[i] = PM.q_over(mu, r.line, PM.HP['theta'][r.mtype])
        m['q_model'] = qs; m['mu_prop'] = mu_p; m['n_hist'] = nn; m['q_dk'] = np.nan
    else:
        m['q_model'], m['q_dk'] = model_probs(m)
    m['q_ladder'] = np.nan
    if kind in ('spreads', 'total'):
        import ladder as LD
        m = m.reset_index(drop=True); m['q_ladder'] = np.nan
        if kind == 'spreads':
            m['hx'] = np.where(m.yes_team == m.g_home, m.line, -m.line); m['ph'] = np.where(m.yes_team == m.g_home, m.price, 1 - m.price)
            for _, ix in m.groupby(['event_slug', 'dec']).groups.items():
                d = m.loc[ix, ['hx', 'ph', 'n']].rename(columns={'ph': 'price'}); r = LD.loo_ladder(d, 'hx')
                yh = (m.loc[ix, 'yes_team'] == m.loc[ix, 'g_home']).values; m.loc[ix, 'q_ladder'] = np.where(yh, r, 1 - r)
        else:
            for _, ix in m.groupby(['event_slug', 'dec']).groups.items():
                m.loc[ix, 'q_ladder'] = LD.loo_ladder(m.loc[ix, ['line', 'price', 'n']], 'line')
    if kind == 'moneyline' and os.path.exists(f'{R}/panel_spreads.parquet'):
        import ladder as LD
        sp = pd.read_parquet(f'{R}/panel_spreads.parquet', columns=['event_slug', 'dec', 'line', 'yes_team', 'g_home', 'price', 'n'])
        sp['hx'] = np.where(sp.yes_team == sp.g_home, sp.line, -sp.line); sp['price'] = np.where(sp.yes_team == sp.g_home, sp.price, 1 - sp.price)
        fits = {k: LD.fit_at(d, 'hx', 0.0) for k, d in sp.groupby(['event_slug', 'dec'])}      # P(home covers 0) = P(home wins)
        m['q_ladder'] = [1 - fits.get((a, b), np.nan) for a, b in zip(m.event_slug, m.dec)]  # YES = away
    m['kind'] = kind
    keep = ['market_id', 'condition_id', 'event_slug', 'game_date', 'period', 'mtype', 'line', 'yes_team', 'player', 'yes_final', 'game_start_ts', 'fee_rate_mkt',
            'dec', 'D', 'price', 'n', 'last_ts', 'src', 'q_model', 'q_dk', 'q_ladder', 'espn_id', 'g_home', 'g_away', 'home_win', 'margin', 'total', 'volume', 'yes_token'] + (['mu_prop', 'n_hist'] if kind == 'props' else [])
    keep = [c for c in keep if c in m.columns]
    m[keep].to_parquet(f'{R}/panel_{kind}.parquet', index=False); print(kind, len(m), m.groupby('period').size().to_dict())


if __name__ == '__main__':
    for k in sys.argv[1:]: build(k)
