import gzip, json, glob, collections
# Polymarket sports feed: per game, sequence of total scores as received; count decreases (corrections)
seq = collections.defaultdict(list)
for f in sorted(glob.glob('/home/user/nbadata/live/sports/*.gz')):
    for l in gzip.open(f, 'rt'):
        try: t, js = l.rstrip('\n').split('\t', 1); d = json.loads(js)
        except Exception: continue
        if d.get('leagueAbbreviation') != 'nba' or not d.get('score'): continue
        try: h, a = map(int, d['score'].split('-'))
        except Exception: continue
        seq[d['gameId']].append((int(t), h, a))
dec = []; nupd = 0
for g, s in seq.items():
    s.sort(); last = None
    for t, h, a in s:
        if last and (h, a) != last[1:]:
            nupd += 1
            if h < last[1] or a < last[2]: dec.append((g, last[1:], (h, a), (t - last[0]) / 1000))
        last = (t, h, a)
print('PM sports feed: games', len(seq), 'score changes', nupd, 'downward corrections', len(dec)); [print('  ', x) for x in dec[:15]]
# ESPN live play-by-play (non-backfill): per game, total score over received order
es = collections.defaultdict(list)
for f in sorted(glob.glob('/home/user/nbadata/live/espn/*.gz')):
    for l in gzip.open(f, 'rt'):
        try: d = json.loads(l)
        except Exception: continue
        if d.get('backfill') or d.get('hs') is None: continue
        es[d['game']].append((d['recv'], d.get('seq', 0), d['hs'], d['as_']))
dec2 = []; n2 = 0
for g, s in es.items():
    s.sort(); last = None
    for r, q, h, a in s:
        if last and (h, a) != last[2:]:
            n2 += 1
            if h < last[2] or a < last[3]: dec2.append((g, last[2:], (h, a)))
        last = (r, q, h, a)
print('ESPN live feed: games', len(es), 'score changes', n2, 'downward', len(dec2)); [print('  ', x) for x in dec2[:15]]
