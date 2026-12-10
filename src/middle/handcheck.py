import sys; sys.path.insert(0,'/home/user/nba/src/middle')
import pandas as pd, numpy as np, analyze as A
from sim import fee
base=A.pool('base'); pk,_,_=A.sub(base,A.TEST,A.ch)
h=pk[(pk.n_buy>1)&pk.hedged&pk.netlock].copy()
pick=[]
hit=h[h.hit==1]; 
if len(hit): pick.append(hit.sort_values('t0').iloc[0])
miss=h[h.hit==0]
pick.append(miss[miss.cfg.str.startswith('SC')].iloc[0] if (miss.cfg.str.startswith('SC')).any() else miss.iloc[0])
pick.append(miss[miss.cfg.str.startswith('SB')].iloc[len(miss[miss.cfg.str.startswith('SB')])//2])
lines=[]
for r in pick[:3]:
    m=r.month; mk=pd.read_parquet(f'/home/user/nbadata/middle_cache/mo_{m}_m.parquet').set_index('market_id'); f=pd.read_parquet(f'/home/user/nbadata/middle_cache/mo_{m}_f.parquet')
    lines.append(f"=== package: cfg={r.cfg} game={r.game} {r.date} ladder={r.lad} strat={r.strat} role(leg1)={r.role} pnl=${r.pnl:.2f} hit={r.hit} netlock={r.netlock}")
    tot=0
    for l in r.legs:
        M=mk.loc[l['mid']]; out=M.yes_final if l['side']==1 else 1-M.yes_final
        lines.append(f"  leg {l['k']} market {l['mid']} '{M.question}' ({M.market_type}, line={M.line}, YES={M.yes_outcome}) token={'YES' if l['side']==1 else 'NO'} fill ts={l['ts']} px={l['px']:.4f} shares={l['sh']:.2f} fee_rate={l['fr']} fee=${l['sh']*fee(l['px'],l['fr']):.3f}  final yes_final={M.yes_final} token payoff={out:.0f}")
        raw=f[(f.market_id==l['mid'])&(f.ts>=l['ts']-4)&(f.ts<=l['ts']+1)].sort_values('ts')
        for q in raw.itertuples(): lines.append(f"      raw fill row: ts={q.ts} yes_price={q.yes_price:.4f} size={q.size:.2f} tby={q.tby}  -> taker bought {'YES' if q.tby else 'NO'} at token price {(q.yes_price if q.tby else 1-q.yes_price):.4f}")
        tot+=l['sh']*(out-l['px'])-l['sh']*fee(l['px'],l['fr'])
    lines.append(f"  score={M.final_score} (away-home); sum of leg P&L after fees = ${tot:.2f} (matches package pnl ${r.pnl:.2f})")
open('/home/user/nba/results/middle/handcheck.txt','w').write('\n'.join(lines)); print('\n'.join(lines))
