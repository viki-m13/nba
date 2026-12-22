"""usage: sim.py DEV|TEST  -> /home/user/sharp/<P>_trades.parquet + forecast table. See results/sharp/SPEC.md"""
import sys, json, os, numpy as np, pandas as pd, datetime as dt
from lib import *
T1 = dt.datetime(2026, 2, 18, tzinfo=dt.UTC).timestamp(); T2 = dt.datetime(2026, 7, 10, tzinfo=dt.UTC).timestamp(); SPLIT = dt.datetime(2026, 7, 1, tzinfo=dt.UTC).timestamp()
def rate(m, k):
    fs = m.get('feeSchedule'); fs = json.loads(fs) if isinstance(fs, str) else fs
    r = float(fs['rate']) if m.get('feesEnabled') and fs else 0.0
    return max(r, 0.05 if k >= T2 else 0.03 if k >= T1 else 0.0)
def pre_start(ko):
    d = dt.datetime.fromtimestamp(ko, UK); wd = d.weekday()          # Mon0..Sun6 ; Fri-Mon -> Friday ; Tue-Thu -> Tuesday
    back = {4: 0, 5: 1, 6: 2, 0: 3, 1: 0, 2: 1, 3: 2}[wd]
    return (d - dt.timedelta(days=back)).replace(hour=18, minute=0, second=0).timestamp()
def build(P, shuffle=False, lgs=None):
    """one row per usable real print x side, with the exchange fair value for that side"""
    rows = []; fc = []; rng = np.random.default_rng(7)
    for lg in lgs or list(MAP) + list(NEW):
        fn = f'{B}/tr/{lg}.jsonl'
        if not os.path.exists(fn): continue
        T = {}
        for l in open(fn):
            c, r = json.loads(l)
            if r: T[c] = np.array(r, float)
        ga, _, _ = match(lg); ga = [g for g in ga if (g['kick'] < SPLIT) == (P == 'DEV')]
        if shuffle: per = rng.permutation(len(ga))
        for gi, g in enumerate(ga):
            o = ga[per[gi]]['o'] if shuffle else g['o']; ko = min(g['kick'], g['o']['ko'])
            for m in g['markets']:
                a = T.get(m['conditionId'])
                if a is None: continue
                ty = m['sportsMarketType']; pay = [float(x) for x in json.loads(m['outcomePrices'])]
                if max(pay) < 0.99: continue
                if ty == 'moneyline':
                    gt = m.get('groupItemTitle') or ''
                    leg = 1 if 'draw' in m['question'].lower() or gt.startswith('Draw') else 0 if gt == g['h'] or g['h'] in m['question'] else 2 if gt == g['a'] or g['a'] in m['question'] else None
                    if leg is None: continue
                elif ty == 'totals': leg = 0
                else: continue
                fr = rate(m, g['kick'])
                for w in ('pre', 'close'):
                    q = o.get(w + ('_ml' if ty == 'moneyline' else '_ou'))
                    if q is None or not 0.97 <= float(o[w + ('_or' if ty == 'moneyline' else '_our')]) <= 1.05: continue   # no real exchange market
                    F = q[leg]; s, e = (pre_start(ko), min(pre_start(ko) + 6 * 3600, ko - 300)) if w == 'pre' else (ko - 1800, ko - 60)
                    x = a[(a[:, 0] >= s) & (a[:, 0] <= e)]
                    if len(x):
                        z = x[np.argmax(x[:, 0])]; pl = z[2] if z[4] == 0 else 1 - z[2]; fc.append((lg, g['key'], w, ty, leg, F, pl, pay[0]))
                    for t, sz, p, buy, ix in x:
                        # side bought by the taker (Yes=0/No=1) & its price; the maker gets the opposite side at 1-price
                        sd = int(ix) if buy else 1 - int(ix); pp = p if buy else 1 - p
                        rows.append((lg, g['key'], ko, w, ty, leg, m['conditionId'], t, sz, sd, pp, F if sd == 0 else 1 - F, pay[sd], fr))
    D = pd.DataFrame(rows, columns='lg game ko w ty leg cond t sz sd pp fair pay fr'.split()); return D, pd.DataFrame(fc, columns='lg game w ty leg F pm y'.split())
def run(D, mode, E, cap, extra=0.0, opp=False):
    if mode == 'taker':
        c = D.pp + 0.005; fee = D.fr * D.pp * (1 - D.pp); X = D[(D.fair - c - fee >= E - 1e-9) & (D.pp > 0.02) & (D.pp < 0.98)].copy(); X['cost'] = X.pp + 0.005 + X.fr * X.pp * (1 - X.pp) + extra; X['side'] = X.sd; X['win'] = X.pay
    else:                                                   # we are the maker: we get the side opposite to the taker at 1-pp if our bid beat it (trade-through)
        mf = 1 - D.fair; bid = np.floor((mf - E) * 100 + 1e-9) / 100; got = 1 - D.pp
        X = D[(got < bid - 1e-9) & (bid > 0.02) & (bid < 0.98)].copy(); X['cost'] = bid[X.index] + extra; X['side'] = 1 - X.sd; X['win'] = 1 - X.pay; X['fair'] = 1 - X.fair
    X['q'] = 0.5 * X.sz; X = X[(X.q >= 5) & (X.q * X.cost >= 1)].sort_values('t'); X['usd'] = X.q * X.cost
    cu = X.groupby(['cond', 'w', 'side']).usd.cumsum(); left = cap - (cu - X.usd); X['q'] = np.minimum(X.usd, left.clip(lower=0)) / X.cost; X = X[X.q > 0]
    X['win'] = np.where(opp, 1 - X.win, X.win); X['cost'] = np.where(opp, 1 - X.cost + 0.01, X.cost); X['pnl'] = X.q * (X.win - X.cost); X['usd'] = X.q * X.cost; return X
def stat(X, days):
    if not len(X): return dict(n=0)
    g = X.groupby('game').pnl.sum(); return dict(n=len(X), games=len(g), c_sh=100 * X.pnl.sum() / X.q.sum(), roi=100 * X.pnl.sum() / X.usd.sum(), t=g.sum() / np.sqrt((g ** 2).sum()), pnl=X.pnl.sum(), usd=X.usd.sum(), perday=X.pnl.sum() / days, px=X.cost.mean(), edge=100 * (X.q * (X.fair - X.cost)).sum() / X.q.sum())
def table(D, cap=250, **k):
    R = []
    for w in ('pre', 'close'):
        for ty in ('moneyline', 'totals'):
            d = D[(D.w == w) & (D.ty == ty)].reset_index(drop=True); days = max(1, len({int(x // 86400) for x in d.ko}))
            for mode in ('taker', 'maker'):
                for E in (0.01, 0.02, 0.03, 0.05): R.append(dict(w=w, ty=ty, mode=mode, E=E, **stat(run(d, mode, E, cap, **k), days)))
    return pd.DataFrame(R)
def forecast(F):
    ll = lambda p, y: -(y * np.log(np.clip(p, .005, .995)) + (1 - y) * np.log(np.clip(1 - p, .005, .995)))
    for (w, ty), x in F.groupby(['w', 'ty']):
        d = (ll(x.pm, x.y) - ll(x.F, x.y)); g = d.groupby(x.game).sum(); b = np.polyfit(x.F - x.pm, x.y - x.pm, 1)[0]
        print(f'forecast {w:5s} {ty:9s} n={len(x)} PM-LL minus exchange-LL={1000*d.mean():.2f}e-3 t={g.mean()/g.std()*len(g)**.5:.2f} | mean|gap|={100*(x.F-x.pm).abs().mean():.2f}c | share of gap that is real (slope)={b:.2f}')
if __name__ == '__main__':
    SH = '--shuffle' in sys.argv; OP = '--opp' in sys.argv; av = [a for a in sys.argv if a[:2] != '--']; P = av[1]; D, F = build(P, shuffle=SH, lgs=av[2:] or None); 
    if not (SH or OP): D.to_parquet(f'{B}/{P}_prints.parquet'); F.to_parquet(f'{B}/{P}_fc.parquet')
    print(P, D.game.nunique(), 'games', len(D), 'prints', D.lg.unique()); forecast(F); print(table(D, opp=OP).round(2).to_string())
