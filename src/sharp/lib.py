import json, csv, collections, datetime as dt, numpy as np, pandas as pd, os
from zoneinfo import ZoneInfo
UK = ZoneInfo('Europe/London'); B = '/home/user/sharp'
MAP = dict(epl='E0', elc='E1', bun='D1', lal='SP1', sea='I1', fl1='F1', ere='N1', por='P1', tur='T1'); NEW = dict(arg='ARG', bra='BRA', mex='MEX', mls='USA')
G = json.load(open('/home/user/nbadata/allsports/games.json'))
def f(x):
    try: v = float(x); return v if v > 1 else np.nan
    except Exception: return np.nan
def odds(lg):
    R = []
    fs = [f'{B}/fd/{s}_{MAP[lg]}.csv' for s in ('2526', '2627')] if lg in MAP else [f'{B}/fd/new_{NEW[lg]}.csv']
    for fn in fs:
        for r in csv.DictReader(open(fn, encoding='utf-8-sig')):
            if not r.get('Date') or not r.get('Time'): continue
            d = dt.datetime.strptime(r['Date'] + ' ' + r['Time'], '%d/%m/%Y %H:%M').replace(tzinfo=UK)
            if d.year < 2025: continue
            o = dict(ko=d.timestamp(), home=r.get('HomeTeam') or r['Home'], away=r.get('AwayTeam') or r['Away'], hg=r.get('FTHG') or r.get('HG'), ag=r.get('FTAG') or r.get('AG'))
            for tag, c in (('pre', ''), ('close', 'C')):
                for src in ('BFE', 'Avg'):
                    v = [f(r.get(src + c + k)) for k in 'HDA']; w = [f(r.get(src + c + k)) for k in ('>2.5', '<2.5')]
                    if tag + '_ml' not in o and not np.isnan(v).any(): q = 1 / np.array(v); o[tag + '_ml'] = q / q.sum(); o[tag + '_src'] = src; o[tag + '_or'] = q.sum()
                    if tag + '_ou' not in o and not np.isnan(w).any(): q = 1 / np.array(w); o[tag + '_ou'] = q / q.sum(); o[tag + '_our'] = q.sum()
            if lg in NEW: [o.pop(k, None) for k in ('pre_ml', 'pre_ou')]
            R.append(o)
    return R
def match(lg):
    """pair Polymarket games with odds rows: team names mapped by co-occurrence of kickoff times, then checked on kickoff and final score"""
    O = odds(lg); P = [g for g in G if g['league'] == lg]; co = collections.defaultdict(collections.Counter)
    P = [g for g in P if {t.get('ordering') for t in g['teams']} >= {'home', 'away'}]
    for g in P:
        h = next(t['name'] for t in g['teams'] if t['ordering'] == 'home'); a = next(t['name'] for t in g['teams'] if t['ordering'] == 'away'); g['h'], g['a'] = h, a
        for o in O:
            if abs(o['ko'] - g['kick']) <= 5400: co[h][o['home']] += 1; co[a][o['away']] += 1
    m = {k: v.most_common(1)[0][0] for k, v in co.items()}; out = []; bad = 0
    for g in P:
        c = [o for o in O if o['home'] == m.get(g['h']) and o['away'] == m.get(g['a']) and abs(o['ko'] - g['kick']) < 3 * 86400]
        if c: g['o'] = c[0]; out.append(g)
    return out, m, len(P)
if __name__ == '__main__':
    for lg in list(MAP) + list(NEW):
        o, m, n = match(lg); sc = [(g['score'], f"{g['o']['hg']}-{g['o']['ag']}") for g in o if g.get('score') and g['o']['hg']]
        print(lg, 'PM', n, 'matched', len(o), 'score agree', sum(a == b for a, b in sc), '/', len(sc), 'dup map', len(m) - len(set(m.values())), 'pre', sum('pre_ml' in g['o'] for g in o), 'close', sum('close_ml' in g['o'] for g in o), 'BFE', sum(g['o'].get('close_src') == 'BFE' for g in o), 'kick diff>1h', sum(abs(g['o']['ko'] - g['kick']) > 3600 for g in o))
