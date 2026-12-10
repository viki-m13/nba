"""Enumerate NBA events from Gamma keyset (tag_id=745), compact rows -> jsonl (temp raw, deleted after markets built)."""
import json, os, sys, time, requests
OUT='/home/user/nbadata/poly/_raw'; os.makedirs(OUT,exist_ok=True)
H={'User-Agent':'research-client/1.0'}
CL=sys.argv[2] if len(sys.argv)>2 else 'true'
SF=f'{OUT}/enum_state_{CL}.json'; OF=f'{OUT}/events_{CL}.jsonl'
def get(p):
    for a in range(10):
        time.sleep(0.3)
        try: r=requests.get('https://gamma-api.polymarket.com/events/keyset',params=p,headers=H,timeout=90)
        except Exception: time.sleep(min(60,2**a)); continue
        if r.status_code==200: return r.json()
        print('status',r.status_code,flush=True); time.sleep(min(120,2**a))
    raise SystemExit('gamma refusing')
MK=['id','question','conditionId','slug','outcomes','outcomePrices','active','closed','createdAt','startDate','endDate','closedTime','umaEndDate','volume','volumeNum','clobTokenIds','negRisk','gameStartTime','feesEnabled','feeType','feeSchedule','makerBaseFee','takerBaseFee','sportsMarketType','line','groupItemTitle','resolutionStatus','umaResolutionStatus','orderPriceMinTickSize','acceptingOrdersTimestamp','gameId','lastTradePrice']
EK=['id','slug','title','startDate','endDate','createdAt','closedTime','eventDate','startTime','gameId','score','period','ended','finishedTimestamp','seriesSlug','negRisk','volume','teams','parentEventId']
st=json.load(open(SF)) if os.path.exists(SF) else dict(cursor=None,pages=0,events=0,done=False)
f=open(OF,'a')
tag=sys.argv[1] if len(sys.argv)>1 else '745'
while not st['done']:
    p=dict(tag_id=tag,closed=CL,limit=100,order='startDate',ascending='true')
    if st['cursor']: p['after_cursor']=st['cursor']
    j=get(p); ev=j['events']
    for e in ev:
        r={k:e.get(k) for k in EK}
        if r['teams']: r['teams']=[{k:t.get(k) for k in('name','abbreviation','ordering','alias')} for t in r['teams']]
        r['markets']=[{k:m.get(k) for k in MK} for m in e.get('markets',[])]
        f.write(json.dumps(r)+'\n')
    f.flush(); st['pages']+=1; st['events']+=len(ev); st['cursor']=j.get('next_cursor')
    if not st['cursor'] or not ev: st['done']=True
    json.dump(st,open(SF+'.tmp','w')); os.replace(SF+'.tmp',SF)
    if st['pages']%10==0: print(st['pages'],st['events'],ev[-1]['startDate'] if ev else '',flush=True)
print('ENUM DONE',st)
