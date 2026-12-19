#!/usr/bin/env python3
"""Group Polymarket events into games and collect their markets of interest. -> /home/user/nbadata/allsports/games.json"""
import json, re, glob, os, collections, sys
sys.path.insert(0, os.path.dirname(__file__)); from common import *
KEEP = {'totals', 'first_half_totals', 'both_teams_to_score', 'moneyline', 'spreads', 'soccer_team_totals', 'team_totals', 'first_half_spreads', 'soccer_first_half_team_totals', 'baseball_team_first_five_total'}
pat = re.compile(r'^([a-z0-9]+)-([a-z0-9]+)-([a-z0-9]+)-(\d{4}-\d{2}-\d{2})')
out = []
for f in sorted(glob.glob(f'{RAW}/*.jsonl')):
    lg = os.path.basename(f)[:-6]
    if lg not in SOCCER and lg not in OTHER: continue
    G = collections.OrderedDict()
    for l in open(f):
        e = json.loads(l); m = pat.match(e['slug'])
        if not m: continue
        k = '-'.join(m.groups()); g = G.setdefault(k, dict(league=lg, key=k, teams=None, score=None, ended=None, markets=[]))
        if e['teams'] and e['slug'] == k: g['teams'] = e['teams']; g['score'] = e['score']; g['ended'] = e['ended']
        for mk in e['markets']:
            q = mk.get('question') or ''
            if mk['sportsMarketType'] is None and lg in SOCCER and q.startswith('Will ') and (' win on ' in q or 'end in a draw' in q): mk['sportsMarketType'] = 'moneyline'
            if mk['sportsMarketType'] in KEEP and mk['closedTime']: g['markets'].append(mk)
    n = 0
    for g in G.values():
        if g['teams'] and g['markets']:
            g['kick'] = min(ts(m['gameStartTime']) for m in g['markets'] if m['gameStartTime']) if any(m['gameStartTime'] for m in g['markets']) else None
            if g['kick']: out.append(g); n += 1
    print(lg, len(G), n, flush=True)
json.dump(out, open(f'{D}/games.json', 'w'))
print(len(out), 'games', sum(len(g['markets']) for g in out), 'markets')
