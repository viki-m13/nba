#!/usr/bin/env python3
"""Map Polymarket games -> ESPN events (scoreboard by week + fuzzy names + kickoff), then fetch summaries and store compact timelines.
usage: espn_fetch.py <league>   -> D/espn/<league>_map.json, D/espn/<league>.jsonl (resumable)"""
import json, os, re, sys, time, datetime as dt, requests
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(__file__)); from common import *
lg = sys.argv[1]; NW = 4
os.makedirs(f'{D}/espn', exist_ok=True)
BASE = 'https://site.api.espn.com/apis/site/v2/sports/' + espn_path(lg)
def get(url, params=None):
    for a in range(6):
        try:
            time.sleep(0.15); r = requests.get(url, params=params, headers=H, timeout=60)
            if r.status_code == 200: return r.json()
            if r.status_code in (400, 404): return None
        except Exception: pass
        time.sleep(2 ** a)
    return None
games = [g for g in json.load(open(f'{D}/games.json')) if g['league'] == lg]
def tvol(g): return max([m['volumeNum'] or 0 for m in g['markets'] if m['sportsMarketType'] == 'totals'] or [0])
games = [g for g in games if tvol(g) >= (5000 if lg in ('cbb',) else 1000)]
# --- scoreboards
lo = min(g['kick'] for g in games) - 86400; hi = max(g['kick'] for g in games) + 86400
SBF = f'{D}/espn/{lg}_sb.json'
sb = json.load(open(SBF)) if os.path.exists(SBF) else {}
days = sorted({dt.datetime.fromtimestamp(g['kick'] + o, dt.UTC).date() for g in games for o in (0, -43200)})
step = 1
def sbfetch(d0):
    d1 = d0 + dt.timedelta(days=step - 1); key = d0.strftime('%Y%m%d')
    if key in sb: return
    p = dict(dates=f"{d0:%Y%m%d}-{d1:%Y%m%d}" if step > 1 else f"{d0:%Y%m%d}", limit=500)
    if lg == 'cbb': p['groups'] = 50
    j = get(BASE + '/scoreboard', p); ev = []
    for e in (j or {}).get('events', []):
        try:
            c = e['competitions'][0]; cp = {x['homeAway']: x for x in c['competitors']}
            ev.append(dict(id=e['id'], date=e['date'], st=e['status']['type']['name'], h=cp['home']['team'].get('displayName'), a=cp['away']['team'].get('displayName'),
                           ha=cp['home']['team'].get('abbreviation'), aa=cp['away']['team'].get('abbreviation'), hs=cp['home'].get('score'), as_=cp['away'].get('score'),
                           hn=cp['home']['team'].get('shortDisplayName'), an=cp['away']['team'].get('shortDisplayName')))
        except Exception: pass
    sb[key] = ev
with ThreadPoolExecutor(NW) as ex: list(ex.map(sbfetch, days))
json.dump(sb, open(SBF, 'w'))
E_ = {}
for v in sb.values():
    for e in v: E_[e['id']] = e
EL = sorted(E_.values(), key=lambda e: e['date'])
for e in EL: e['t'] = ts(e['date'])
import bisect
tt = [e['t'] for e in EL]
mp = {}
for g in games:
    h = [t for t in g['teams'] if t['ordering'] == 'home']; a = [t for t in g['teams'] if t['ordering'] == 'away']
    if not h or not a: continue
    best = (0, None)
    for i in range(bisect.bisect_left(tt, g['kick'] - 4 * 3600), bisect.bisect_right(tt, g['kick'] + 4 * 3600)):
        e = EL[i]
        def s2(t, x, y, z): return max(sim(t['name'], x), sim(t['alias'] or '', x), sim(t['name'], y or ''), sim(t['alias'] or '', y or ''), sim(t['name'], z or ''))
        sc = (s2(h[0], e['h'], e['hn'], e['ha']) + s2(a[0], e['a'], e['an'], e['aa'])) / 2 - abs(e['t'] - g['kick']) / 36000.0 * 0.05
        mn = min(s2(h[0], e['h'], e['hn'], e['ha']), s2(a[0], e['a'], e['an'], e['aa']))
        if mn >= 0.5 and sc > best[0]: best = (sc, e)
    if best[1]: mp[g['key']] = best[1]['id']
print(lg, 'games', len(games), 'mapped', len(mp), flush=True)
json.dump({k: dict(eid=v) for k, v in mp.items()}, open(f'{D}/espn/{lg}_map.json', 'w'))
# --- summaries
def clk(c):
    try:
        m, s = c.split(':'); return int(m) * 60 + float(s)
    except Exception:
        try: return float(c)
        except Exception: return None
def parse(eid):
    j = get(BASE + '/summary', dict(event=eid))
    if not j: return None
    comp = j['header']['competitions'][0]; cp = {x['homeAway']: x for x in comp['competitors']}
    r = dict(eid=eid, hs=cp['home'].get('score'), as_=cp['away'].get('score'), st=comp['status']['type']['name'], hid=cp['home']['team']['id'], aid=cp['away']['team']['id'], ev=[], var=[])
    if lg in SOCCER:
        for k in j.get('keyEvents', []):
            ty = k['type']['type']; w = k.get('wallclock')
            if not w: continue
            h = a = None
            if k.get('scoringPlay'):
                m = re.search(r'(\d+),\s.*?\s(\d+)\.', k.get('text') or '')
                if m: h, a = int(m.group(1)), int(m.group(2))
            r['ev'].append([ts(w), ty, k['clock'].get('value'), k['period']['number'], h, a, (k.get('team') or {}).get('id')])
        for c in j.get('commentary', []):
            t = c.get('text') or ''
            if re.search(r'disallow|overturn|no goal|goal.*cancel|var decision|VAR', t, re.I): r['var'].append([c.get('time', {}).get('value'), t[:140]])
    elif lg == 'nfl' or lg == 'cfb':
        for d in (j.get('drives') or {}).get('previous', []):
            for p in d.get('plays', []):
                if p.get('wallclock'): r['ev'].append([ts(p['wallclock']), p['period']['number'], clk(p['clock']['displayValue']) if p.get('clock') else None, p.get('homeScore'), p.get('awayScore')])
        r['ev'].sort()
    else:
        for p in j.get('plays', []):
            if p.get('wallclock') and p.get('homeScore') is not None:
                per = p['period']; r['ev'].append([ts(p['wallclock']), per['number'], clk(p['clock']['displayValue']) if p.get('clock') else None, p['homeScore'], p['awayScore'],
                                                   1 if per.get('type') == 'Bottom' else 0 if per.get('type') == 'Top' else None])
        r['ev'].sort(key=lambda x: x[0])
    return r
OF = f'{D}/espn/{lg}.jsonl'
done = set()
if os.path.exists(OF):
    for l in open(OF):
        try: done.add(json.loads(l)['eid'])
        except Exception: pass
todo = [e for e in set(mp.values()) if e not in done]
print('todo', len(todo), flush=True)
f = open(OF, 'a'); n = 0
with ThreadPoolExecutor(NW) as ex:
    for r in ex.map(lambda e: parse(e), todo):
        n += 1
        if r: f.write(json.dumps(r) + '\n')
        if n % 200 == 0: f.flush(); print(n, flush=True)
print('DONE', lg, flush=True)
