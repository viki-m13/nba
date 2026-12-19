import numpy as np, pandas as pd
D='/home/user/nbadata/totals/'
m=pd.read_parquet(D+'markets.parquet'); print(m.market_type.value_counts().to_dict()); print(m.yes_outcome.value_counts().head(3).to_dict())
m=m[(m.market_type.str.contains('total')) & m.yes_final.notna() & m.espn_event_id.notna()]
f=pd.read_parquet(D+'fills.parquet', columns=['ts','market_id','yes_price','size'])
f=f[f.market_id.isin(m.market_id)].sort_values(['market_id','ts'])
S=pd.read_parquet(D+'states.parquet', columns=['espn_id','wallclock_ts','cur_total','home_score_raw','away_score_raw','h1_total','period'])
S['raw_total']=S.home_score_raw+S.away_score_raw
Sg={k:v for k,v in S.groupby('espn_id')}
rows=[]
for mid, g in f.groupby('market_id'):
    mk=m[m.market_id==mid].iloc[0]; st=Sg.get(str(mk.espn_event_id)) if str(mk.espn_event_id) in Sg else Sg.get(mk.espn_event_id)
    if st is None: continue
    ts=g.ts.values; p=g.yes_price.values; line=float(mk.line)
    first=mk.market_type!='totals'
    tot=st.cur_total.values; wc=st.wallclock_ts.values
    cross=wc[tot>line]; tcross=cross[0] if len(cross) else np.nan
    last=-1e9
    for j in range(len(ts)):
        if p[j]<0.95 or ts[j]-last<900: continue
        k0=np.searchsorted(ts, ts[j]-120,'left')
        if not (p[k0:j]<=0.70).any(): continue
        last=ts[j]
        w=(ts>=ts[j])&(ts<=ts[j]+300)&(p>=0.95)
        if w.sum()<3 or ts[w].max()-ts[w].min()<30: continue
        rows.append(dict(mid=mid, mtype=mk.market_type, over_won=int(mk.yes_final==1), espn_cross=bool(abs(tcross-ts[j])<=300) if tcross==tcross else False))
    # ESPN raw-feed phantom: raw total above line at some point but final cleaned total not above
    if not first and len(st):
        rows.append(dict(mid=mid, mtype='RAWCHK', over_won=int(mk.yes_final==1), espn_cross=bool((st.raw_total>line).any() and not (tot>line).any())))
R=pd.DataFrame(rows)
J=R[R.mtype!='RAWCHK']
print('NBA sustained jumps to >=95c on Over:', len(J)); print(pd.crosstab(J.espn_cross, J.over_won))
rc=R[R.mtype=='RAWCHK']; print('ESPN raw score showed total above line but final did not:', int(rc.espn_cross.sum()), 'of', len(rc), 'markets')
