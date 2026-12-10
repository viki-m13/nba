import sys,os,json; sys.path.insert(0,'/home/user/nba/src/middle')
import runner, budget, pandas as pd
FLAG='/home/user/nba/results/middle/.val_done'
assert not os.path.exists(FLAG), "VAL already evaluated once"
open(FLAG,'w').write('1')
picks=json.load(open('/home/user/nba/results/middle/val_picks.json')); cf=budget.all_configs()
G,mk=runner.games('val','2026-01-01','2026-02-28'); rows=[]
for n in picks:
    pk,s=runner.evaluate(cf[n],G); s['name']=n; rows.append(s)
    pk.drop(columns=['legs']).to_parquet(f'/home/user/nbadata/middle_cache/val_{n}.parquet')
df=pd.DataFrame(rows).set_index('name'); df.to_csv('/home/user/nba/results/middle/val_results.csv')
pd.set_option('display.width',300); pd.set_option('display.max_columns',50)
print(df[['n','pnl','sharpe','t_game','c_per_dollar','pk_per_day','usd_per_day','leg2_filled','hedged','one_legged','win','hit_real','pnl_ex_top10','pnl_leg2','pnl_one']].round(3))
