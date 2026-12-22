"""Pre-game taker trades (Polymarket data-api v2) for soccer moneyline (H/D/A) + total 2.5 markets. Resumable. usage: fetch_pre.py lg [lg...]"""
import sys, json, os, time, threading, requests
from concurrent.futures import ThreadPoolExecutor
G = json.load(open('/home/user/nbadata/allsports/games.json')); OUT = '/home/user/sharp/tr'
URL = 'https://data-api.polymarket.com/v2/trades'; H = {'User-Agent': 'research-client/1.0'}; lock = threading.Lock(); nxt = [0.0]; S = threading.local()
def get(p):
    if not hasattr(S, 's'): S.s = requests.Session()
    for a in range(9):
        with lock: t = max(time.time(), nxt[0]); nxt[0] = t + 0.1
        time.sleep(max(0, t - time.time()))
        try: r = S.s.get(URL, params=p, headers=H, timeout=60)
        except Exception: time.sleep(min(60, 2 ** a)); continue
        if r.status_code == 200: return r.json()
        time.sleep(min(90, 2 ** a * (3 if r.status_code == 429 else 1)))
    return None
def one(c):
    cond, k = c; rows = []; p = dict(condition=cond, limit=1000, taker_only='true')
    while True:
        j = get(p)
        if j is None: return cond, None
        d = j['data']; rows += [[r['timestamp'], round(r['size'], 2), r['price'], int(r['side'] == 'BUY'), r['outcome_index']] for r in d if r['timestamp'] <= k + 60]
        pg = j['pagination']
        if not d or not pg.get('has_more') or not pg.get('next_cursor') or d[-1]['timestamp'] < k - 8 * 86400: return cond, rows
        p = dict(condition=cond, limit=1000, taker_only='true', cursor=pg['next_cursor'])
for lg in sys.argv[1:]:
    f = f'{OUT}/{lg}.jsonl'; done = {json.loads(l)[0] for l in open(f)} if os.path.exists(f) else set()
    todo = [(m['conditionId'], g['kick']) for g in G if g['league'] == lg for m in g['markets'] if (m['sportsMarketType'] == 'moneyline' or (m['sportsMarketType'] == 'totals' and float(m['line'] or 0) == 2.5)) and (m['volumeNum'] or 0) >= 200 and m['conditionId'] not in done]
    print(lg, len(todo), time.strftime('%H:%M:%S'), flush=True); bad = 0
    with ThreadPoolExecutor(5) as ex, open(f, 'a') as o:
        for i, (c, r) in enumerate(ex.map(one, todo)):
            if r is None: bad += 1; continue
            o.write(json.dumps([c, r]) + '\n')
            if i % 100 == 0: o.flush()
    print(lg, 'done bad', bad, time.strftime('%H:%M:%S'), flush=True)
