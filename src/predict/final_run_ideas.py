#!/usr/bin/env python3
"""FINAL RUN part 2 (frozen): props (fixed a-priori rule: q = price + 0.5*(q_model - price); no DEV data exist for props) and in-game rules.  Run once.
--dry runs on DEV in-sample (props: nothing)."""
import glob, os, sys
import numpy as np, pandas as pd
import common as C, sim as S, runner as RN
R = C.R; OUT = '/home/user/nba/results/predict'; DRY = '--dry' in sys.argv
LOCK = f'{OUT}/.final_ideas_done'
if not DRY and os.path.exists(LOCK): sys.exit('already run')
PERIODS = ['DEV'] if DRY else ['VAL', 'TEST']
res = []; skill = []; trades_all = []


def ixf(grp):
    return S.TradeIndex(C.load_trades(grp))


# ---------------- props
if os.path.exists(f'{R}/panel_props.parquet'):
    P = pd.read_parquet(f'{R}/panel_props.parquet'); P = P[P.price.between(0.05, 0.95) & P.q_model.notna() & (P.n_hist >= 10)]
    P = P.assign(q_prior=P.price + 0.5 * (P.q_model - P.price))
    ix = ixf('props')
    for per in PERIODS:
        for dec in ['T2h', 'T30m']:
            a = P[(P.period == per) & (P.dec == dec)]
            if len(a) < 30: continue
            y = a.yes_final.values
            for src in ['q_model', 'q_prior']:
                lm = C.ll(a.price.values, y); lq = C.ll(a[src].values, y); m, lo, hi, pz = C.boot_diff(lm - lq, a.event_slug.values)
                skill.append(dict(period=per, kind='props', dec=dec, src=src, n=len(a), games=a.event_slug.nunique(), ll_mkt=lm.mean(), ll_src=lq.mean(), gain=m, lo=lo, hi=hi, p_le0=pz,
                                  bias_mkt=(y - a.price.values).mean()))
            for mode in ['taker', 'maker']:
                tt = RN.simulate(a, ix, 'q_prior', mode); res.append(dict(period=per, kind='props', dec=dec, mode=mode, **RN.summarize(tt, 'strategy')))
                for nm in ['randside', 'fav']:
                    tn = RN.simulate(a, ix, 'q_prior', mode, null=nm)
                    if len(tn): tn['strategy'] = f'null_{nm}'; tn['period'] = per; tn['kind'] = 'props'; trades_all.append(tn)
                if len(tt): tt['strategy'] = 'props_prior'; tt['period'] = per; tt['kind'] = 'props'; tt['dec'] = dec; trades_all.append(tt)
# ---------------- in-game
E_ = pd.read_parquet(f'{R}/ingame_events.parquet'); E_ = E_[(E_.kind == 'run') & (E_.per <= 3) & E_.p_home.between(0.2, 0.8)]
mk = pd.read_parquet(f'{R}/markets_ml.parquet'); mk = mk[mk.mtype == 'moneyline'].set_index('market_id')
ixm = ixf('moneyline')
E_ = E_.assign(price=1 - E_.p_home, yes_final=1 - E_.home_win, game_start_ts=E_.start, mtype='ml_ingame', dec='ing', market_id=E_.mid, game_date=E_.game_date)
E_['D'] = E_.D + mk.seconds_delay.reindex(E_.mid).fillna(0).values.astype(int)
E_['q_model_yes'] = 1 - E_.q_home
sg = np.sign(E_.run.values)    # run>0 = home scoring run
E_['q_mom'] = np.clip(E_.price + np.where(sg > 0, -0.03, 0.03), 0.01, 0.99)    # follow the run: back the scoring team (home run -> NO side = home)
for per in PERIODS:
    a = E_[E_.period_lbl == per]
    if len(a) == 0: continue
    y = a.yes_final.values
    for src, col in [('q_wp_model', 'q_model_yes')]:
        lm = C.ll(a.price.values, y); lq = C.ll(a[col].values, y); m, lo, hi, pz = C.boot_diff(lm - lq, a.event_slug.values)
        skill.append(dict(period=per, kind='ingame', dec='run', src=src, n=len(a), games=a.event_slug.nunique(), ll_mkt=lm.mean(), ll_src=lq.mean(), gain=m, lo=lo, hi=hi, p_le0=pz,
                          bias_mkt=(y - a.price.values).mean()))
    mom = ((a.home_win.values - a.p_home.values) * sg[E_.period_lbl.values == per])    # signed momentum residual (follow-the-run edge per share, gross)
    m, lo, hi, pz = C.boot_diff(mom, a.event_slug.values)
    skill.append(dict(period=per, kind='ingame', dec='run', src='momentum_gross_edge', n=len(a), games=a.event_slug.nunique(), ll_mkt=np.nan, ll_src=np.nan, gain=m, lo=lo, hi=hi, p_le0=pz, bias_mkt=np.nan))
    for name, col in [('ingame_wp', 'q_model_yes'), ('ingame_momentum', 'q_mom')]:
        for mode in ['taker']:
            tt = RN.simulate(a, ixm, col, mode); res.append(dict(period=per, kind=name, dec='run', mode=mode, **RN.summarize(tt, 'strategy')))
            for nm in ['randside', 'fav']:
                tn = RN.simulate(a, ixm, col, mode, null=nm)
                if len(tn): tn['strategy'] = f'null_{nm}'; tn['period'] = per; tn['kind'] = name; trades_all.append(tn)
            if len(tt): tt['strategy'] = name; tt['period'] = per; tt['kind'] = name; tt['dec'] = 'run'; trades_all.append(tt)
sk = pd.DataFrame(skill); sm = pd.DataFrame(res)
if DRY: print(sk.round(4).to_string()); print(sm.round(4).to_string())
else:
    sk.to_csv(f'{OUT}/forecast_skill_ideas.csv', index=False); sm.to_csv(f'{OUT}/trading_summary_ideas.csv', index=False)
    if trades_all: pd.concat(trades_all).to_csv(f'{OUT}/trades_ideas.csv.gz', index=False)
    open(LOCK, 'w').write('done')
