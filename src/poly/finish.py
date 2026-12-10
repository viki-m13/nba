"""Final markets.parquet + stats + verification (outputs printed to JSON for REPORT)."""
import json, duckdb, pandas as pd, numpy as np
R='/home/user/nbadata/poly'
m=pd.read_parquet(f'{R}/markets_pre.parquet'); G=pd.read_parquet(f'{R}/game_map.parquet')
c=duckdb.connect(); c.execute("SET threads=2; SET memory_limit='3GB'")
st=c.execute(f"select market_id,count(*) n_fills,sum(size) shares,sum(size*yes_price) usd,min(ts) first_ts,max(ts) last_ts,sum((source='tape')::int) n_tape,sum((source='api')::int) n_api from read_parquet('{R}/fills/*/*.parquet') group by 1").df()
m=m.merge(st,on='market_id',how='left')
for k in ['n_fills','n_tape','n_api']: m[k]=m[k].fillna(0).astype('int64')
m[['shares','usd']]=m[['shares','usd']].fillna(0.0)
g=G[['game_date','away','home','espn_event_id','matched']].copy()
m=m.merge(g,on=['game_date','away','home'],how='left'); m['espn_event_id']=m.espn_event_id
m=m.drop(columns=['matched'])
m.to_parquet(f'{R}/markets.parquet',compression='zstd',index=False)
out={}
t=m.groupby(['split','market_type']).agg(markets=('market_id','size'),with_fills=('n_fills',lambda s:(s>0).sum()),fills=('n_fills','sum'),usd=('usd','sum')).reset_index()
t['usd']=t.usd.round(0); out['table']=t.to_dict('records')
out['tot']=m.groupby('split').agg(markets=('market_id','size'),fills=('n_fills','sum'),usd=('usd','sum')).reset_index().to_dict('records')
# fees by month x type
f=m.assign(mo=m.game_date.str[:7]).groupby(['mo','fee_type','fee_rate'],dropna=False).size().reset_index(name='n'); out['fees']=f.to_dict('records')
# completeness: sample 10 markets with volume
rng=np.random.RandomState(7); s=m[m.gamma_volume>1000].sample(10,random_state=7)
out['complete']=s[['market_id','slug','split','n_tape','n_api','n_fills','shares','gamma_volume']].to_dict('records')
allv=m[m.gamma_volume>0]; rel=(allv.shares-allv.gamma_volume).abs()/allv.gamma_volume
out['complete_all']=dict(n=len(allv),within1pct=int((rel<=0.01).sum()),within5pct=int((rel<=0.05).sum()),zero_fills=int((allv.n_fills==0).sum()))
# unmatched
out['games']=dict(n=len(G),matched=int(G.matched.sum()),unmatched=G[~G.matched][['game_date','away','home']].values.tolist())
# verification: 5 random moneylines across splits (+ all-moneyline ESPN-winner count)
ml=m[(m.market_type=='moneyline')&m.espn_event_id.notna()].merge(G[['game_date','away','home','home_score','away_score','home_winner','away_winner','status','home_away_swapped']],on=['game_date','away','home'])
def espn_winner_abbr(r): return (r.home if r.home_winner else r.away) if not r.home_away_swapped else (r.away if r.home_winner else r.home)
ml['espn_win']=ml.apply(espn_winner_abbr,axis=1)
ml['poly_win']=np.where(ml.yes_final==1,ml.yes_team,np.where(ml.yes_final==0,np.where(ml.yes_team==ml.home,ml.away,ml.home),None))
ml['match']=ml.espn_win==ml.poly_win
out['ml_check']=ml.groupby('split').agg(n=('match','size'),match=('match','sum'),unresolved=('poly_win',lambda s:s.isna().sum())).reset_index().to_dict('records')
out['ml_mismatch_games']=ml[(~ml.match)&ml.poly_win.notna()][['game_date','away','home','split']].head(10).values.tolist()
samp=pd.concat([ml[ml.split==s].sample(n,random_state=3) for s,n in (('DEV',2),('VAL',1),('HOLD',2))])
fr=[]
for r in samp.itertuples():
    a=m[m.market_id==r.market_id].iloc[0]
    fr.append(dict(game=f'{r.game_date} {r.away}@{r.home}',split=r.split,yes_token_outcome=a.yes_outcome,no_outcome=a.no_outcome,yes_team=a.yes_team,
        yes_final=a.yes_final,espn_winner=r.espn_win,match=bool(r.match),first_fill_minus_game_start_h=round((a.first_ts-a.game_start_ts)/3600,1),last_fill_minus_game_start_h=round((a.last_ts-a.game_start_ts)/3600,1),n_fills=int(a.n_fills)))
out['verify']=fr
# timing for all moneylines: share with last fill within [-0,+5h] of game start
mm=m[(m.market_type=='moneyline')&(m.n_fills>0)]
d=(mm.last_ts-mm.game_start_ts)/3600; out['timing']=dict(n=len(mm),first_before_start=float(((mm.first_ts-mm.game_start_ts)<0).mean()),last_within_0_6h=float(((d>0)&(d<6)).mean()),median_last_h=float(d.median()))
out['yes_team_null_ml']=int(m[(m.market_type=='moneyline')].yes_team.isna().sum())
out['yes_final_null']=m.groupby('split').yes_final.apply(lambda s:int(s.isna().sum())).to_dict()
json.dump(out,open(f'{R}/_raw/report_stats.json','w'),default=str,indent=1)
print(json.dumps(out,default=str,indent=1)[:6000])
