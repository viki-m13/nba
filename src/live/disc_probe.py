import requests, json, re
H={'User-Agent':'research-client/1.0','Accept-Encoding':'gzip'}
cur=None; out=[]
for i in range(20):
    p=dict(tag_id=745,closed='false',limit=100,order='startDate',ascending='true')
    if cur: p['after_cursor']=cur
    j=requests.get('https://gamma-api.polymarket.com/events/keyset',params=p,headers=H,timeout=60).json()
    for e in j['events']:
        if re.match(r'^nba-[a-z0-9]+-[a-z0-9]+-2026-12-1[01]',e['slug']): out.append(e)
    cur=j.get('next_cursor')
    if not cur or not j['events']: break
for e in out: print(e['slug'],e.get('startTime'),len(e['markets']),e.get('gameId'),e.get('ended'))
json.dump(out,open('/tmp/tonight_raw.json','w'))
