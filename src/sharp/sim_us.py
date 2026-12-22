import sys; from sim import *
def build_us(P, lgs, shuffle=False, ref='close'):
    rows = []; fc = []; rng = np.random.default_rng(7)
    for lg in lgs:
        T = {}
        for l in open(f'{B}/tr/{lg}.jsonl'):
            try: c, r = json.loads(l)
            except Exception: continue
            if r: T[c] = np.array(r, float)
        O = {}
        for l in open(f'{B}/odds_{lg}.jsonl'):
            try: k, e, it = json.loads(l)
            except Exception: continue
            it = [i for i in it if 'Live' not in i['prov'] and i.get(f'h_{ref}_moneyLine') and i.get(f'a_{ref}_moneyLine')]
            if it:
                try: h, a = 1 / float(it[0][f'h_{ref}_moneyLine']), 1 / float(it[0][f'a_{ref}_moneyLine'])
                except ValueError: continue
                if 1.0 <= h + a < 1.2: O[k] = h / (h + a)
        ga = [g for g in G if g['league'] == lg and g['key'] in O and (g['kick'] < SPLIT) == (P == 'DEV')]; per = rng.permutation(len(ga))
        for gi, g in enumerate(ga):
            FH = O[ga[per[gi]]['key']] if shuffle else O[g['key']]
            for m in g['markets']:
                if m['sportsMarketType'] != 'moneyline' or m['conditionId'] not in T: continue
                a = T[m['conditionId']]; pay = [float(x) for x in json.loads(m['outcomePrices'])]; oc = json.loads(m['outcomes'])
                if max(pay) < 0.99 or len(oc) != 2: continue
                hm = [t for t in g['teams'] if t.get('ordering') == 'home']
                if not hm: continue
                hn = {str(hm[0].get(k) or '').lower() for k in ('name', 'alias', 'abbreviation')}
                hi = [i for i, o in enumerate(oc) if o.lower() in hn or any(o.lower() in x and len(o) > 3 for x in hn)]
                if len(hi) != 1: continue
                F = FH if hi[0] == 0 else 1 - FH; ko = g['kick']; fr = rate(m, ko)
                x = a[(a[:, 0] >= ko - 1800) & (a[:, 0] <= ko - 60)]
                if not len(x): continue
                z = x[np.argmax(x[:, 0])]; fc.append((lg, g['key'], 'close', 'moneyline', 0, F, z[2] if z[4] == 0 else 1 - z[2], pay[0]))
                for t, sz, p, buy, ix in x:
                    sd = int(ix) if buy else 1 - int(ix); rows.append((lg, g['key'], ko, 'close', 'moneyline', 0, m['conditionId'], t, sz, sd, p if buy else 1 - p, F if sd == 0 else 1 - F, pay[sd], fr))
    return pd.DataFrame(rows, columns='lg game ko w ty leg cond t sz sd pp fair pay fr'.split()), pd.DataFrame(fc, columns='lg game w ty leg F pm y'.split())
if __name__ == '__main__':
    SH = "--shuffle" in sys.argv; av = [a for a in sys.argv if a[:2] != "--"]; P = av[1]
    for lg in av[2:]:
        D, F = build_us(P, [lg], shuffle=SH); print('==', lg, P, D.game.nunique(), 'games', len(D)); 
        if not len(D): continue
        forecast(F); F['gap'] = (F.F - F.pm).abs(); print('gap pct 50/75/90/97 (c):', (100 * F.gap.quantile([.5, .75, .9, .97])).round(2).tolist())
        t = table(D); print(t[(t.w == 'close') & (t.ty == 'moneyline')][['mode', 'E', 'n', 'games', 'c_sh', 'roi', 't', 'pnl', 'usd', 'perday', 'px', 'edge']].round(2).to_string())
