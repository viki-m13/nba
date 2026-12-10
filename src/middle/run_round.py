import sys,time; sys.path.insert(0,'/home/user/nba/src/middle')
import runner, budget, cfgs, pandas as pd, json
def go(which, out):
    G,mk=runner.games('dev','2025-10-21','2025-12-31'); rows=[]
    for name,c in which.items():
        budget.register(name,c)
        pk,s=runner.evaluate(c,G); s['name']=name; rows.append(s)
        if len(pk): pk.drop(columns=['legs']).to_parquet(f'/home/user/nbadata/middle_cache/dev_{name}.parquet')
    df=pd.DataFrame(rows).set_index('name'); df.to_csv(out)
    cols=['n','pnl','sharpe','t_game','c_per_dollar','pk_per_day','usd_per_day','leg2_filled','hedged','netlock','one_legged','win','hit_real','hit_impl','lockup_h','pnl_ex_top10','pnl_leg2','pnl_one']
    pd.set_option('display.width',300); pd.set_option('display.max_columns',50)
    print(df[cols].round(3))
if __name__=="__main__":
    go(cfgs.ROUND1,'/home/user/nba/results/middle/dev_round1.csv')
