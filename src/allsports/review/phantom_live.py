import gzip, json, glob, collections, pandas as pd, numpy as np
seq = collections.defaultdict(list); teams = {}
for f in sorted(glob.glob('/home/user/nbadata/live/sports/*.gz')):
    for l in gzip.open(f, 'rt'):
        try: t, js = l.rstrip('\n').split('\t', 1); d = json.loads(js)
        except Exception: continue
        if d.get('leagueAbbreviation') != 'nba' or not d.get('score'): continue
        try: h, a = map(int, d['score'].split('-'))
        except Exception: continue
        seq[d['gameId']].append((int(t), h, a)); teams[d['gameId']] = (d['homeTeam'].lower(), d['awayTeam'].lower())
W = []  # phantom windows: score shown then corrected down
for g, s in seq.items():
    s.sort(); last = None; start = None
    for t, h, a in s:
        if last and (h, a) != last[1:]:
            if h < last[1] or a < last[2]: W.append((teams[g], start, t, last[1] + last[2], h + a))
            start = t
        elif last is None: start = t
        last = (t, h, a)
S = pd.read_csv('/home/user/nbadata/live/sports_trigger_signals.csv', usecols=['cfg','game','mtype','line','side','T','p','limit','ask0','win','desc'])
S = S[S.mtype.isin(['total','1h_total'])]
hits = []
for (hm, aw), t0, t1, tot_ph, tot_ok in W:
    m = S[S.game.str.contains(hm) & S.game.str.contains(aw) & (S['T'] >= t0) & (S['T'] < t1)]
    for _, r in m.iterrows():
        hits.append(dict(game=r.game, cfg=r.cfg, mtype=r.mtype, line=r.line, side=r.side, p=r.p, limit=r.limit, ask0=r.ask0, win=r.win,
                         shown=tot_ph, corrected=tot_ok, crosses=(r.line == r.line) and (tot_ok <= r.line < tot_ph)))
H = pd.DataFrame(hits)
print('phantom windows', len(W), 'total-market signals during them', len(H))
if len(H):
    print(H.groupby('cfg').agg(n=('win','size'), fillable=('ask0', lambda x: (x.notna()).sum())).to_string())
    f = H[H.ask0.notna() & (H.ask0 <= H.limit)]
    print('fillable during phantom windows:', len(f)); print(f.to_string()[:3000])
    c = H[H.crosses]; print('signals where the phantom points crossed the line:', len(c)); print(c.head(20).to_string())
