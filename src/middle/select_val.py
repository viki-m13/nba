"""Pre-registered selection: rank DEV configs with >=100 packages by DEV Sharpe; at most 1 per strategy letter first, then next best overall; 3 total."""
import pandas as pd, json, sys
sys.path.insert(0,'/home/user/nba/src/middle')
r=pd.concat([pd.read_csv('/home/user/nba/results/middle/dev_round1.csv'),pd.read_csv('/home/user/nba/results/middle/dev_round2.csv')]).set_index('name')
import budget; cf=budget.all_configs()
r['strat']=[cf[n]['strat'] for n in r.index]
el=r[r.n>=100].sort_values('sharpe',ascending=False)
pick=[]
for L in 'ABC':
    x=el[el.strat==L]
    if len(x): pick.append(x.index[0])
for n in el.index:
    if len(pick)>=3: break
    if n not in pick: pick.append(n)
pick=pick[:3]
print(el[['n','sharpe','pnl','t_game']]); print('PICK',pick)
json.dump(pick,open('/home/user/nba/results/middle/val_picks.json','w'))
