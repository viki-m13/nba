#!/usr/bin/env python3
"""Enumerate Polymarket NBA single-game events (Gamma keyset, tag 745) from 2025-10-15; keep moneyline, 1H moneyline, spreads,
1H spreads, and player points/rebounds/assists props with volume>0.  Output /home/user/nbadata/predict/raw/events_<closed>.jsonl"""
import json, os, sys, time, requests
OUT = '/home/user/nbadata/predict/raw'; os.makedirs(OUT, exist_ok=True)
H = {'User-Agent': 'research-client/1.0'}
CL = sys.argv[1]
SF = f'{OUT}/enum_state_{CL}.json'; OF = f'{OUT}/events_{CL}.jsonl'
KEEP = {'moneyline', 'first_half_moneyline', 'spreads', 'first_half_spreads', 'points', 'rebounds', 'assists'}
MK = ['id', 'question', 'conditionId', 'slug', 'outcomes', 'outcomePrices', 'closed', 'createdAt', 'closedTime', 'volumeNum', 'clobTokenIds',
      'gameStartTime', 'feesEnabled', 'feeType', 'feeSchedule', 'sportsMarketType', 'line', 'secondsDelay', 'orderMinSize',
      'orderPriceMinTickSize', 'acceptingOrdersTimestamp', 'gameId', 'groupItemTitle']
EK = ['id', 'slug', 'title', 'startDate', 'startTime', 'gameId', 'score', 'ended', 'teams']


def get(p):
    for a in range(10):
        time.sleep(0.3)
        try: r = requests.get('https://gamma-api.polymarket.com/events/keyset', params=p, headers=H, timeout=180)
        except Exception: time.sleep(min(60, 2 ** a)); continue
        if r.status_code == 200: return r.json()
        print('status', r.status_code, flush=True); time.sleep(min(120, 2 ** a))
    raise SystemExit('gamma refusing')


st = json.load(open(SF)) if os.path.exists(SF) else dict(cursor=None, pages=0, events=0, done=False)
f = open(OF, 'a')
while not st['done']:
    p = dict(tag_id=745, closed=CL, limit=100, order='startDate', ascending='true', start_date_min='2025-10-15T00:00:00Z')
    if st['cursor']: p['after_cursor'] = st['cursor']
    j = get(p); ev = j['events']
    for e in ev:
        r = {k: e.get(k) for k in EK}
        if r['teams']: r['teams'] = [{k: t.get(k) for k in ('name', 'abbreviation', 'ordering', 'alias')} for t in r['teams']]
        r['markets'] = [{k: m.get(k) for k in MK} for m in e.get('markets', [])
                        if m.get('sportsMarketType') in KEEP and (m.get('volumeNum') or 0) > 0]
        f.write(json.dumps(r) + '\n')
    f.flush(); st['pages'] += 1; st['events'] += len(ev); st['cursor'] = j.get('next_cursor')
    if not st['cursor'] or not ev: st['done'] = True
    json.dump(st, open(SF + '.tmp', 'w')); os.replace(SF + '.tmp', SF)
    if st['pages'] % 5 == 0: print(st['pages'], st['events'], ev[-1]['startDate'] if ev else '', flush=True)
print('ENUM DONE', st)
