#!/usr/bin/env python3
"""FINAL RUN (frozen).  usage: final_run.py [--dry]   (--dry = DEV in-sample smoke test only, writes nothing to results/)
VAL uses stacks fit on DEV; TEST uses stacks fit on DEV+VAL (all strictly earlier).  Run once; refuses to run twice."""
import glob, json, os, sys
import numpy as np, pandas as pd
from scipy.stats import norm
import common as C, stack as ST, sim as S, runner as RN, props_model as PM
R = C.R; OUT = '/home/user/nba/results/predict'; DRY = '--dry' in sys.argv
LOCK = f'{OUT}/.final_run_done'
if not DRY and os.path.exists(LOCK): sys.exit('final run already executed (run-once rule)')
PERIODS = ['DEV'] if DRY else ['VAL', 'TEST']
GATE = json.load(open('/home/user/nba/src/predict/gate.json'))
DECS = ['T24h', 'T2h', 'T30m']


def load_ix(grp):
    tr = C.load_trades(grp) if grp != 'total' else pd.read_parquet('/home/user/nbadata/totals/fills.parquet')
    return S.TradeIndex(tr)


def panel(kind):
    p = pd.read_parquet(f'{R}/panel_{kind}.parquet'); return p[p.price.between(0.05, 0.95) & (p.mtype != 'first_half_moneyline')]


def stack_for(kind, dec, per, P):
    g = GATE.get(kind, {}).get(dec)
    if not g: g = dict(variant='S1', C=0.5, ungated=True)    # report-only: DEV-gate failed -> model stack S1 shown for information, excluded from pass bar
    train = P[(P.dec == dec) & (P.period.isin(['DEV'] if per in ('VAL', 'DEV') else ['DEV', 'VAL']))]
    return ST.fit_offset(train, g['variant'], g['C'])


rows_sum = []; trades_all = []; skill = []
for per in PERIODS:
    for kind in ['moneyline', 'spreads', 'total']:
        P = panel(kind); ix = load_ix(kind if kind != 'total' else 'total')
        # ---- forecast skill (all kinds, all decs, every available probability source)
        for dec in DECS:
            a = P[(P.period == per) & (P.dec == dec)]
            if len(a) == 0: continue
            mdl = stack_for(kind, dec, per, P)
            a = a.assign(q_stack=ST.predict(mdl, a) if mdl else np.nan)
            for src in ['q_model', 'q_dk', 'q_ladder', 'q_stack']:
                d = a[a[src].notna()]
                if len(d) < 30: continue
                y = d.yes_final.values; lm = C.ll(d.price.values, y); lq = C.ll(d[src].values, y)
                m, lo, hi, pz = C.boot_diff(lm - lq, d.event_slug.values)
                skill.append(dict(period=per, kind=kind, dec=dec, src=src, n=len(d), games=d.event_slug.nunique(), ll_mkt=lm.mean(), ll_src=lq.mean(), gain=m, lo=lo, hi=hi, p_le0=pz,
                                  bias_mkt=(y - d.price.values).mean()))
            # ---- trading only for DEV-gated (kind, dec)
            if not mdl: continue
            gated = not GATE.get(kind, {}).get(dec) is None
            gv = GATE.get(kind, {}).get(dec, {}).get('variant', 'S1'); tag = '' if gated else '_UNGATED'
            for mode in ['taker', 'maker']:
                variants = {'strategy': 'q_stack'}
                tt = RN.simulate(a, ix, 'q_stack', mode)
                for name, null in [('randside', 'randside'), ('fav', 'fav')]:
                    tn = RN.simulate(a, ix, 'q_stack', mode, null=null)
                    if len(tn): tn['strategy'] = f'null_{name}'; tn['period'] = per; tn['kind'] = kind; trades_all.append(tn)
                # market-price null: q = price (S0 with w=0)
                tm = RN.simulate(a.assign(q_mkt=a.price), ix, 'q_mkt', mode)
                if len(tm): tm['strategy'] = 'null_marketprice'; tm['period'] = per; tm['kind'] = kind; trades_all.append(tm)
                # shuffled features within date
                sh = a.copy()
                for c in ['q_model', 'q_dk', 'q_ladder']:
                    if c in sh: sh[c] = sh.groupby('game_date')[c].transform(lambda s: s.sample(frac=1, random_state=0).values)
                ts_ = RN.simulate(sh.assign(q_sh=ST.predict(mdl, sh)), ix, 'q_sh', mode)
                if len(ts_): ts_['strategy'] = 'null_shuffled'; ts_['period'] = per; ts_['kind'] = kind; trades_all.append(ts_)
                if len(tt): tt['strategy'] = f'{kind}_{gv}{tag}'; tt['period'] = per; tt['kind'] = kind; trades_all.append(tt)
                rows_sum.append(dict(period=per, kind=kind, dec=dec, mode=mode, gated=gated, variant=gv, **RN.summarize(tt, 'strategy')))
os.makedirs(OUT, exist_ok=True)
sk = pd.DataFrame(skill); sm = pd.DataFrame(rows_sum)
if not DRY:
    sk.to_csv(f'{OUT}/forecast_skill.csv', index=False); sm.to_csv(f'{OUT}/trading_summary_core.csv', index=False)
    pd.concat(trades_all).to_csv(f'{OUT}/trades_core.csv.gz', index=False) if trades_all else None
    open(LOCK, 'w').write('done')
else:
    print(sk.round(4).to_string()); print(sm.round(4).to_string())
