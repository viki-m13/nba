#!/usr/bin/env python3
"""Enumerate closed Polymarket sports events per league (Gamma keyset, series_id) from 2025-10-01; keep compact markets.
usage: enum_events.py <league> <series_id>   -> /home/user/nbadata/allsports/raw/<league>.jsonl  (resumable, serial, 0.3 s gap)"""
import json, os, sys, time, requests
OUT = '/home/user/nbadata/allsports/raw'; os.makedirs(OUT, exist_ok=True)
H = {'User-Agent': 'research-client/1.0'}
LG, SER = sys.argv[1], sys.argv[2]
SF = f'{OUT}/{LG}.state.json'; OF = f'{OUT}/{LG}.jsonl'
MK = ['id', 'question', 'conditionId', 'slug', 'outcomes', 'outcomePrices', 'closedTime', 'volumeNum', 'clobTokenIds', 'gameStartTime', 'feesEnabled',
      'feeSchedule', 'sportsMarketType', 'line', 'secondsDelay', 'orderPriceMinTickSize', 'gameId', 'groupItemTitle']
EK = ['id', 'slug', 'title', 'startDate', 'startTime', 'gameId', 'score', 'ended', 'teams']
def get(p):
    for a in range(10):
        time.sleep(0.3)
        try: r = requests.get('https://gamma-api.polymarket.com/events/keyset', params=p, headers=H, timeout=120)
        except Exception: time.sleep(min(60, 2 ** a)); continue
        if r.status_code == 200: return r.json()
        time.sleep(min(120, 2 ** a))
    raise SystemExit('gamma refusing')
st = json.load(open(SF)) if os.path.exists(SF) else dict(cursor=None, pages=0, events=0, done=False)
f = open(OF, 'a')
while not st['done']:
    p = dict(series_id=SER, closed='true', limit=100, order='startDate', ascending='true', start_date_min='2025-10-01T00:00:00Z')
    if st['cursor']: p['after_cursor'] = st['cursor']
    j = get(p); ev = j['events']
    for e in ev:
        r = {k: e.get(k) for k in EK}
        if r['teams']: r['teams'] = [{k: t.get(k) for k in ('name', 'abbreviation', 'ordering', 'alias')} for t in r['teams']]
        r['markets'] = [{k: m.get(k) for k in MK} for m in e.get('markets', []) if (m.get('volumeNum') or 0) > 0]
        f.write(json.dumps(r) + '\n')
    f.flush(); st['pages'] += 1; st['events'] += len(ev); st['cursor'] = j.get('next_cursor')
    if not st['cursor'] or not ev: st['done'] = True
    json.dump(st, open(SF + '.tmp', 'w')); os.replace(SF + '.tmp', SF)
print('ENUM DONE', LG, st, flush=True)
