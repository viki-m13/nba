import sys,os,json,pickle; sys.path.insert(0,'/home/user/nba/src/middle')
import pandas as pd, numpy as np, analyze as A, comp, stats, load
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
RES=A.RES; base=A.pool('base')
pk,days,gids=A.sub(base,A.TEST,A.ch); alldays=sorted(set(days))
yfin={}
for m in A.TEST+['2025-10']:
    mk=pd.read_parquet(f'/home/user/nbadata/middle_cache/mo_{m}_m.parquet'); yfin.update(dict(zip(mk.market_id,mk.yes_final)))
out={}
for B0 in (100.0,1000.0,10000.0):
    s,sk=comp.compound(pk,alldays,B0,0.25,yfin); g=(s.iloc[-1]/B0)**(1/len(alldays))-1
    r=s.pct_change().fillna(s.iloc[0]/B0-1); dd=(s/s.cummax()-1).min()
    out[str(int(B0))]=dict(final=float(s.iloc[-1]),growth_per_day=float(g),maxdd=float(dd),up_days=float((r>0).sum()/ (r!=0).sum()) if (r!=0).sum() else np.nan,skipped=sk,sharpe_eq=float(r.mean()/r.std()*np.sqrt(200)) if r.std()>0 else np.nan)
    if B0==100.0: s100=s
# fixed-cap stats for the box
st=A.S(pk,days,gids)
for tag,names in [('fresh_only',A.FRESH)]:
    p2,d2,g2=A.sub(base,names,A.ch); sf=sorted(set(d2)); s2,_=comp.compound(p2,sf,100.0,0.25,yfin); out['fresh_100']=dict(final=float(s2.iloc[-1]),growth_per_day=float((s2.iloc[-1]/100)**(1/len(sf))-1),maxdd=float((s2/s2.cummax()-1).min()),days=len(sf))
# also the single DEV-picked config SB_follow_T over all test months & SC_ml_tp
for n in ['SB_follow_T','SC_ml_tp']:
    p3,d3,g3=A.sub(base,A.TEST,n); s3,_=comp.compound(p3,sorted(set(d3)),100.0,0.25,yfin); out[f'fixed_{n}_100']=dict(final=float(s3.iloc[-1]),growth_per_day=float((s3.iloc[-1]/100)**(1/len(d3))-1),maxdd=float((s3/s3.cummax()-1).min()))
# capital usage
pk['cap_h']=(pk.settle-pk.t0)/3600*pk.cost
out['capital']=dict(avg_lockup_h=float(((pk.settle-pk.t0)/3600).mean()),cost_per_pkg=float(pk.cost.mean()),avg_concurrent_cost=float((pk.cap_h.sum())/ (len(alldays)*24)),opp_rate=float((pk.ntrig>0).mean()),opp_n=int((pk.ntrig>=0).sum()))
json.dump(out,open(f'{RES}/compound.json','w'),indent=1,default=float); print(json.dumps(out,indent=1,default=float))
s100.to_csv(f'{RES}/wf_equity_100.csv'); pk.drop(columns=['legs']).to_csv(f'{RES}/wf_packages.csv',index=False)
# ---- chart
x=np.arange(len(alldays)); fig,ax=plt.subplots(figsize=(11,5.2))
ax.plot(x,s100.values,color="#2a6fbb",lw=2); ax.set_yscale("log")
plt.rcParams.update({"axes.spines.top":False,"axes.spines.right":False})
seen=set();prev=None
for i,d in enumerate(alldays):
    m=d[:7]
    if m not in seen:
        seen.add(m)
        if i>0: ax.axvline(i-0.5,color="#bbbbbb",lw=0.7,zorder=0)
        ax.text(i+0.3,0.005,pd.Timestamp(d).strftime('%b %y'),transform=ax.get_xaxis_transform(),fontsize=7.5,color="#666666",va="bottom")
    if prev is not None and (pd.Timestamp(d)-pd.Timestamp(prev)).days>20: ax.axvline(i-0.5,color="#444444",lw=1.1,ls="--")
    prev=d
ax.grid(alpha=0.25); ax.set_xlim(-1,len(alldays)); ax.set_xlabel("NBA game day (off-season removed)"); ax.set_ylabel("bankroll (\\$, log scale)")
o=out['100']; r=s100.pct_change().fillna(0)
box=(f"Start \\$100  →  end \\${o['final']:,.0f}   ({len(alldays)} game days, Nov 2025 – Dec 2026)\n"
     f"Avg growth: {100*o['growth_per_day']:.2f}% per game day (compounded)\n"
     f"Max drawdown: {100*o['maxdd']:.0f}%  ·  Up days: {100*o['up_days']:.0f}%\n"
     f"Sharpe (daily, ×√200, \\$50 cap): {st['sharpe']:.1f}  ·  Win rate: {100*st['win']:.0f}%\n"
     f"Packages/day: {st['pk_per_day']:.1f}  ·  Profit: {st['c_per_dollar']:+.1f}¢ per \\$ deployed after fees")
ax.text(0.015,0.985,box,transform=ax.transAxes,va="top",ha="left",fontsize=9.5,bbox=dict(boxstyle="round,pad=0.5",fc="white",ec="#bbbbbb"))
ax.set_title("NBA middle strategy — walk-forward, real Polymarket prints only, ≥3% fees, 2 s latency, 10 s TTL\nStake 25% of bankroll per package, capped by real order-book size; config chosen each month from past data only",fontsize=10.5,loc="left")
fig.tight_layout(); fig.savefig(f'{RES}/MIDDLE_EQUITY.png',dpi=120); print('chart ok')
