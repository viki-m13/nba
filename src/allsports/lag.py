"""Market reaction lag after the ESPN wallclock of a locking event: first taker print (lock side effective price >= thr) minus wallclock."""
import sys, numpy as np
sys.path.insert(0, '.'); from sim import *
def lag_stats(lgs, thr=0.9):
    games = load(lgs)
    for g in games:
        if g['league'] in SOCCER: soccer_pre(g)
    M = Models(); M.fit(games); out = []
    for lg in lgs:
        fl, done = load_fills(lg)
        for g in [x for x in games if x['league'] == lg]:
            for mk in g['markets']:
                if mk['sportsMarketType'] not in ('totals', 'both_teams_to_score') or mk['conditionId'] not in fl: continue
                s = gen(M, g, mk, dict(pmin=0.99, mult=1.0), 0)
                if not s or s[0][3] != 'lock': continue
                w0 = s[0][0] - float(mk.get('secondsDelay') or 0); tr = fl[mk['conditionId']]; m, px = eff(tr, s[0][1])
                post = [i for i in range(len(tr['ts'])) if m[i] and tr['ts'][i] >= w0 + 10]
                if not post: continue
                if px[post[0]] >= thr: out.append(10.0)            # already repriced when our data starts (censored at 10 s)
                else:
                    hi = [i for i in post if px[i] >= thr]
                    out.append(tr['ts'][hi[0]] - w0 if hi else 999.0)
    a = np.array(out); return len(a), (a <= 10).mean(), np.percentile(a, [10, 25, 50, 75, 90, 99])
if __name__ == '__main__':
    print(lag_stats(sys.argv[1:]))
