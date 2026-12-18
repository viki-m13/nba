#!/usr/bin/env python3
"""Pull taker-order rows (taker_only=true) from Data API v2 for selected markets; normalise to YES-equivalent.
usage: fetch_trades_ml.py GROUP  (GROUP: moneyline | spreads | ml1h | props)   resumable; shards in /home/user/nbadata/predict/trades/<group>/"""
import os, sys, time, threading, json
import numpy as np, pandas as pd, requests
from concurrent.futures import ThreadPoolExecutor
R = '/home/user/nbadata/predict'; G = sys.argv[1]; OUT = f'{R}/trades/{G}'; os.makedirs(OUT, exist_ok=True)
H = {'User-Agent': 'research-client/1.0'}; URL = 'https://data-api.polymarket.com/v2/trades'
PFX = 'r_' if os.environ.get('REV') else ''; NT = 4; MINGAP = 0.08; lock = threading.Lock(); nxt = [0.0]
m = pd.read_parquet(f'{R}/markets_ml.parquet')
m = m[(m.game_date <= '2026-12-17') & m.yes_final.isin([0.0, 1.0])]
sel = dict(moneyline=m.mtype == 'moneyline', spreads=(m.mtype == 'spreads') & (m.volume >= 3000) & (m.line.abs() <= 16),
           ml1h=m.mtype == 'first_half_moneyline', props=m.mtype.isin(['points', 'rebounds', 'assists']) & (m.volume >= 300))[G]
m = m[sel].sort_values('market_id', ascending=not os.environ.get('REV'))
done = set()
for f in os.listdir(OUT):
    if f.endswith('.done'): done |= set(json.load(open(f'{OUT}/{f}')))
todo = m[~m.market_id.isin(done)]
print(G, len(m), 'todo', len(todo), flush=True)


def get(params):
    for a in range(12):
        with lock:
            t = max(time.time(), nxt[0]); nxt[0] = t + MINGAP
        time.sleep(max(0, t - time.time()))
        try: r = requests.get(URL, params=params, headers=H, timeout=90)
        except Exception: time.sleep(min(60, 2 ** a)); continue
        if r.status_code == 200: return r.json()
        time.sleep(min(120, 2 ** a * (3 if r.status_code == 429 else 1)))
    return None


def one(row):
    base = dict(condition=row.condition_id, taker_only='true', limit=1000); params = dict(base); rows = []
    while True:
        j = get(params)
        if j is None: return row.market_id, None
        rows += [(x['timestamp'], x['side'], x['token_id'] == row.yes_token, x['price'], x['size']) for x in j['data']]
        p = j['pagination']
        if not p.get('has_more') or not p.get('next_cursor'): break
        params = dict(base, cursor=p['next_cursor'])
    return row.market_id, rows


CH = 400
for i in range(0, len(todo), CH):
    chunk = list(todo.iloc[i:i + CH].itertuples()); out = []; ids = []
    with ThreadPoolExecutor(NT) as ex:
        for mid, rows in ex.map(one, chunk):
            if rows is None: continue
            ids.append(int(mid))
            if rows:
                a = np.array(rows, dtype=object)
                df = pd.DataFrame(dict(ts=a[:, 0].astype('int64'), market_id=mid, buy=(a[:, 1] == 'BUY'), yes_tok=a[:, 2].astype(bool),
                                       price=a[:, 3].astype('float32'), size=a[:, 4].astype('float32')))
                out.append(df)
    if out:
        d = pd.concat(out); d['yes_price'] = np.where(d.yes_tok, d.price, 1 - d.price).astype('float32')
        d['tby'] = d.buy == d.yes_tok   # taker bought YES-equivalent
        d = d[['ts', 'market_id', 'yes_price', 'size', 'tby']]; d['ts'] = d.ts.astype('int32')
        d.to_parquet(f'{OUT}/{PFX}s_{todo.iloc[i].market_id}.parquet', index=False)
    json.dump(ids, open(f'{OUT}/{PFX}s_{todo.iloc[i].market_id}.done', 'w'))
    print(G, i + len(chunk), '/', len(todo), time.strftime('%H:%M:%S'), flush=True)
print('DONE', G)
