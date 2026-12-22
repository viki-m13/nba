"""usage: fetch_us.py odds|trades lg... : ESPN DraftKings open/close odds  |  Polymarket pre-game taker trades for US-sport moneylines + main spreads/totals volume>=500"""
import sys, json, os, time, threading, requests
from concurrent.futures import ThreadPoolExecutor
P = dict(cbb='basketball/leagues/mens-college-basketball', cfb='football/leagues/college-football', nhl='hockey/leagues/nhl', mlb='baseball/leagues/mlb', nfl='football/leagues/nfl')
D = '/home/user/nbadata/allsports'; O = '/home/user/sharp'; H = {'User-Agent': 'research-client/1.0'}
G = json.load(open(D + '/games.json')); mode = sys.argv[1]
def odds(a):
    k, e = a
    for t in range(5):
        try:
            r = requests.get(f'https://sports.core.api.espn.com/v2/sports/{P[lg]}/events/{e}/competitions/{e}/odds', headers=H, timeout=30)
            if r.status_code == 200:
                out = []
                for i in r.json().get('items', []):
                    s = lambda t, w, q: ((i.get(t) or {}).get(w) or {}).get(q) or {}
                    out.append(dict(prov=i['provider']['name'], ou=i.get('overUnder'), spread=i.get('spread'), **{f'{n}_{w}_{q}': s(t, w, q).get('decimal') or s(t, w, q).get('american') for n, t in (('h', 'homeTeamOdds'), ('a', 'awayTeamOdds')) for w in ('open', 'close') for q in ('moneyLine', 'spread', 'pointSpread')}))
                return k, e, out
            if r.status_code == 404: return k, e, []
        except Exception: pass
        time.sleep(2 ** t)
    return k, e, None
for lg in sys.argv[2:]:
    if mode == 'odds':
        f = f'{O}/odds_{lg}.jsonl'; done = {json.loads(l)[0] for l in open(f)} if os.path.exists(f) else set()
        mp = json.load(open(f'{D}/espn/{lg}_map.json')); todo = [(k, v['eid']) for k, v in mp.items() if k not in done]
        with ThreadPoolExecutor(6) as ex, open(f, 'a') as o:
            for r in ex.map(odds, todo):
                if r[2] is not None: o.write(json.dumps(r) + '\n')
        print(lg, 'odds done', len(todo), time.strftime('%T'), flush=True)
