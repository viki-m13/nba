#!/usr/bin/env python3
"""Fetch taker trade rows (newest first, Data API v2) for candidate markets until ts < tmin-15. -> D/fills/<lg>.jsonl one line per market: [cond, [[ts,size,price,buy(1/0),outcome_index],...]]
usage: fetch_fills.py <lg>   (resumable; 3 threads; global 0.1 s gap)"""
import sys, json, os, time, threading, requests
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(__file__)); from common import *
lg = sys.argv[1]; os.makedirs(f'{D}/fills', exist_ok=True)
URL = 'https://data-api.polymarket.com/v2/trades'; lock = threading.Lock(); nxt = [0.0]
def get(p):
    for a in range(10):
        with lock:
            t = max(time.time(), nxt[0]); nxt[0] = t + 0.1
        time.sleep(max(0, t - time.time()))
        try: r = requests.get(URL, params=p, headers=H, timeout=90)
        except Exception: time.sleep(min(60, 2 ** a)); continue
        if r.status_code == 200: return r.json()
        if r.status_code == 400 and a >= 2: return None
        time.sleep(min(120, 2 ** a * (3 if r.status_code == 429 else 1)))
    return None
cand = json.load(open(f'{D}/cand_{lg}.json'))
OF = f'{D}/fills/{lg}.jsonl'; DF = f'{D}/fills/{lg}.done'
done = set(open(DF).read().split()) if os.path.exists(DF) else set()
todo = [c for c in cand if c['cond'] not in done]; print(lg, len(todo), 'todo', flush=True)
fo = open(OF, 'a'); fd = open(DF, 'a')
def one(c):
    rows = []; p = dict(condition=c['cond'], limit=1000, taker_only='true'); ok = True
    while True:
        j = get(p)
        if j is None: ok = False; break
        d = j['data']; rows += [[r['timestamp'], round(r['size'], 2), r['price'], 1 if r['side'] == 'BUY' else 0, r['outcome_index']] for r in d if c['tmin'] - 15 <= r['timestamp'] <= c['tmax']]
        pg = j['pagination']
        if not d or d[-1]['timestamp'] < c['tmin'] - 15 or not pg.get('has_more') or not pg.get('next_cursor'): break
        p = dict(condition=c['cond'], limit=1000, taker_only='true', cursor=pg['next_cursor'])
    return c['cond'], rows, ok
n = 0
with ThreadPoolExecutor(3) as ex:
    for cond, rows, ok in ex.map(one, todo):
        n += 1
        if ok:
            fo.write(json.dumps([cond, rows]) + '\n')
            fd.write(cond + '\n')
        if n % 100 == 0: fo.flush(); fd.flush(); print(n, time.strftime('%H:%M:%S'), flush=True)
fo.flush(); fd.flush(); print('DONE', lg, flush=True)
