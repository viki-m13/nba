#!/usr/bin/env python3
"""Fill simulation. usage: sim.py <d> <shift> -> D/sim_d<d>_s<shift>.parquet  (all configs, all leagues with fills)"""
import sys, os, json, math, collections, datetime as dt
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from load import *; from signals import *
T_FEE1 = dt.datetime(2026, 3, 30, tzinfo=dt.UTC).timestamp(); T_FEE2 = dt.datetime(2026, 7, 10, tzinfo=dt.UTC).timestamp()
SLIP, CAP, PFAIR_LOCK, USD, TTL = 0.005, 0.98, 0.995, 50.0, 20
EDGES = [0.01, 0.02, 0.03]; MULTS = [1.0, 1.5]; PMIN = 0.99
def fee_rate(mk, kick):
    fs = jl(mk['feeSchedule']) if mk.get('feeSchedule') else None
    r = float(fs['rate']) if (mk.get('feesEnabled') and fs) else 0.0
    if kick >= T_FEE1: r = max(r, 0.03)
    if kick >= T_FEE2: r = max(r, 0.05)
    return r
def load_fills(lg):
    f = f'{D}/fills/{lg}.jsonl'; out = {}
    if not os.path.exists(f): return out, set()
    done = set(open(f'{D}/fills/{lg}.done').read().split())
    for ff in (f, f.replace('.jsonl', '_ph.jsonl')):
        if not os.path.exists(ff): continue
        if ff != f: done |= set(open(ff.replace('.jsonl', '.done')).read().split())
        for l in open(ff):
            c, rows = json.loads(l)
            if not rows: continue
            a = np.array(rows, dtype=float); a = a[np.argsort(a[:, 0], kind='stable')]
            out[c] = dict(ts=a[:, 0], size=a[:, 1], price=a[:, 2], buy=a[:, 3] > 0.5, idx=a[:, 4].astype(int))
    return out, done
def eff(tr, side):
    m = (tr['buy'] & (tr['idx'] == side)) | (~tr['buy'] & (tr['idx'] == 1 - side))
    px = np.where(tr['buy'], tr['price'], 1 - tr['price'])
    return m, px
def find_fill(tr, E, side, s, limit):
    i0 = np.searchsorted(tr['ts'], s + 1, 'left'); i1 = np.searchsorted(tr['ts'], s + TTL, 'right')
    if i1 <= i0: return None
    m, px = E[side]
    ok = np.nonzero(m[i0:i1] & (px[i0:i1] > 0.02) & (px[i0:i1] <= limit + 1e-9))[0]
    if len(ok) == 0: return None
    i = i0 + ok[0]
    return tr['ts'][i], px[i], tr['size'][i]
def stratum(g, mk, kind, side):
    ty = mk['sportsMarketType']
    kind = kind.replace('lock_ph', 'lock')
    if ty == 'moneyline': return 'ml_near'
    if ty == 'spreads': return 'spread_near'
    if ty == 'both_teams_to_score': return 'btts_lock'
    if ty == 'first_half_totals': return '1h_over_lock' if side == 0 else '1h_under_lock'
    return 'over_lock' if kind == 'lock' else 'under_near'
def run(d, shift, leagues):
    games = load(list(SOCCER) + [l for l in leagues if l not in SOCCER])
    for g in games:
        if g['league'] in SOCCER: soccer_pre(g)
    M = Models(); M.fit(games)
    rows = []
    for lg in leagues:
        fl, done = load_fills(lg)
        for g in [x for x in games if x['league'] == lg]:
            for mk in g['markets']:
                if mk['sportsMarketType'] not in ('totals', 'first_half_totals', 'both_teams_to_score', 'moneyline', 'spreads') or (mk['volumeNum'] or 0) < 3000: continue
                if mk['conditionId'] not in done: continue
                tr = fl.get(mk['conditionId']); w = winner(mk)
                if tr is None or w is None: continue
                E = {0: eff(tr, 0), 1: eff(tr, 1)}
                tick = float(mk.get('orderPriceMinTickSize') or 0.01); fr = fee_rate(mk, g['kick']); ct = ts(mk['closedTime'])
                for mult in MULTS:
                    sigs = gen(M, g, mk, dict(pmin=PMIN, mult=mult), d)
                    if os.environ.get('PHANTOM') and lg in SOCCER: sigs = sorted(sigs + phantom_sigs(g, mk, d))
                    if not sigs: continue
                    for edge in EDGES:
                        for (s, side, p, kind) in sigs:
                            s2 = s + shift; pf = min(p, PFAIR_LOCK)
                            lim = math.floor(min(pf - edge, CAP) / tick + 1e-9) * tick
                            if lim <= 0.02: continue
                            f = find_fill(tr, E, side, s2, lim)
                            if f is None: continue
                            t_f, px, sz = f
                            sh = min(USD / px, 0.5 * sz)
                            if sh < 5 or sh * px < 1.0: continue
                            cost = min(px + SLIP, 0.999); fee = fr * cost * (1 - cost)
                            rows.append(dict(league=lg, sport=sport_of(lg), game=g['key'], split=g['split'], cond=mk['conditionId'], mtype=mk['sportsMarketType'],
                                             stratum=stratum(g, mk, kind, side), kind=kind, side=side, p=p, mult=mult, edge=edge, t_sig=s2, t_fill=t_f, px=px, cost=cost,
                                             fee=fee, shares=sh, avail=0.5 * sz, win=int(w == side), pnl_sh=(1.0 if w == side else 0.0) - cost - fee,
                                             hold_min=(ct - t_f) / 60.0, kick=g['kick'], line=mk.get('line'), rate=fr))
                            break
        print(lg, len(rows), flush=True)
    return pd.DataFrame(rows)
if __name__ == '__main__':
    d = float(sys.argv[1]); shift = float(sys.argv[2]); lgs = sys.argv[3:] or [os.path.basename(f)[:-6] for f in sorted(glob.glob(f'{D}/fills/*.jsonl'))]
    df = run(d, shift, lgs); df.to_parquet(f'{D}/sim_d{int(d)}_s{int(shift)}' + os.environ.get('SIMTAG', '') + '.parquet'); print(len(df))
